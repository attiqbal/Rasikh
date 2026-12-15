"""files module (Rasikh 2031, B0): the store behind `contracts.files`.

- models.py: `files_objects`, one row per stored file version (metadata, owner, pupil, scope,
  retention). Bytes are never in the database.
- backends.py: where bytes live: local disk (development, tests) or an S3-compatible bucket in
  the Doha region (production), with SigV4-signed requests and short-lived download links.
- service.py: `DbFileStore`, bound as the default implementation of the contract.
- api.py: the download endpoint that checks local-backend signed links.
- retention.py: the nightly step that deletes files past their `delete_after`.
"""
