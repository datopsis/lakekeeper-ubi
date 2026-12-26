# Cold upgrade from 0.13.9 to 0.15.3

This pre-1.0 minor upgrade changes behavior. The owner approved 0.15.3 on
2026-12-25 because the 0.13.x lock selects yanked pin-project-lite 0.2.17;
0.15.3 selects 0.2.19. Hash pins verify exact bytes, not publisher identity.
The release binaries are not rebuilt or patched downstream.

## Procedure

1. Stop ingestion, clients, all API instances and all background task workers.
   Arrange a maintenance window; do not run mixed 0.13 and 0.15 servers.
2. **Back up first.** Take and verify a restorable PostgreSQL backup, including
   roles and the configured schema. Securely retain the encryption key, deployment
   configuration and any OpenFGA database/model backup. Protect object storage
   with its own backup/versioning policy: a catalog backup does not restore files.
3. Finish the backup before migration. Long transactions, including pg_dump, can
   prevent migration. Reserve roughly twice the endpoint-statistics table size
   in free disk; upstream estimates about six seconds per million statistics rows.
4. Rehearse on an isolated restored database and isolated storage. Use the same
   encryption key and schema, PostgreSQL TLS verification and restricted database
   owner role. Provision required extensions separately with an administrator.
5. Apply the configuration and policy changes below. Run the new image's
   `migrate` command once as a separate job. Upstream permits skipping intermediate
   releases; migrations run in one PostgreSQL transaction. Migration may also
   update the configured authorization model. Coordinate authorization rollout
   separately; this repository does not modify datopsis-authz.
6. Start only 0.15.3 `serve` instances after migration succeeds. Confirm health,
   management and Iceberg endpoints, authentication, table reads/writes, storage
   credential vending, TLS and STS AssumeRole before restoring client traffic.
   Keep non-root, read-only root, dropped capabilities and no-new-privileges.
7. On failure, stop all new processes and restore the pre-upgrade backup and
   configuration before starting the old image. Do not use `--force-start` to
   bypass schema compatibility or assume binary downgrade reverses migration.

No production database is migrated by this PR. A restore-based production-sized
cold-upgrade rehearsal is an operator requirement, not claimed by fresh-database CI.

## Breaking behavior and operator actions

- 0.14 renames the `tabular_expiration` task queue to `soft_deletion`; update
  queue-specific configuration and monitoring. Rename conflicts return 409
  instead of 404. Namespace move APIs and post-migration normalization hooks
  change management behavior. Check resources with divergent name casing.
- 0.15 requires migration before `serve`; startup also refuses newer/incompatible
  schemas. Migration remains separate from serving in this image.
- OpenFGA introduces `write`; `create` no longer implies seeing other users'
  objects, so grant `describe` where needed. Registering existing files and
  bypassing soft deletion need warehouse `modify`. Review grant automation;
  Terraform provider 0.5.0 and earlier can revoke unknown `write` grants.
- View owners, trusted engines and SECURITY DEFINER/INVOKER semantics change;
  views no longer vend storage credentials. Deploy matching OPA policies and
  review existing view owners. New names reject `+` and control characters.
- S3 system identity access requires `assume-role-arn`, and role assumption
  requires `external-id`. These are distinct from STS vending with explicit
  warehouse credentials; preserve and qualify both configurations as applicable.
- Drop requests default to purge. Unregister/re-register flows must send
  `purgeRequested=false`; locations scheduled for purge stay reserved until the
  task finishes (409 on premature reuse).
- 0.15.2 remote signing requires `allow-object-tagging` for tagging requests,
  and refuses object-copy requests. Enable tagging explicitly only where needed.
- Configured PostgreSQL root certificate files become the exclusive trust source
  with verify-ca/verify-full. Include all required database CAs before upgrading.
  `LAKEKEEPER__PG_SSL_MODE` and `LAKEKEEPER__PG_SSL_ROOT_CERT` retain their names.
  The image now rejects the exact upstream default encryption key, including
  angle brackets, as well as the previously rejected spelling.
- GCS changes SDK: replace `GOOGLE_APPLICATION_CREDENTIALS_JSON` with a mounted
  key file referenced by `GOOGLE_APPLICATION_CREDENTIALS`; use PKCS#8 keys and
  allow direct TLS access to storage.googleapis.com even behind a proxy.
- STACKIT's credential type becomes `stackit-access-key`; regenerate management
  clients. Kafka GSSAPI is unsupported; choose another supported mechanism.
- Audit format becomes 1.1, with event IDs and changed authorization actions;
  update downstream parsers/alerts. Keep clocks synchronized for snapshot checks.
- 0.15.3 updates the console to 0.35.0; LoQE is called SQL, with legacy links
  retained. `LAKEKEEPER__UI__ENABLE_SURVEYS` is ignored since 0.15.2.

Sources: [0.14.0 release](https://github.com/lakekeeper/lakekeeper/releases/tag/v0.14.0),
[0.15.0 release](https://github.com/lakekeeper/lakekeeper/releases/tag/v0.15.0),
[0.15.1 release](https://github.com/lakekeeper/lakekeeper/releases/tag/v0.15.1),
[0.15.2 release](https://github.com/lakekeeper/lakekeeper/releases/tag/v0.15.2),
[0.15.3 release](https://github.com/lakekeeper/lakekeeper/releases/tag/v0.15.3),
[pinned migration guidance](https://github.com/lakekeeper/lakekeeper/blob/b347211addeb40ff50755776f79ab45e48bc8210/docs/docs/concepts.md#upgrades--migration).
