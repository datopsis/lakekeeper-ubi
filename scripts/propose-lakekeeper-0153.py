#!/usr/bin/env python3
"""CI-only acquisition: propose reviewed 0.15.3 pins without admitting them."""
import base64
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tarfile
import tempfile
import tomllib
from verified_download import verified_download

COMMIT = "b347211addeb40ff50755776f79ab45e48bc8210"


def api(path):
    return json.loads(subprocess.check_output(["gh", "api", "repos/lakekeeper/lakekeeper/" + path], text=True))


def main():
    lock = json.loads(Path("artifacts/lakekeeper.lock.json").read_text())
    release = api("releases/tags/v0.15.3")
    assert api("git/ref/tags/v0.15.3")["object"] == dict(
        sha=COMMIT, type="commit", url=f"https://api.github.com/repos/lakekeeper/lakekeeper/git/commits/{COMMIT}")
    lock.update(upstreamVersion="0.15.3", upstreamReleaseTag="v0.15.3",
                upstreamReleaseCommit=COMMIT, upstreamReleasePublished=release["published_at"])
    manifest = base64.b64decode(api(f"contents/Cargo.lock?ref={COMMIT}")["content"])
    parsed = tomllib.loads(manifest.decode())
    assert [p["version"] for p in parsed["package"] if p["name"] == "pin-project-lite"] == ["0.2.19"]
    lock["crateInventory"].update(url=f"https://raw.githubusercontent.com/lakekeeper/lakekeeper/{COMMIT}/Cargo.lock",
        sha256=hashlib.sha256(manifest).hexdigest(), sizeBytes=len(manifest), declaredPackages=len(parsed["package"]))
    with tempfile.TemporaryDirectory() as work:
        for arch, entry in lock["architectures"].items():
            name = f'lakekeeper-{entry["rustTarget"]}.tar.gz'
            asset, = [a for a in release["assets"] if a["name"] == name]
            digest = asset["digest"]
            assert re.fullmatch(r"sha256:[a-f0-9]{64}", digest)
            archive = Path(work) / (arch + ".tgz")
            verified_download(asset["browser_download_url"], digest[7:], archive, asset["size"])
            directory = Path(work) / arch
            directory.mkdir()
            with tarfile.open(archive) as tar:
                assert tar.getnames() == ["lakekeeper"]
                member = tar.getmembers()[0]
                assert member.isfile()
                tar.extractall(directory, filter="data")
            binary = directory / "lakekeeper"
            def elf(*args):
                return subprocess.check_output(["readelf", *args, str(binary)], text=True)
            expected_machine = "X86-64" if arch == "amd64" else "AArch64"
            assert expected_machine in elf("-h")
            build_id, = re.findall(r"Build ID: ([a-f0-9]+)", elf("-n"))
            interpreter, = re.findall(r"Requesting program interpreter: ([^\]]+)", elf("-l"))
            needed = sorted(re.findall(r"Shared library: \[([^\]]+)\]", elf("-d")))
            glibc = max(set(re.findall(r"GLIBC_([0-9]+(?:\.[0-9]+)+)", elf("-V"))), key=lambda v: tuple(map(int,v.split('.'))))
            entry["archive"] = dict(name=name,url=asset["browser_download_url"],sizeBytes=asset["size"],sha256=digest[7:])
            entry["binary"] = dict(path="lakekeeper",sizeBytes=binary.stat().st_size,
                                   sha256=hashlib.sha256(binary.read_bytes()).hexdigest(),buildId=build_id)
            entry["runtimeRequirements"] = dict(interpreter=interpreter,maxGlibcSymbolVersion=glibc,neededSharedLibraries=needed)
    Path("lakekeeper-0.15.3.proposed.json").write_text(json.dumps(lock,indent=2)+"\n")


if __name__ == "__main__":
    main()
