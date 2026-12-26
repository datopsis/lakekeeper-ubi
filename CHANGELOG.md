# Changelog

All notable changes to this project are recorded in this file.

The project follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
but container releases use the upstream-derived format documented in
`docs/VERSION.md` rather than Semantic Versioning.

## [Unreleased]

### Changed

- Upgrade official Lakekeeper binaries from 0.13.9 to 0.15.3 on both native
  architectures to remove yanked pin-project-lite 0.2.17. Preserve all gates
  and runtime assertions. Reject the exact upstream default encryption key.
- This is a breaking minor upgrade: back up PostgreSQL first, stop servers and
  workers, run migration separately, then restart. Authorization, view security,
  S3 signing, task queue names and CA trust change. See
  [the cold-upgrade guide](docs/UPGRADE-0.15.md).

### Fixed

- Refresh both native glibc RPM locks to 2.34-290.el9_9.3 for
  CVE-2026-146838 using the existing CI resolver and verified artifact pins.
- Apply the 2026-12-14 RustSec ownership split: our-fixable and unclassifiable
  findings block; verified upstream-only findings are reported with a generated
  native report, README badge and one tracking issue. No-patch advisories remain
  report/track. Report or badge drift fails CI. Add bounded transient download
  retries with per-attempt integrity checks and mocked-network tests.
- Refreshed both architectures' UBI runtime RPM locks, updating glibc,
  glibc-common and glibc-minimal-langpack from 2.34-290.el9_9 to
  2.34-290.el9_9.2 with regenerated sizes and SHA-256 digests.

- Updated the locked Lakekeeper release to 0.13.9 on both architectures,
  preserving exact-byte acquisition, runtime hardening and all existing gates.
- Added a report-only 0.15.1 evaluation with pinned candidate audit inputs;
  the shipped version remains 0.13.9.
- Added a checksum-pinned prebuilt cargo-audit gate for the release build's
  shipped crate graph. Our-fixable findings without CVE aliases block; build-only
  and unselected findings are separately retained. Known quick-xml 0.40.1
  exposure remains reported, without ignores or downstream patches.

- Gate fixable HIGH/CRITICAL RPM findings on fresh, native UBI repository
  availability using RPM epoch/version/release comparison. Unpublished vendor
  fixes are reported as deferred; available fixes, query failures and fixable
  non-RPM findings remain blocking, without exemption lists. Retain complete
  Trivy/Grype reports and repository evidence, and track deferred-set changes
  in one scheduled issue. Preserve all required job names.
- Include updates to inherited UBI Micro RPMs in the normal two-architecture
  lock resolver, using the same pinned builder repository configuration as the
  vulnerability gate. Regenerated both locks with ten package upgrades per
  architecture, including glibc, libgcc, coreutils and tzdata, from the current
  rolling UBI 9 repositories; the locked base digests and Lakekeeper binary
  remain unchanged.
- Set the image's own full source revision and artifact-lock SHA-256 labels in
  local and CI builds, overriding the inherited UBI revision. Both native
  architecture jobs now inspect and verify these labels against the checkout
  and complete lock file, retaining the measured values in logs and summaries.
- Regenerated the hash-pinned CI tool requirements for the dependency updates,
  including virtualenv's packaging dependency, while retaining filelock 3.x.
- Refreshed the UBI 9.8 Minimal builder and Micro runtime digest pins and
  regenerated both architectures' runtime RPM locks to address fixable image
  vulnerabilities, including PCRE2, builder OpenSSL, and the CA trust store.
- Kept the RPM resolver stage on the host architecture when reading a foreign
  Micro RPM database, preventing an ARM64 resolver from executing on AMD64.

### Added

- Added a focused Phase A TLS qualification to both native image jobs: the pinned
  nginx-ubi proxy profile, loopback REST/metrics isolation, PostgreSQL verify-full
  migration/server checks and URL precedence, and S3 plus real STS AssumeRole
  with per-run private roots and certificate rejection tests. Each job retains a
  sanitized assertion manifest. Existing hardening, key guard, login policy and
  functional/security gates remain unchanged.
- Documented proxy deployment, per-role CA/key mounts, outbound URL settings and
  the narrow loopback/Unix-socket exceptions. Updated the database fixture pin to
  its qualified TLS profile at `0ff367f`; nginx is pinned at `9ef9e82`. The isolated
  S3/STS fixture uses digest-pinned upstream SeaweedFS 4.53 while its Datopsis TLS
  qualification proceeds independently.
- Recorded matching complete TLS manifests with 112 passing assertions per
  native architecture, including real S3 metadata I/O and actual STS sessions.
  PostgreSQL live pools negotiated TLS 1.3; certificate failures remained fatal.

- Switched smoke/storage fixtures and the Compose example to a locally built
  PostgreSQL 18 `datopsis/postgresql-lakekeeper-ubi` image, using one reviewed
  source SHA in `artifacts/postgresql-lakekeeper.commit`. Both native CI jobs
  invoke its own build script and verify the source revision, image revision,
  RPM lock digest, and architecture, recording build duration and image ID.
- Hardened the database fixtures with UID 26, a read-only root, dropped
  capabilities, no-new-privileges, and separate secret-file credentials.
  Explicitly initialize the five extensions as `postgres` using the image's
  packaged SQL, then migrate and serve as the `lakekeeper` database owner.
  Both suites assert the extension set/ownership and restricted application
  role after migration. SeaweedFS remains unchanged.

- Added a read-only RPM lock update workflow that runs the existing resolver
  for both architectures and retains its proposed lock and diff for review.
- Added the Apache License 2.0 for Datopsis-authored work, third-party notices,
  contribution guidance, and a private vulnerability-reporting policy.
- Added Code Owners, a security-aware pull request template, and structured
  public bug-report and private security-reporting routes.
- Established repository guidance for secure, rootless image development and
  review, including the upstream characteristics that make this project differ
  from the organization's RPM-based UBI images.
- Defined the forward-looking first-release roadmap and evidence lifecycle, with
  PostgreSQL as the only catalog backend and warehouse storage, authentication,
  authorization, and event publishing explicitly deferred.
- Defined independent versioning for container releases and repository-only
  revisions, adopted Lakekeeper-version, UBI-major, and UTC release-date
  versioning, prohibited mutable convenience tags, and recorded a pre-1.0
  upstream upgrade policy.
- Added the project overview, intended uses, security design, operator
  responsibilities, rootless runtime model, and release status.
- Added an initial package-manager-free UBI 9 Micro development image built from
  the digest-verified upstream Lakekeeper release binary.
- Added a reviewed artifact lock recording the upstream release tag, archive and
  binary digests, sizes, GNU build IDs, interpreter, highest required glibc
  symbol version, and needed shared libraries for both architectures.
- Added a configuration guide covering the variables this image adds, the
  fail-closed encryption-key contract, the command allowlist, and the explicit
  limits of the guard.
- Added a hardened Compose development stack with a separate one-shot migration
  unit and no default credentials.
- Added a restricted-runtime smoke suite that provisions its own PostgreSQL
  fixture and per-run credentials, and asserts non-root operation, zero
  effective capabilities, `no-new-privileges`, arbitrary-UID operation,
  operation with no writable mount at all, the catalog and management
  endpoints, structured logs, secret non-disclosure, graceful shutdown, and
  actionable negative startup cases.
- Added an artifact-lock consistency check and a runtime-requirement check that
  fails when the shipped binary needs a higher glibc symbol version or a
  different shared-library set than the locked base image provides.
- Added pinned local pre-commit checks for repository hygiene, shell code,
  container build files, GitHub Actions, private keys, and attribution trailers.
- Added least-privilege CI, CodeQL Actions, Trivy configuration, Zizmor, and
  OpenSSF Scorecard workflows with immutable third-party Action references.
- Added grouped Dependabot updates for Actions, pre-commit hooks, and the
  hash-locked CI Python environment.
- Documented the source-independent acquisition, verification, and hermetic
  assembly contract, and stated plainly that upstream publishes no signature or
  checksum file so recorded digests are not publisher verification.

- Added separable acquisition and assembly scripts. `scripts/fetch-artifacts.sh`
  downloads the locked release archive and admits it only after its size,
  digest, and member list match; `scripts/verify-bundle.sh` re-checks the bundle
  immediately before assembly; `scripts/build-image.sh` builds without pulling,
  taking the binary from a named build context; and `scripts/build.sh` runs the
  phases in order for local use. The phases are separable because acquisition and
  assembly have different trust properties and, in a controlled network, run on
  different hosts.
- Removed the release-archive download from the container build, and added a
  check that fails if the Containerfile regains the ability to fetch.
- Added `tests/acquisition.sh`, which corrupts a verified bundle one way per case
  and requires the admission gate to refuse each one, including a lock whose
  recorded ELF facts drift from the bytes it names.
- Documented that the secret encryption key is encryption at rest and unrelated
  to TLS, which Lakekeeper does not terminate, along with the threat model it
  actually addresses.

- Made image assembly hermetic. The build runs with no network and no image
  pulling: runtime packages are acquired and digest-verified beforehand, then
  installed with no repository and no dependency resolution, with Red Hat
  signatures checked against the keys already in the base image's RPM database.
- Added `scripts/update-rpm-lock.sh`, which regenerates the runtime package
  manifest as a reviewable lock change rather than resolving dependencies during
  a build.
- Resolved the runtime package set against the UBI Micro RPM database instead of
  an empty root, which is the genuine delta the final stage needs. This removed
  a duplicated base system, reduced the image from 246.6 MB to 228.8 MB, and cut
  the runtime package manifest to 12 packages.
- Extended the admission gate and its negative tests to cover runtime packages,
  including a tampered package, a missing package, an unlocked extra package,
  and a bundle with no packages at all.
- Added a FIPS analysis recording why this image cannot support a FIPS claim,
  and a container minimization analysis measuring where the image's size
  actually is and what each possible reduction would cost.

- Added a crate inventory. Upstream's `Cargo.lock` is acquired from the pinned
  release commit, digest-verified on the same terms as every other input,
  catalogued with Syft, and scanned with Grype report-only, with the counts
  written to the CI job summary. The shipped binary carries no embedded
  dependency metadata, so this is the only inventory of Lakekeeper's own
  dependencies obtainable, and it is the declared graph from source rather than
  a bill of materials derived from the artifact.
- Added `tests/runtime-dependencies.sh`, which asks the dynamic loader to
  resolve the binary inside the assembled image, confirms the name-resolution
  modules glibc loads with `dlopen` are present, validates the TLS trust
  bundle, and confirms time-zone data survived. Static dependency lists cannot
  catch a missing NSS module, which is how a minimized image fails to reach its
  database while passing every other check.
- Documented the hermetic build: what the property is, why it matters, what it
  does not do, and its indicative effect on cybersecurity control areas,
  including the one control it constrains rather than strengthens.
- Added roadmap sections for cybersecurity control documentation and for the
  tailored SCAP scan profile.

- Inventoried every upstream configuration value whose absence degrades
  security rather than failing, classified each as image-enforced,
  deployment-enforced, or accepted, and recorded why the image enforces only
  the encryption key: it is the one case where every occurrence of the default
  is a mistake.
- Documented what is known about encryption-key rotation, including that it is
  a data operation rather than a restart, and explicitly declined to publish a
  procedure that has not been tested.
- Brought S3-compatible warehouse storage into the first-release boundary, to
  be qualified against SeaweedFS. Excluding it would have produced a catalog
  that starts, reports healthy, and cannot hold a single table.

- Qualified S3-compatible warehouse storage against SeaweedFS. `tests/storage.sh`
  registers a warehouse, creates a namespace and a table, confirms the table's
  metadata reached the object store under the exact prefix the catalog reports,
  loads it back with its schema intact, drops it, and requires warehouse
  registration to fail when the object store rejects the credentials. This is
  the first evidence that the image is a working catalog rather than a server
  that answers.
- Round-tripped real table rows through PyIceberg, an independent
  implementation of the Iceberg specification. Rows are written, read back and
  compared, confirmed to exist as Parquet files in the object store, and read
  again after the catalog is restarted, which proves the commit was durable in
  PostgreSQL rather than held in memory.

### Security






- Made the image fail closed when the secret encryption key is unset. Upstream
  Lakekeeper starts with a publicly known default key and only warns, so a
  deployment can look healthy indefinitely while every stored storage
  credential is decryptable by anyone reading public source. The container now
  refuses to start in that state, exiting `78` (`EX_CONFIG`) with a diagnostic
  that names the variable and never echoes its value.
- Made that behavior configurable through `LAKEKEEPER_UBI_REQUIRE_ENCRYPTION_KEY`,
  which defaults to `true`. Setting it to `false` restores upstream behavior as
  a deliberate, reviewable choice. An unrecognized value is a startup failure,
  so a misspelled toggle cannot quietly disable the control.
- Kept informational subcommands usable without a key, so a container the guard
  refuses to start remains diagnosable. Any unrecognized subcommand, including
  one added by a future upstream release, is treated as requiring the key.
- Documented what the guard does not do: it checks presence rather than
  strength, it cannot undo exposure from a period when no key was set, and an
  operator who overrides the entrypoint bypasses it.
- Recorded the `allow-all` default authorization backend and the pre-bootstrap
  window as deployment-critical operator responsibilities.
- Made the image also refuse to start when `LAKEKEEPER__PG_ENCRYPTION_KEY` is
  set to upstream's published default value. Upstream warns only when the
  variable is absent, so a copied example or a chart default reaches the same
  unsafe state with no signal at all. Measured against the locked version.
- Recorded that a plaintext PostgreSQL connection is silent: with
  `LAKEKEEPER__PG_SSL_MODE` unset the catalog connects without TLS and logs
  nothing, so every query and every encrypted secret blob crosses the network
  in the clear.
- Recorded that audit tracing is enabled by default in practice while the
  upstream configuration reference records the default as `false`.
- Proved the secret encryption key protects a credential that exists. A stored
  storage credential is not readable in a full database dump or in the logs,
  and it still decrypts after a restart, which is required to create a table
  against the object store. Before this, the fail-closed guard protected a code
  path no test had used.
- Removed `openssl-libs` from the image, and with it the only High vulnerability
  finding, an unfixed OpenSSL QUIC server flaw. The binary links no TLS library,
  so OpenSSL was present only because an empty installroot resolved a full base
  system. The removal was a side effect of resolving the package delta
  correctly, not a targeted exclusion.
- Recorded that the UBI Micro RPM database does not describe its own filesystem:
  it reports `tzdata` as installed while shipping none of its 1872 files. This
  image reinstalls it explicitly. A scanner reading that database can report
  packages whose files are absent, in either direction.
