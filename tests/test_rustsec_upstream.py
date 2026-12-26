"""Ownership requires the unchanged pinned release lock, never a report flag."""

import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import rustsec_gate as gate
import rustsec_upstream as upstream


class OwnershipTests(unittest.TestCase):
    def fixture(self, root):
        packages = [dict(id=n, name=n, version="1", source="registry+test")
                    for n in ("lakekeeper", "runtime")]
        graph = dict(version=1, roots=[0], units=[
            dict(pkg_id=p["id"], target=dict(name=p["id"], kind=["bin" if i == 0 else "lib"]),
                 mode="build", dependencies=[dict(index=1)] if i == 0 else [])
            for i, p in enumerate(packages)])
        gate.write_lock(root / "upstream.Cargo.lock", packages)
        exact = (root / "upstream.Cargo.lock").read_bytes()
        policy = dict(sourceArchiveSha256="source-hash", toolchain="nightly-test",
                      buildArguments=["build", "--locked"], rustflags="flags")
        lock = dict(rustsec=policy, upstreamReleaseCommit="commit", architectures={
            "amd64": dict(rustTarget="target", binary=dict(sha256="binary-hash"))},
            crateInventory=dict(sizeBytes=len(exact), sha256=hashlib.sha256(exact).hexdigest()))
        evidence = dict(architecture="amd64", target="target", upstreamCommit="commit",
                        binarySha256="binary-hash", sourceArchiveSha256="source-hash",
                        cargoLockSha256=lock["crateInventory"]["sha256"], lockUnmodified=True,
                        command=["cargo", "+nightly-test", "build", "--locked", "--target", "target",
                                 "-Z", "unstable-options", "--unit-graph"], rustflags="flags")
        for filename, data in (("evidence.json", evidence), ("unit-graph.json", graph),
                               ("metadata.json", dict(packages=packages))):
            (root / filename).write_text(json.dumps(data))
        gate.write_lock(root / "shipped.Cargo.lock", packages)
        gate.write_lock(root / "build-only-or-unselected.Cargo.lock", [])
        return lock

    def test_missing_modified_lock_inventory_or_provenance_blocks(self):
        for mutation in ("none", "lock", "inventory", "binary", "commit", "unmodified", "missing", "graph"):
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as work:
                root = Path(work)
                lock = self.fixture(root)
                if mutation in ("lock", "inventory"):
                    filename = "upstream.Cargo.lock" if mutation == "lock" else "shipped.Cargo.lock"
                    with (root / filename).open("a") as f:
                        f.write("# changed\n")
                elif mutation == "missing":
                    (root / "upstream.Cargo.lock").unlink()
                elif mutation == "graph":
                    (root / "unit-graph.json").write_text('{"version":1,"units":[],"roots":[]}')
                elif mutation != "none":
                    path = root / "evidence.json"
                    value = json.loads(path.read_text())
                    value[{"binary": "binarySha256", "commit": "upstreamCommit",
                           "unmodified": "lockUnmodified"}[mutation]] = "wrong"
                    path.write_text(json.dumps(value))
                if mutation == "none":
                    proven, paths = upstream.validate_inventory(root, lock, "amd64")
                    self.assertEqual(len(proven), 2)
                    self.assertIn("lakekeeper 1 → runtime 1", paths.values())
                    self.assertEqual(upstream.ownership(dict(package=dict(name="runtime", version="2")), proven), "unclassifiable")
                else:
                    with self.assertRaises((ValueError, FileNotFoundError)):
                        upstream.validate_inventory(root, lock, "amd64")

    def test_report_badge_and_each_architecture_drift_fail(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            lock = self.fixture(root)
            (root / "docs").mkdir()
            native = {a: upstream.upstream_markdown(a, [], [], {}) for a in upstream.ARCHES}
            text = upstream.header(lock, 0) + "\n".join(native.values())
            (root / upstream.REPORT).write_text(text)
            (root / "README.md").write_text(upstream.badge(0))
            upstream.check_report(root, lock, "amd64", native["amd64"])
            for broken in (upstream.badge(1), upstream.badge(0) * 2,
                           upstream.badge(0).replace("green", "orange"), ""):
                (root / "README.md").write_text(broken)
                with self.assertRaises(ValueError):
                    upstream.check_report(root, lock, "amd64", native["amd64"])
            (root / "README.md").write_text(upstream.badge(0))
            for broken in (text.replace("Cargo.lock", "changed"), text + native["arm64"],
                           text.replace("## amd64", "## drift")):
                (root / upstream.REPORT).write_text(broken)
                with self.assertRaises(ValueError):
                    upstream.check_report(root, lock, "amd64", native["amd64"])
