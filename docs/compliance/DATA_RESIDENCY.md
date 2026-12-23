# Data residency: Doha region

Children's data is special-nature data (PDPPL Art. 16). Rasikh keeps all stored personal data in
Qatar.

- **Files.** `app/modules/files/backends.py` refuses to start outside development unless the
  bucket's region is in `EXAMUTOR_FILES_ALLOWED_REGIONS` (default `me-central1`, Google Cloud's
  Doha region, opened 2023). Local-disk storage is refused outside development. Tested in
  `tests/test_files_store.py`.
- **Database.** Deploy PostgreSQL in the same region (deployment setting; not enforced in code).
- **Bucket settings to apply at deployment:** uniform bucket-level access, no public access,
  object versioning off (Rasikh versions files itself), and CMEK if the authority asks for
  customer-managed keys.
- **Open item.** If a caller's transaction rolls back after an upload, its bytes stay in the
  bucket with no row and no way to sign a link. A weekly reconciliation (list the bucket, delete
  keys with no `files_objects` row older than a day) is still to be built.
- **Keys.** HMAC keys for the S3-compatible API come only from the environment
  (`EXAMUTOR_FILES_ACCESS_KEY`, `EXAMUTOR_FILES_SECRET_KEY`), held by a service account limited
  to this bucket.
- **Links.** Files are always served through Rasikh's own address, never straight from the
  bucket. Downloads use signed links that expire in 5 minutes by default (1 hour at most),
  generated only after the owning feature has checked the person (invariant 7).
- **Outside Qatar.** Only optional processors (AI model provider, meeting providers, email) may
  receive data outside Qatar, each listed in the record of processing with its terms and only
  after the controller agrees in writing.
