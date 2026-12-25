#!/usr/bin/env python3
"""Resolve the upstream release build without compiling; audit shipped crates."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tarfile
import tempfile
import tomllib
import urllib.parse

from rustsec_policy import POLICY_VERSION, advisory_catalog, all_findings, classify
from ubi_vulnerability_gate import cell
from verified_download import verified_download

ROOT = Path(__file__).resolve().parents[1]


def run(args, **kwargs):
    try:
        return subprocess.run(args, check=True, text=True, **kwargs)
    except subprocess.CalledProcessError as error:
        if kwargs.get("capture_output"):
            print(error.stdout or "")
            print(error.stderr or "")
        raise


def canonical_source(source):
    # Cargo.lock escapes '/' in git tag queries; metadata can leave it literal.
    # Normalize only the query encoding, preserving repository and commit SHA.
    if source and source.startswith("git+"):
        url = urllib.parse.urlsplit(source)
        query = urllib.parse.urlencode(urllib.parse.parse_qsl(url.query, strict_parsing=True))
        return urllib.parse.urlunsplit(url._replace(query=query))
    return source


def runtime_packages(graph, metadata):
    """Follow target library edges, stopping at build scripts and proc macros.

    Cargo's unit graph has already resolved features, platform predicates and
    resolver-v2 host/target separation for the exact build command. Unlike a
    Cargo.lock walk, it does not guess optional dependencies or feature unions.
    """
    if graph["version"] != 1:
        raise ValueError("Unsupported Cargo unit graph version")
    units = graph["units"]
    roots = [i for i in graph["roots"]
             if units[i]["target"]["name"] == "lakekeeper"
             and units[i]["target"]["kind"] == ["bin"]]
    if len(roots) != 1:
        raise ValueError("Expected exactly one shipped lakekeeper executable")
    packages = {p["id"]: p for p in metadata["packages"]}
    selected, seen, pending = set(), set(), roots[:]
    while pending:
        index = pending.pop()
        if index in seen:
            continue
        seen.add(index)
        unit = units[index]
        if set(unit["target"]["kind"]) & {"custom-build", "proc-macro"}:
            continue
        if unit["mode"] != "build":
            raise ValueError(f"Unexpected runtime compilation mode: {unit['mode']}")
        package = packages[unit["pkg_id"]]  # Missing identities fail closed.
        selected.add((package["name"], package["version"], canonical_source(package["source"])))
        pending.extend(d["index"] for d in unit["dependencies"])
    if len(selected) < 2:
        raise ValueError("Empty or incomplete runtime dependency graph")
    return selected


def partition_lock(lock, selected):
    shipped, other = [], []
    remaining = set(selected)
    for package in lock["package"]:
        key = (package["name"], package["version"], canonical_source(package.get("source")))
        (shipped if key in selected else other).append(package)
        remaining.discard(key)
    if remaining:
        raise ValueError(f"Resolved packages absent from exact lock: {remaining}")
    return shipped, other


def write_lock(path, packages):
    # cargo-audit matches package identities, not dependency edges. These are
    # inventory lockfiles, not inputs for a subsequent Cargo build.
    lines = ["# Generated audit inventory; not a build lockfile", "version = 4", ""]
    for package in packages:
        lines.append("[[package]]")
        for key in ("name", "version", "source", "checksum"):
            if key in package:
                lines.append(f"{key} = {json.dumps(package[key])}")
        lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")


def audit(tool, inventory, database, output):
    result = subprocess.run(
        [str(tool), "audit", "--file", str(inventory), "--db", str(database),
         "--no-fetch", "--json", "--deny", "warnings"],
        text=True, capture_output=True, cwd=output.parent,
    )
    output.write_text(result.stdout, encoding="utf-8")
    output.with_suffix(".stderr.txt").write_text(result.stderr, encoding="utf-8")
    report = json.loads(result.stdout)  # An error/empty report is never clean.
    if result.returncode not in (0, 1) or "vulnerabilities" not in report:
        raise ValueError(f"cargo-audit failed: {result.stderr}")
    findings = all_findings(report)
    if bool(findings) != (result.returncode == 1):
        raise ValueError("cargo-audit exit status disagrees with its report")
    return findings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("architecture", choices=("amd64", "arm64"))
    subject = parser.add_mutually_exclusive_group()
    subject.add_argument("--historical-baseline", action="store_true")
    subject.add_argument("--evaluate-0151", action="store_true",
                         help="Report on the pinned unshipped 0.15.1 candidate; never change admission")
    args = parser.parse_args()
    report_only = args.historical_baseline or args.evaluate_0151
    if args.evaluate_0151:
        lock_path = ROOT / "docs/evals/lakekeeper-0.15.1.lock.json"
        output_name = "rustsec-evaluation-0.15.1"
        title = "unshipped 0.15.1 evaluation (report-only)"
    elif args.historical_baseline:
        lock_path = ROOT / "artifacts/rustsec-historical-baseline.lock.json"
        output_name = "rustsec-historical"
        title = "historical 0.13.4 evidence"
    else:
        lock_path = ROOT / "artifacts/lakekeeper.lock.json"
        output_name = "rustsec"
        title = "shipped-code gate"
    lock = json.loads(lock_path.read_text())
    policy = lock["rustsec"]
    entry = lock["architectures"][args.architecture]
    target = entry["rustTarget"]
    output = ROOT / "security-results" / output_name
    output.mkdir(parents=True, exist_ok=True)
    (output / "policy.json").unlink(missing_ok=True)  # Never reuse a prior complete decision on failure.
    binary = ROOT / ".artifact-bundle" / args.architecture / "lakekeeper"
    if report_only:
        # Historical/evaluation evidence never admits the shipped release.
        archive = output / "subject.tgz"
        verified_download(entry["archive"]["url"], entry["archive"]["sha256"], archive, entry["archive"]["sizeBytes"])
        with tarfile.open(archive) as tar:
            if tar.getnames() != ["lakekeeper"]:
                raise ValueError("Unexpected report subject archive members")
            tar.extractall(output, filter="data")
        archive.unlink()
        binary = output / "lakekeeper"
    if hashlib.sha256(binary.read_bytes()).hexdigest() != entry["binary"]["sha256"]:
        raise ValueError("The audited artifact differs from the shipped binary")
    sections = run(["readelf", "-SW", str(binary)], capture_output=True).stdout
    (output / "elf-sections.txt").write_text(sections)
    if report_only:
        binary.unlink()
    if ".dep-v0" in sections:
        raise ValueError("Embedded cargo-auditable data is now available; audit it directly")

    with tempfile.TemporaryDirectory(prefix="lakekeeper-rustsec-") as work:
        work = Path(work)
        archive = work / "source.tgz"
        verified_download(policy["sourceArchiveUrl"], policy["sourceArchiveSha256"], archive, policy.get("sourceArchiveSizeBytes"))
        with tarfile.open(archive) as tar:
            tar.extractall(work / "source", filter="data")
        source, = (work / "source").iterdir()
        source_size = archive.stat().st_size
        exact_lock = (source / "Cargo.lock").read_bytes()
        (output / "upstream.Cargo.lock").write_bytes(exact_lock)
        if hashlib.sha256(exact_lock).hexdigest() != lock["crateInventory"]["sha256"]:
            raise ValueError("Source archive Cargo.lock differs from the admitted lock")
        toolchain = tomllib.loads((source / "rust-toolchain.toml").read_text())["toolchain"]["channel"]
        if toolchain != policy["toolchain"]:
            raise ValueError("Upstream toolchain pin has drifted")
        run(["rustup", "toolchain", "install", toolchain, "--profile", "minimal", "--target", target])
        env = dict(os.environ, RUSTFLAGS=policy["rustflags"])
        command = ["cargo", f"+{toolchain}", *policy["buildArguments"], "--target", target,
                   "-Z", "unstable-options", "--unit-graph"]
        graph = run(command, cwd=source, env=env, capture_output=True)
        (output / "unit-graph.json").write_text(graph.stdout)
        metadata = run(["cargo", f"+{toolchain}", "metadata", "--locked", "--all-features",
                        "--filter-platform", target, "--format-version", "1"],
                       cwd=source, env=env, capture_output=True)
        (output / "metadata.json").write_text(metadata.stdout)
        if (source / "Cargo.lock").read_bytes() != exact_lock:
            raise ValueError("Cargo changed the upstream lock")
        selected = runtime_packages(json.loads(graph.stdout), json.loads(metadata.stdout))
        shipped, other = partition_lock(tomllib.loads(exact_lock.decode()), selected)
        write_lock(output / "shipped.Cargo.lock", shipped)
        write_lock(output / "build-only-or-unselected.Cargo.lock", other)
        tool_lock = json.loads((ROOT / "artifacts/cargo-audit.lock.json").read_text())
        pin = tool_lock["archives"][args.architecture]
        verified_download(pin["url"], pin["sha256"], work / "audit.tgz", pin["sizeBytes"])
        with tarfile.open(work / "audit.tgz") as tar:
            tar.extractall(work / "audit", filter="data")
        tool, = (work / "audit").glob("*/cargo-audit")
        run([str(tool), "--version"])
        database = work / "advisory-db"
        # Fresh DB each run. Both classifications use the exact same snapshot.
        run(["git", "clone", "--depth", "1", "https://github.com/RustSec/advisory-db.git", str(database)])
        database_sha = run(["git", "-C", str(database), "rev-parse", "HEAD"], capture_output=True).stdout.strip()
        evidence = dict(architecture=args.architecture, target=target,
                        admissionBlocking=not report_only, subject=title,
                        upstreamCommit=lock["upstreamReleaseCommit"],
                        binarySha256=entry["binary"]["sha256"],
                        sourceArchiveSha256=policy["sourceArchiveSha256"], sourceArchiveSizeBytes=source_size,
                        lockUnmodified=True,
                        cargoLockSha256=lock["crateInventory"]["sha256"],
                        toolVersion=tool_lock["version"], toolArchiveSha256=pin["sha256"],
                        advisoryDatabaseCommit=database_sha, command=command,
                        rustflags=policy["rustflags"],
                        inventoryBasis="source release build unit graph; not embedded artifact provenance",
                        shippedPackages=len(shipped), buildOnlyOrUnselectedPackages=len(other))
        (output / "evidence.json").write_text(json.dumps(evidence, indent=2) + "\n")
        # Evaluate both reports before returning failure for shipped code.
        excluded = audit(tool, output / "build-only-or-unselected.Cargo.lock", database,
                         output / "build-only-or-unselected.json")
        runtime_findings = audit(tool, output / "shipped.Cargo.lock", database, output / "shipped.json")
        from rustsec_upstream import ownership, validate_inventory, upstream_markdown, check_report
        proven, paths = validate_inventory(output, lock, args.architecture)
        runtime = [classify(f, report_only=report_only, ownership=ownership(f, proven))
                   for f in runtime_findings]
        other_findings = [classify(f, "build-only-or-unselected") for f in excluded]
        catalog = advisory_catalog(database)
        for row in runtime:
            if row["advisory"]:
                entry = catalog[row["advisory"]]
                # cargo-audit can canonicalize selectors (e.g. implicit ^).
                # The admission rule depends on patch availability, not spelling.
                if entry["package"] != row["package"] or bool(entry["patched"]) != bool(row["patched"]):
                    raise ValueError("Audit report and advisory snapshot disagree")
        catalog_file = output / "advisory-catalog.json"
        catalog_file.write_text(json.dumps(catalog, sort_keys=True) + "\n")
        blocking = [row for row in runtime if row["decision"] == "block"]
        unpatched = [row for row in runtime if row["advisory"] and not row["patched"]]
        policy = dict(schema_version=1, policy_version=POLICY_VERSION, complete=True,
                      architecture=args.architecture, admissionBlocking=not report_only,
                      advisoryDatabaseCommit=database_sha,
                      advisoryCatalogSha256=hashlib.sha256(catalog_file.read_bytes()).hexdigest(),
                      shippedReportSha256=hashlib.sha256((output / "shipped.json").read_bytes()).hexdigest(),
                      runtime=runtime, buildOnlyOrUnselected=other_findings,
                      blocked=bool(blocking))
        (output / "policy.json").write_text(json.dumps(policy, indent=2) + "\n")
        lines = ["## RustSec " + title, "",
                 f"Subject runtime: {len(shipped)} packages, **{len(runtime)} findings**; "
                 f"**{len(blocking)} blocking**, {len(unpatched)} advisories without patches "
                 + ("(report-only)." if report_only else "(report/track)."),
                 "Unshipped subject: all findings report-only." if report_only else
                 "Our-fixable and unclassifiable findings block; verified upstream-only findings are reported.",
                 f"Build-only or unselected: {len(other)} packages, {len(excluded)} report-only findings.",
                 f"Database: `{database_sha}`. No ignore or exemption lists. Policy: {POLICY_VERSION}.",
                 "Yanked crates retain their independent existing admission check.", ""]
        for findings in (runtime, other_findings):
            for finding in findings:
                label = finding["decision"].upper()
                if not report_only and finding["advisory"] and not finding["patched"] and finding["scope"] == "shipped":
                    label = "REPORT/TRACK"
                lines.append(f"- {label}: {cell(finding['package'])} {cell(finding['version'])} "
                             f"{cell(finding['advisory'] or 'yanked')} ({cell(finding['type'])}); "
                             f"patched: {cell(', '.join(finding['patched']) or 'none')}; {cell(finding['reason'])}")
        summary = "\n".join(lines) + "\n"
        print(summary)
        (output / "summary.md").write_text(summary)
        if os.environ.get("GITHUB_STEP_SUMMARY"):
            with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as handle:
                handle.write(summary)
        if not report_only:
            report = upstream_markdown(args.architecture, runtime_findings, runtime, paths)
            (output / "upstream.md").write_text(report)
            check_report(ROOT, lock, args.architecture, report)
        return 0 if report_only else int(bool(blocking))


if __name__ == "__main__":
    raise SystemExit(main())
