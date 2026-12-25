"""Verify release-lock ownership and generate deterministic native advisory sections."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import tomllib

from rustsec_policy import all_findings, classify
from ubi_vulnerability_gate import cell

ARCHES = ("amd64", "arm64")
REPORT = "docs/RUSTSEC-UPSTREAM.md"


def ownership(finding, proven):
    from rustsec_gate import canonical_source
    p = finding["package"]
    key = (p["name"], p["version"], canonical_source(p.get("source")))
    return "upstream" if key in proven else "unclassifiable"


def validate_inventory(directory, lock, arch):
    """Never trust an upstream flag: replay selection from the exact pinned lock."""
    from rustsec_gate import canonical_source, partition_lock, runtime_packages, write_lock
    import tempfile
    evidence = json.loads((directory / "evidence.json").read_text())
    policy = lock["rustsec"]
    target = lock["architectures"][arch]["rustTarget"]
    expected = dict(architecture=arch, target=target,
                    upstreamCommit=lock["upstreamReleaseCommit"],
                    binarySha256=lock["architectures"][arch]["binary"]["sha256"],
                    sourceArchiveSha256=policy["sourceArchiveSha256"],
                    cargoLockSha256=lock["crateInventory"]["sha256"],
                    command=["cargo", f'+{policy["toolchain"]}', *policy["buildArguments"],
                             "--target", target, "-Z", "unstable-options", "--unit-graph"],
                    rustflags=policy["rustflags"], lockUnmodified=True)
    if any(evidence.get(k) != v for k, v in expected.items()):
        raise ValueError("Upstream ownership requires exact release/binary/build/lock provenance")
    exact = (directory / "upstream.Cargo.lock").read_bytes()
    if (len(exact) != lock["crateInventory"]["sizeBytes"]
            or hashlib.sha256(exact).hexdigest() != expected["cargoLockSha256"]):
        raise ValueError("Upstream lock size or hash mismatch")
    graph = json.loads((directory / "unit-graph.json").read_text())
    metadata = json.loads((directory / "metadata.json").read_text())
    selected = runtime_packages(graph, metadata)
    shipped, other = partition_lock(tomllib.loads(exact.decode()), selected)
    with tempfile.TemporaryDirectory() as work:
        for filename, packages in (("shipped.Cargo.lock", shipped),
                                   ("build-only-or-unselected.Cargo.lock", other)):
            candidate = Path(work) / filename
            write_lock(candidate, packages)
            if candidate.read_bytes() != (directory / filename).read_bytes():
                raise ValueError("Inventory differs from unmodified upstream release lock")
    # Shortest target-only dependency path, with the same boundary as selection.
    units = graph["units"]
    root, = [i for i in graph["roots"] if units[i]["target"]["name"] == "lakekeeper"
             and units[i]["target"]["kind"] == ["bin"]]
    packages = {p["id"]: p for p in metadata["packages"]}
    paths, queue, seen = {}, [(root, [])], set()
    for index, parent in queue:
        if index in seen:
            continue
        seen.add(index)
        unit = units[index]
        if set(unit["target"]["kind"]) & {"proc-macro", "custom-build"}:
            continue
        p = packages[unit["pkg_id"]]
        key = (p["name"], p["version"], canonical_source(p.get("source")))
        path = parent + [f'{p["name"]} {p["version"]}']
        paths.setdefault(key, " → ".join(path))
        queue.extend((d["index"], path) for d in unit["dependencies"])
    if set(paths) != selected:
        raise ValueError("Incomplete dependency paths")
    return selected, paths


def upstream_markdown(arch, findings, runtime, paths):
    from rustsec_gate import canonical_source
    rows = []
    for raw, row in zip(findings, runtime, strict=True):
        if row["ownership"] != "upstream" or not row["patched"] or not row["advisory"]:
            continue
        key = (row["package"], row["version"], canonical_source(row["source"]))
        a = raw["advisory"]
        values = [f'[{row["advisory"]}](https://rustsec.org/advisories/{row["advisory"]}.html)',
                  row["package"], row["version"], ", ".join(row["patched"]),
                  row["type"], (a.get("cvss") or "not assigned") + "; "
                  + (", ".join(sorted(a.get("aliases", []))) or "no aliases"),
                  paths[key], a.get("url") or "none recorded in RustSec"]
        rows.append((row["advisory"], row["package"], row["version"], row["source"] or "", values))
    lines = [f"<!-- native:{arch}:start -->", f"## {arch}", "",
             "| Advisory | Crate | Shipped | Patched | Type | Severity (CVSS) / aliases | Source dependency path | Upstream tracking |",
             "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for *_, values in sorted(rows):
        # Keep generated RustSec links intact; escape untrusted cell content.
        lines.append("| " + values[0] + " | " + " | ".join(cell(v) for v in values[1:]) + " |")
    return "\n".join(lines + [f"<!-- native:{arch}:end -->", ""])


def badge(count):
    color = "orange" if count else "green"
    return f"[![upstream advisories: {count}](https://img.shields.io/badge/upstream_advisories-{count}-{color})]({REPORT})"


def sections(text):
    result = {}
    for arch in ARCHES:
        matches = re.findall(rf"<!-- native:{arch}:start -->\n.*?<!-- native:{arch}:end -->\n", text, re.S)
        if len(matches) != 1:
            raise ValueError("Require exactly one committed section per architecture")
        result[arch] = matches[0]
    return result


def count_ids(text):
    return len(set(re.findall(r"\[(RUSTSEC-\d{4}-\d{4,})\]", text)))


def header(lock, count):
    return ("# Upstream RustSec advisories\n\n"
            f'Upstream release commit: `{lock["upstreamReleaseCommit"]}`.\n'
            f'Cargo.lock SHA-256: `{lock["crateInventory"]["sha256"]}`.\n'
            f"Upstream advisories: {count}\n\n"
            "Owner decision 2026-12-14: our-fixable findings block. Upstream-only findings\n"
            "are reported only after verifying the unmodified release lock and replaying\n"
            "its target dependency selection. Missing or unclassifiable evidence blocks.\n"
            "No-patch advisories retain the 2026-11-27 report/track policy and are excluded\n"
            "from this count. The badge counts distinct fixable upstream advisory IDs\n"
            "across both native architectures. CI rejects report or badge drift.\n\n"
            "The published binary has no embedded crate inventory. These paths come from\n"
            "the pinned source release build unit graph, not binary-derived attestation.\n"
            "Digest pins verify exact bytes, not publisher identity. See [the method](RUSTSEC.md).\n\n"
            "Tracking: [one RustSec issue](https://github.com/datopsis/lakekeeper-ubi/issues?q=is%3Aissue+%22RustSec%3A+shipped+advisories%22).\n\n")


def check_report(root, lock, arch, generated):
    text = (root / REPORT).read_text()
    native = sections(text)
    count = count_ids(text)
    if (native[arch] != generated
            or text != header(lock, count) + "\n".join(native[a] for a in ARCHES)):
        raise ValueError("Upstream RustSec report drift; regenerate from BOTH native CI artifacts")
    readme = (root / "README.md").read_text()
    if readme.count(badge(count)) != 1 or len(re.findall(r'!\[upstream advisories:', readme)) != 1:
        raise ValueError("Upstream RustSec badge count/color/link drift")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    from track_unpatched_rustsec import native_reports
    reports = native_reports(args.directory)
    native = {a: reports[a]["upstreamMarkdown"] for a in ARCHES}
    count = count_ids("\n".join(native.values()))
    lock = json.loads((root / "artifacts/lakekeeper.lock.json").read_text())
    if args.write:
        (root / REPORT).write_text(header(lock, count) + "\n".join(native[a] for a in ARCHES))
        readme = (root / "README.md").read_text()
        pattern = r'\[!\[upstream advisories:.*?\]\(.*?\)\]\(docs/RUSTSEC-UPSTREAM.md\)'
        if re.search(pattern, readme):
            readme = re.sub(pattern, badge(count), readme)
        else:
            readme = readme.replace("\n", "\n\n" + badge(count) + "\n", 1)
        (root / "README.md").write_text(readme)
    for arch in ARCHES:
        check_report(root, lock, arch, native[arch])
    print(f"Verified BOTH native reports; upstream advisories: {count}")


if __name__ == "__main__":
    main()
