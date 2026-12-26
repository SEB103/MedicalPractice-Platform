# ADR 0007: Encrypted copy of the backups outside the server with restic

Status: accepted (2026-12-26)

## Context

The nightly backups (ADR 0005) lie on the same server as the database. A broken disk, a deleted server
or an intruder would take both. The copy contains patient data, so the storage provider must not be
able to read it.

## Options

1. **restic** - always encrypts before upload, speaks S3 and SFTP, stores unchanged files once, removes
   expired copies itself, one official image.
2. `age` or `gpg` plus `rclone` - two tools, own code for retention and verification.
3. Snapshots of the hosting provider - same provider and account, readable for the provider.

## Decision

Option 1, as an optional container `offsite` (Compose profile, official image pinned by digest).

- It copies each finished backup once, after checking its checksums, and keeps 14 daily, 8 weekly and
  6 monthly copies. The repository is created by hand once, so a typing error in the address cannot
  silently start a new, empty one.
- It sees the backup folder read-only and writes only to `BACKUP_DIR/offsite/`. It has its own
  `status.json` there: two containers writing one file would overwrite each other's result. The
  scheduler reports a failed or missing copy like a failed backup.
- The website container gets neither the backups nor the password or keys of the storage.

## Consequences

- Without `RESTIC_PASSWORD` nobody can read the copy, not even the provider. The server needs the
  password every night; a second copy of it must be kept outside the server.
- Erased patients disappear from the outside copies only when these expire, after up to 6 months. The
  Datenschutzerklärung has to name this period.
- Whoever takes over the whole server also gets the keys and could delete the copies. Versioning or
  object lock at the provider protects against that; it is chosen together with the provider.
- The storage provider needs a data processing agreement (AVV) and a location in the EU.
