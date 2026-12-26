# Upstream RustSec advisories

Upstream release commit: `b347211addeb40ff50755776f79ab45e48bc8210`.
Cargo.lock SHA-256: `994eb0f7fc03d9f28aba9b2eef6cff64722677a2a47ac1bd0d9485cd6caa2cb2`.
Upstream advisories: 5

Owner decision 2026-12-14: our-fixable findings block. Upstream-only findings
are reported only after verifying the unmodified release lock and replaying
its target dependency selection. Missing or unclassifiable evidence blocks.
No-patch advisories retain the 2026-11-27 report/track policy and are excluded
from this count. The badge counts distinct fixable upstream advisory IDs
across both native architectures. CI rejects report or badge drift.

The published binary has no embedded crate inventory. These paths come from
the pinned source release build unit graph, not binary-derived attestation.
Digest pins verify exact bytes, not publisher identity. See [the method](RUSTSEC.md).

Tracking: [one RustSec issue](https://github.com/datopsis/lakekeeper-ubi/issues/38).

<!-- native:amd64:start -->
## amd64

| Advisory | Crate | Shipped | Patched | Type | Severity (CVSS) / aliases | Source dependency path | Upstream tracking |
| --- | --- | --- | --- | --- | --- | --- | --- |
| [RUSTSEC-2026-0194](https://rustsec.org/advisories/RUSTSEC-2026-0194.html) | quick-xml | 0.40.1 | &gt;=0.41.0 | vulnerability | CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:N/I:N/A:H; no aliases | lakekeeper-bin 0.15.3 → lakekeeper 0.15.3 → azure_core 0.21.0 → quick-xml 0.40.1 | https://github.com/tafia/quick-xml/issues/969 |
| [RUSTSEC-2026-0195](https://rustsec.org/advisories/RUSTSEC-2026-0195.html) | quick-xml | 0.40.1 | &gt;=0.41.0 | vulnerability | CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:N/I:N/A:H; no aliases | lakekeeper-bin 0.15.3 → lakekeeper 0.15.3 → azure_core 0.21.0 → quick-xml 0.40.1 | https://github.com/tafia/quick-xml/issues/970 |
| [RUSTSEC-2026-0221](https://rustsec.org/advisories/RUSTSEC-2026-0221.html) | event-listener | 5.4.1 | &gt;=5.4.2 | unsound | not assigned; no aliases | lakekeeper-bin 0.15.3 → lakekeeper 0.15.3 → moka 0.12.15 → event-listener 5.4.1 | https://github.com/smol-rs/event-listener/pull/163 |
| [RUSTSEC-2026-0486](https://rustsec.org/advisories/RUSTSEC-2026-0486.html) | rustix | 1.1.4 | &gt;=1.1.6 | unsound | not assigned; GHSA-jh2m-fhpj-3vr7 | lakekeeper-bin 0.15.3 → lakekeeper 0.15.3 → lakekeeper-io 0.15.3 → azure_identity 0.21.0 → async-process 2.5.0 → rustix 1.1.4 | https://github.com/bytecodealliance/rustix/commit/8e6aaa6713d2bb64b1fdd8c472e3a32a10a76d70 |
| [RUSTSEC-2026-0620](https://rustsec.org/advisories/RUSTSEC-2026-0620.html) | curve25519-dalek | 4.1.3 | &gt;=5.1.0 | vulnerability | not assigned; no aliases | lakekeeper-bin 0.15.3 → lakekeeper-events-nats 0.15.3 → async-nats 0.46.0 → nkeys 0.4.5 → ed25519-dalek 2.2.0 → curve25519-dalek 4.1.3 | https://github.com/dalek-cryptography/curve25519-dalek/issues/934 |
<!-- native:amd64:end -->

<!-- native:arm64:start -->
## arm64

| Advisory | Crate | Shipped | Patched | Type | Severity (CVSS) / aliases | Source dependency path | Upstream tracking |
| --- | --- | --- | --- | --- | --- | --- | --- |
| [RUSTSEC-2026-0194](https://rustsec.org/advisories/RUSTSEC-2026-0194.html) | quick-xml | 0.40.1 | &gt;=0.41.0 | vulnerability | CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:N/I:N/A:H; no aliases | lakekeeper-bin 0.15.3 → lakekeeper 0.15.3 → azure_core 0.21.0 → quick-xml 0.40.1 | https://github.com/tafia/quick-xml/issues/969 |
| [RUSTSEC-2026-0195](https://rustsec.org/advisories/RUSTSEC-2026-0195.html) | quick-xml | 0.40.1 | &gt;=0.41.0 | vulnerability | CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:N/I:N/A:H; no aliases | lakekeeper-bin 0.15.3 → lakekeeper 0.15.3 → azure_core 0.21.0 → quick-xml 0.40.1 | https://github.com/tafia/quick-xml/issues/970 |
| [RUSTSEC-2026-0221](https://rustsec.org/advisories/RUSTSEC-2026-0221.html) | event-listener | 5.4.1 | &gt;=5.4.2 | unsound | not assigned; no aliases | lakekeeper-bin 0.15.3 → lakekeeper 0.15.3 → moka 0.12.15 → event-listener 5.4.1 | https://github.com/smol-rs/event-listener/pull/163 |
| [RUSTSEC-2026-0486](https://rustsec.org/advisories/RUSTSEC-2026-0486.html) | rustix | 1.1.4 | &gt;=1.1.6 | unsound | not assigned; GHSA-jh2m-fhpj-3vr7 | lakekeeper-bin 0.15.3 → lakekeeper 0.15.3 → lakekeeper-io 0.15.3 → azure_identity 0.21.0 → async-process 2.5.0 → rustix 1.1.4 | https://github.com/bytecodealliance/rustix/commit/8e6aaa6713d2bb64b1fdd8c472e3a32a10a76d70 |
| [RUSTSEC-2026-0620](https://rustsec.org/advisories/RUSTSEC-2026-0620.html) | curve25519-dalek | 4.1.3 | &gt;=5.1.0 | vulnerability | not assigned; no aliases | lakekeeper-bin 0.15.3 → lakekeeper-events-nats 0.15.3 → async-nats 0.46.0 → nkeys 0.4.5 → ed25519-dalek 2.2.0 → curve25519-dalek 4.1.3 | https://github.com/dalek-cryptography/curve25519-dalek/issues/934 |
<!-- native:arm64:end -->
