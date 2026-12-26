# RustSec gate and upstream ownership

The shipped release is 0.15.3, upgraded in #39. No Lakekeeper source is patched.
The native release lock selects pin-project-lite 0.2.19. Current findings and
counts are generated in [RUSTSEC-UPSTREAM.md](RUSTSEC-UPSTREAM.md); older
0.13.x and candidate evaluations below are historical evidence.
Trivy, Grype, the UBI installable-fix policy, required job names and runtime
hardening remain unchanged. Under the owner decision dated 2026-12-14,
our-fixable findings block; upstream-only findings from the hash-verified,
unmodified release lock are reported in [RUSTSEC-UPSTREAM.md](RUSTSEC-UPSTREAM.md),
the README badge and one tracking issue. No-patch advisories retain the
2026-11-27 report/track policy. Unclassifiable findings and missing evidence block.
There are no advisory ignores or severity/reachability exemptions.

## Inventory and trust boundary

Both locked 0.13.4 and 0.13.9 Linux binaries were downloaded, their archive
hashes compared to GitHub asset metadata, and their ELF sections inspected on
2026-11-19. Neither architecture has `.dep-v0` cargo-auditable metadata.
The archives have no publisher signature. SHA-256 pins establish exact bytes,
not independent publisher identity or reproducible source-to-binary provenance.

Consequently CI reconstructs the dependency selection from the exact release
commit, exact Cargo.lock, upstream nightly pin, RUSTFLAGS and release command:
`cargo build --all-features --release --locked --target <native target>`.
Cargo's `--unit-graph` resolves this command without compiling Rust or executing
build scripts. It distinguishes target/host units and feature selections.
Traversal begins at the shipped `lakekeeper` executable and stops at build
scripts and proc macros, including their dependency subtrees. A crate also used
by a target library stays in the shipped set. Unselected, dev-only and host-only
packages from the full lock are reported separately. Inventory lockfiles preserve
package name, version, source and checksum; their edges are intentionally omitted
because they are audit inventories, never build inputs.

This is source-based reconstruction under upstream's published build recipe,
not artifact-derived proof. Embedded metadata appearing in a future artifact
fails this fallback closed so it can be replaced with a direct binary audit.
Missing roots, unknown package identities, lock drift, fetch failures, malformed
reports and tool failures block; none can be treated as a clean result.

`artifacts/cargo-audit.lock.json` pins official cargo-audit 0.23.0 prebuilt
archives for both native architectures by SHA-256 from GitHub asset metadata.
The tool is not compiled. It runs outside upstream's source directory so the
upstream ignore configuration is not applied. A fresh RustSec DB is cloned per
scan, and both inventories use the same recorded DB commit. Admission depends on
compiled scope and the advisory's `versions.patched` list, never severity,
`informational` type, an ID list, or an exploitability judgment. A non-empty list blocks our-fixable shipped code; proven upstream-only
findings are report/track. An empty list is report/track only. Missing or malformed
patch metadata fails closed. Yanked crates retain their independent existing
check (the current binary has none). Full JSON, stderr, unit graph, metadata, both
inventory locks, ELF sections and provenance are retained under
`security-results/rustsec/` in each native image-security artifact.

Historical 0.13.4 evidence is generated separately under
`security-results/rustsec-historical/` from its pinned archive, source and lock.
Its findings are historical reports, not admission decisions for the new image;
failures to produce the evidence still fail the job. Only the current shipped
0.15.3 inventory determines the new RustSec gate. The existing full-lock
Syft/Grype inventory remains report-only and retained as before.

## quick-xml exposure

The exact locks for 0.13.4 (`9bd377162345b64a716f0a4fcffe4e7e7f3c7534`),
0.13.9 (`a8e013b30e99e5a184486fe166c3ffb3781a7c36`) and researched main
(`21c94e7f597f61dbf9a3d7dad125c1bd66d0b87c`) each contain quick-xml 0.40.1
and 0.41.0. `azure_core` 0.21.0 uses 0.40.1; Lakekeeper's direct signer XML
path uses 0.41.0. Azure is an unconditional Lakekeeper dependency and ADLS is
selected by the release's all-features build. Therefore 0.40.1 is in the
shipped source dependency set, even when an operator configures only S3.

[Upstream PR #1885](https://github.com/lakekeeper/lakekeeper/pull/1885)
explicitly describes this remaining Azure dependency and its upstream advisory
ignores. We do not adopt its reachability exemption. The two HIGH advisories
[RUSTSEC-2026-0194](https://rustsec.org/advisories/RUSTSEC-2026-0194.html) and
[RUSTSEC-2026-0195](https://rustsec.org/advisories/RUSTSEC-2026-0195.html)
concern CPU and namespace-allocation denial of service, respectively, and require
quick-xml >=0.41.0. Library presence is not a demonstration of an exploitable
Lakekeeper endpoint. It is reported as upstream-only under the 2026-12-14 split, after proving
its identity in the unchanged, hash-verified release lock. No reachability
assumption removes it from the inventory or report.

## Existing scanner gap: actual baseline reports

[CI run 43428926884](https://github.com/datopsis/lakekeeper-ubi/actions/runs/43428926884)
passed both native jobs. Its retained report artifacts are
[amd64 14040026111](https://github.com/datopsis/lakekeeper-ubi/actions/runs/43428926884/artifacts/14040026111),
[arm64 14040425144](https://github.com/datopsis/lakekeeper-ubi/actions/runs/43428926884/artifacts/14040425144)
and [crate inventory 14039515035](https://github.com/datopsis/lakekeeper-ubi/actions/runs/43428926884/artifacts/14039515035).
Each Trivy image report has only the redhat OS target (15 findings); each
Grype image report has 18 matches. Neither image report contains quick-xml or a
RustSec ID. The full-lock Grype report has 12 matches and no quick-xml match or
RustSec ID, despite the Syft inventory including quick-xml 0.40.1.

Thus the current gate did not detect these CVE-less RustSec advisories in this
actual evidence. This does not claim that every future Trivy/Grype version or
feed is incapable of matching any CVE-less advisory. Image binary inventory
absence and feed coverage are distinct gaps; scanning the source lock alone
did not close either admission gap. The added native RustSec reports provide
the independent positive detection control.

## Security-relevant changes since 0.13.4

These are release-note claims, not fresh exploit tests:

| Release notes | Security-relevant changes |
| --- | --- |
| [0.13.5](https://github.com/lakekeeper/lakekeeper/releases/tag/v0.13.5) | rustls 0.23.45 and chacha20 0.10.2 dependency updates; notes do not identify advisory IDs. |
| [0.13.6](https://github.com/lakekeeper/lakekeeper/releases/tag/v0.13.6) | Identity-specific private/cache-vary responses; non-ASCII data-access panic fix; IO connect timeouts and bounded batch-delete memory; tighter S3 signing behavior. |
| [0.13.7](https://github.com/lakekeeper/lakekeeper/releases/tag/v0.13.7) | S3 remote-signing/copy and expired-metadata deletion constrained to table locations; unknown signing headers/parameters and mismatched encryption keys refused; legacy external data-path properties rejected; connection-pool exhaustion reduction; rustls/quinn-proto/xxhash-rust fixes for RUSTSEC-2026-0338–0342, -0346–0349 and GHSA-6g2r-675j-hx59. |
| [0.13.8](https://github.com/lakekeeper/lakekeeper/releases/tag/v0.13.8) | Correct GCS vended-token expiry; webpki/ctutils/tokio updates and crypto-bigint removal for RUSTSEC-2026-0381–0383 and -0385–0387. |
| [0.13.9](https://github.com/lakekeeper/lakekeeper/releases/tag/v0.13.9) | libz-sys 1.1.31 for RUSTSEC-2026-0418; zstd-sys/async-compression updates; sqlx cancelled-BEGIN transaction fix; Azure workload-identity credential refresh; no reuse of read signatures. |

0.13.9 also adds upstream ignores for remaining zstd advisories, build-only zip
(RUSTSEC-2026-0429), parquet/thrift (RUSTSEC-2026-0435), and unmaintained
pin-utils (RUSTSEC-2026-0441). **Ignores are not security fixes** and are not
inherited by this gate. CI reports the full current advisory set and its exact
compiled/build-only classification rather than assuming these changes make the
release clean.

## Why 0.15 is a separate decision

[0.15.0](https://github.com/lakekeeper/lakekeeper/releases/tag/v0.15.0) changes
OpenFGA privileges/model enforcement, view security/credentials, audit records
(format 1.1), GCS to Google's official SDK, caches and task-worker behavior.
It includes breaking behavior and upgrade instructions. Read those alongside
[0.15.1](https://github.com/lakekeeper/lakekeeper/releases/tag/v0.15.1), which
adds console/managed-warehouse changes, listing/purge/concurrency corrections,
GCS HNS fixes and quinn-udp's RUSTSEC-2026-0538 update. A pre-1.0 minor jump
requires owner approval and requalification, including the authz library's
integration. It is outside this patch upgrade.

## Qualification

Local checks are lint, unit tests, YAML validation and LF checks only. No image
build, vulnerability scan or native runtime suite runs locally. The existing
GitHub Actions jobs supply all build/scan/native evidence; their exact results
and any unresolved failures are recorded in the PR. Both new binaries were
measured to require at most glibc 2.34 and the unchanged libc/libm/libresolv/
libgcc_s/loader set. The published default encryption key is unchanged in source;
CI retains the existing guard, hardening, provenance, smoke, S3 and TLS tests.
Source review found a pre-existing guard limitation: upstream's
`DEFAULT_ENCRYPTION_KEY` includes surrounding angle brackets, whereas this
repository's `UPSTREAM_DEFAULT_KEY` literal does not. The guard's known-value
comparison therefore does not cover that exact upstream literal. Its missing-key
check remains in place. This PR leaves the guard/tests unchanged as requested;
this finding requires follow-up and must not be represented as qualified
rejection of upstream's exact default.
The older TLS qualification record remains historical 0.13.4 evidence, not
qualification of 0.13.9.

## Separate 0.15.1 evaluation

The report under [docs/evals](evals/lakekeeper-0.15.1.md) concerns an unshipped
candidate, not a version upgrade. The explicit `--evaluate-0151` mode uses a
separate pinned manifest and report directory. Its findings are report-only;
errors still fail the step. The default shipped 0.15.3 gate is unchanged and
enforces ownership and report freshness with no ignores. Candidate evidence cannot admit image bytes.


## Tracking upstream-only and no-patch advisories

The existing scheduled notification job (same job name and permissions) also
runs `scripts/track_unpatched_rustsec.py`. It maintains **one RustSec issue**,
identified by a stable marker, across both architectures; the UBI tracking issue
is unchanged. Issue creation/updates can run only on scheduled main-branch CI,
never PRs, pushes or manual dispatch. No issue is created by the PR's tests.
The owner also authorized creating the initial issue from both native PR artifacts.
Subsequent automatic updates remain restricted to scheduled main runs.

Each native RustSec artifact now retains `policy.json` and a digest-bound
`advisory-catalog.json` from the same fresh DB as the raw audit. The tracker
requires exactly one complete admission report per architecture, verifies hashes
and provenance, and recomputes policy from raw findings. Missing, duplicate,
incomplete, malformed or inconsistent evidence cannot clear tracked findings.
Native jobs can fail on our-fixable advisories or report drift while still
supplying valid tracking evidence. All no-patch shipped findings appear in the job summary.

The issue retains identities observed without patches or classified upstream-only. It comments only
when their set or relevant state changes: new/removal from shipped code, a new
patched range, withdrawal, or changed RustSec remediation/replacement guidance.
An unchanged set causes no comment for a new run, timestamp, DB revision or
unrelated advisory. A patch appearing is explicitly flagged **FIX NOW AVAILABLE**
and blocks when that affected crate is our-fixable; verified upstream-only
crates remain reported. State is retained
even after a finding disappears, so a new fix is not mistaken for disappearance.
A previously posted notification is recognized on retry if its body update failed.

RustSec does not provide a structured replacement field. Its advisory text and
references describe alternatives (for example chrono recommends jiff/time).
Changes there are flagged **REMEDIATION/REPLACEMENT GUIDANCE CHANGED** for review;
this is not an automatic claim of equivalent replacements or approval to switch
crates. The tracker does not crawl linked sites or discover alternatives that
have not been recorded in RustSec. No per-crate replacement map is maintained.

[Policy measurement](evals/2026-11-27-rustsec-policy.md) classifies the retained
24 findings: **21 blocking, 3 report/track**, plus 9 build-only/unselected reports
on each architecture. This is a policy reclassification, not remediation. New CI
uses a fresh DB and retains any additional findings rather than freezing counts.

## Generated report and badge

Each native job retains `upstream.Cargo.lock`, the unit graph, metadata and
both derived inventories. Ownership validation replays selection and requires
exact name/version/source/checksum membership in the pinned release lock,
unchanged lock bytes, binary digest, source archive digest and build command.
An upstream flag alone is never sufficient. Any finding outside that proven
inventory is unclassifiable and blocks, even without a patched range.

Each native job compares its complete report section with the committed report;
both jobs are required. The report header and badge count distinct fixable
upstream advisory IDs across the union of both sections. Duplicate sections,
missing sections, altered metadata or a stale badge fail CI. No-patch findings
stay visible in the full artifacts and the same issue, outside this badge count.
To regenerate using downloaded CI reports only:

```sh
python3 scripts/rustsec_upstream.py /path/to/both-native-artifacts --write
```

This command requires exactly one complete, validated admission report per
architecture. It does not fetch artifacts, build images or run scanners.
Downloads make at most three attempts with backoff for connection errors,
timeouts, HTTP 429 and 5xx. Other HTTP errors and integrity failures stop
immediately; every successful body is size-checked and SHA-256 checked before
admission. HTTPS downgrades and certificate verification failures are rejected.

## 0.15.3 native refresh (2026-12-26)

Both native artifacts from run 51906405097 validate the 0.15.3 release lock and
produce five distinct fixable upstream advisory IDs. No-patch findings stay
outside the badge count. There are no unclassifiable findings. The native OS
gates pass with no errors; the refreshed RPM resolver proposes no changes.
Glibc 2.34-290.el9_9.3 is already pinned and shadow-utils is absent from both
final-image RPM inventories. This does not assert that build-stage RPMs are
absent or that all unfixed vulnerabilities are resolved.

The pin-project-lite 0.2.17 blocker is removed: shipped selection now contains
0.2.19 and cargo-audit does not report it yanked. However, both native audits
report serde and serde_core 1.0.229 as yanked. Those shipped crates remain
blocking under the independent yanked control, even though they are upstream
owned. serde_derive 1.0.229 is separately reported in the build-only/unselected
inventory. No upstream lock modification or exemption is applied.
