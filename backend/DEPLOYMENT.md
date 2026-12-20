# Production startup

Run commands from the repository root so `backend.app:app` and the root `.env`
are resolved correctly. Install the pinned dependencies with:

```powershell
.\.venv\Scripts\python.exe -m pip install -r .\backend\requirements.txt
```

Configure deployment environment variables outside source control:

- `APP_ENV=production`
- `SECRET_KEY` with a randomly generated value of at least 32 characters
- `TRUSTED_HOSTS` as a comma-separated allowlist of the Render hostname and
  any custom host names
- `RATELIMIT_STORAGE_URI` using the shared Redis service's authenticated
  `rediss://` URL (TLS is required in production)
- `NOTE_STORAGE_BACKEND=upstash_blob`
- `UPSTASH_BLOB_TOKEN` from a **private** Upstash Blob bucket
- `DATABASE_URL` from Neon, using its pooled hostname and TLS enabled; or the
  existing `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, and `DB_PASSWORD`
  settings
- `DB_SSLMODE=require` for Neon (the application also accepts `verify-ca` or
  `verify-full` when the database provider supplies the required certificates)
- Optional `DB_CONNECT_TIMEOUT` (defaults to 5 seconds), `DB_SSLROOTCERT`,
  `DB_SSLCERT`, and `DB_SSLKEY` when the database service requires them
- `TRUST_PROXY_HEADERS=true` and `TRUSTED_PROXY_COUNT` set to the verified
  number of trusted proxy hops. The Render blueprint uses one hop; confirm
  this against the active service's proxy path before enabling it.

## Vercel deployment

Set the Vercel project Root Directory to the repository root. The root
`pyproject.toml` points Vercel's Python runtime to `backend.app:app`, and the
root `requirements.txt` includes the pinned backend dependencies. Vercel loads
the Flask WSGI application directly; it does not use the Render Waitress
startup command. Keep Python's default Vercel runtime version or select a
supported Python version in the project configuration.

Vercel serves files from the root `public/` directory through its CDN. The
project keeps deployment copies of `backend/static/css/style.css` and
`backend/static/js/script.js` at `public/static/`, matching the URLs generated
by Flask. Keep those copies synchronized when either backend static source
file changes. Templates remain in `backend/templates` and are loaded by Flask.

The app accepts PDFs up to 5 MB, while Vercel Functions normally cap request
bodies at 4.5 MB. On Vercel, admins upload PDFs directly from the browser to
the private Upstash Blob bucket using a short-lived URL scoped to one generated
object name and the exact PDF size/type. Flask issues that URL only to an
authenticated admin, then validates the stored PDF structure before recording
the note. Configure the bucket's CORS allowlist to include
`https://ilmora-seven.vercel.app` (and any other permanent app domain) if the
bucket does not allow that origin by default. Downloads first pass through the
Flask attachment authorization route, which then redirects to an object-scoped
signed read URL that expires after five minutes. The URL is temporary and is
not stored in PostgreSQL.

Enable access to Vercel system environment variables in the project settings.
The app adds `VERCEL_PROJECT_PRODUCTION_URL` to its trusted-host allowlist,
which gives the stable production domain (including `ilmora-seven.vercel.app`)
without trusting each temporary deployment URL. The app does not add
`VERCEL_URL`, since that name is deployment-specific. Set `TRUSTED_HOSTS` for
any additional permanent custom domains.

Set `RATELIMIT_STORAGE_URI` in Vercel's Production environment to the
authenticated TLS Redis **TCP** URL for the Upstash database. Production
configuration requires the `rediss://` scheme, a host, and Redis credentials.
The limiter reads `RATELIMIT_STORAGE_URI` directly. Upstash's
`UPSTASH_REDIS_REST_URL` and `UPSTASH_REDIS_REST_TOKEN` are HTTP API settings
and are not used by Flask-Limiter's Redis storage backend; setting only those
two variables will not configure the limiter.

Also set the production environment variables listed above: `APP_ENV`,
`SECRET_KEY`, `DATABASE_URL` (or the individual `DB_*` connection settings),
`DB_SSLMODE`, `NOTE_STORAGE_BACKEND`, and `UPSTASH_BLOB_TOKEN`. `APP_ENV` must
be `production`; `DB_SSLMODE` must enable TLS. Keep all secret values in
Vercel's environment settings, never in the repository. Vercel's local
filesystem is ephemeral, so production note attachments must use the private
Upstash Blob backend.

## Render Free startup

The root `render.yaml` describes the repository root, pinned dependency
installation, health check, production storage mode, and Waitress startup. It
sets `autoDeploy: false`; connecting the repository does not automatically
deploy each later push. Review the service hostname and the environment entries
before creating a Render service. Add the secret values only in Render's
environment settings. Do not put credentials in `render.yaml` or Git.

The configured command binds to all interfaces and uses Render's `PORT`:

```sh
waitress-serve --listen=0.0.0.0:$PORT backend.app:app
```

For local Windows development, continue to run:

```powershell
.\.venv\Scripts\waitress-serve.exe --listen=127.0.0.1:8080 backend.app:app
```

Render terminates public HTTPS and forwards requests to the service. Do not
enable Flask debug mode in production. Render Free services sleep after idle
time and their local filesystem is ephemeral; first requests after sleep can
be delayed and uploaded files must not depend on local disk.

Forwarded headers are ignored by default. Only set `TRUST_PROXY_HEADERS=true`
when the app can be reached exclusively through trusted proxies that overwrite
forwarded headers. Set `TRUSTED_PROXY_COUNT` to the exact number of trusted
proxies in that request path (between 1 and 10). The app then trusts only that
many `X-Forwarded-For` and `X-Forwarded-Proto` entries; it never trusts
`X-Forwarded-Host`. Keep the upstream listener private so clients cannot bypass
the proxy. Flask-Limiter uses the resulting `request.remote_addr`, which
ProxyFix adjusts to the forwarded client IP when this option is enabled.

`/health` is a liveness check and never contacts backing services. `/ready` is
an optional readiness probe: it runs a read-only `SELECT 1` and pings Redis
when Redis storage is configured. It returns only a generic ready/not-ready
status; it does not expose dependency diagnostics.

Production logs are JSON records written to stderr. They contain timestamps,
severity, request IDs, method, endpoint, response status, and client IP where
available. Request bodies, query strings, cookies, credentials, and exception
messages are not logged.

For local development, continue to run:

```powershell
.\.venv\Scripts\python.exe .\backend\app.py
```

Local development may omit `APP_ENV` (defaults to development), Redis (the
limiter uses process-local memory), `DB_SSLMODE` (libpq's default is retained),
and `DB_CONNECT_TIMEOUT` (defaults to 5 seconds). `NOTE_STORAGE_BACKEND`
defaults to `local`, with `NOTE_UPLOAD_DIR` or the private
`backend/uploads/notes` directory used for PDFs. `TRUSTED_HOSTS` is optional
locally; trusted forwarded headers remain disabled unless explicitly enabled.

## Private note attachments

The application uses a storage adapter. Local development defaults to the
filesystem; `NOTE_UPLOAD_DIR` may point to an absolute path or a repository
relative path outside Flask's public static tree. Production requires
`NOTE_STORAGE_BACKEND=upstash_blob` and `UPSTASH_BLOB_TOKEN`. Create the bucket
as **private** in the Upstash console before using its token. A public bucket
is rejected before attachment bytes are written, and the application never
returns Blob URLs to users.

Uploads retain the existing PDF validation and opaque names. The existing
`/attachments/notes/<filename>` Flask route checks the note status and access
before reading from the configured storage. Downloads remain attachments with
`nosniff`; published-note access and admin-only draft access are preserved.
Existing local and legacy files are checked as fallbacks, but Render Free's
filesystem is not persistent, so that fallback is only useful while those
files are actually present in the running instance.

### Existing PDF migration requirement

Before production traffic is directed to Render, copy each existing PDF to the
private Blob bucket under `notes/<existing-opaque-filename>`. Keep the original
local file URLs and PostgreSQL rows unchanged; the application derives the Blob
object key from the filename. Verify every referenced object can be downloaded
through the authenticated Flask route before relying on it. This code change
does not migrate or delete files. Retain a separate protected backup of the
source PDFs until verification and recovery requirements are met.

Upstash Blob's free allowance currently has finite storage, egress, and
operation limits. Keep an eye on usage; exceeding free operation/egress caps
can interrupt access for the rest of the billing month, while exceeding
storage makes the bucket read-only. Keep the bucket token server-side only.

### Neon schema diagnosis and safe setup

The application does not run schema DDL at startup. `backend/schema/ilmora_schema.sql`
is the schema-only baseline for a known-empty database; it is not safe to apply
blindly to an existing database. The scripts below do not load the root `.env`
file. They require an explicitly supplied process environment connection and
TLS (`DB_SSLMODE` or `DATABASE_URL`'s `sslmode`). They never print connection
strings or credentials.

First identify the Neon project, branch, and database privately from the
`DATABASE_URL` configured in Vercel. In that exact database's Neon SQL Editor,
run this read-only inspection. It returns the current database, schema, path,
and presence of Ilmora tables; it does not change data or schema.

```sql
SELECT current_database() AS database_name,
       current_schema() AS current_schema,
       current_setting('search_path') AS search_path;

SELECT table_schema, table_name
FROM information_schema.tables
WHERE table_type = 'BASE TABLE'
  AND table_name IN (
    'users', 'subjects', 'courses', 'lessons', 'enrollments',
    'course_subjects', 'lesson_progress', 'notes', 'contact_messages'
  )
ORDER BY table_schema, table_name;
```

For automated column validation, set the chosen database connection in the
local process environment through an approved secret manager (not a command
argument or a checked-in file), then run from the repository root. The script
requires an expected database name and reports the actual one without printing
the connection string:

```powershell
.\.venv\Scripts\python.exe .\backend\diagnose_schema.py `
  --expected-database '<database-name-verified-in-Neon>'
```

The diagnostic is read-only. It checks the active database, current schema,
effective `search_path`, all nine required public tables, required column
types/lengths/nullability/defaults/identity properties, and primary keys. A
missing table is distinct from an existing incompatible table. If the
diagnostic reports a database mismatch or that `public` is not in the effective
path, or if a required table exists only in another schema, stop; do not run
setup. Runtime SQL failure logs include SQLSTATE and safe schema/relation names
when PostgreSQL supplies them, but never include exception text or credentials.

The setup script defaults to a dry run and only plans missing tables:

```powershell
.\.venv\Scripts\python.exe .\backend\apply_missing_schema.py `
  --expected-database '<database-name-verified-in-Neon>'
```

After confirming the expected database, review the dry-run output and take a
verified database backup. To apply, repeat with `--apply`:

```powershell
.\.venv\Scripts\python.exe .\backend\apply_missing_schema.py `
  --expected-database '<database-name-verified-in-Neon>' --apply
```

The script rechecks the database identity and schema inside a transaction under
an advisory lock. It creates only currently missing tables, with their baseline
constraints and indexes; it adds the timestamp function/triggers only for new
tables that need them. Existing tables are never altered. If an existing table
or view has an incompatible required column or primary key, if a required table
exists only outside `public`, if the database name differs, or if `public` is
not in the active search path, it stops and rolls back. The script contains no
row insert/update/delete, truncate, or drop
operation. Running it again after success is a no-op. It is an explicit
operator tool and is not run during Vercel startup.

### Neon backups

For the application, use Neon’s pooled connection URL with TLS enabled. The
application accepts `DATABASE_URL` as well as the individual `DB_*` settings;
it requires a TLS mode in production and does not print the URL or credentials.
The repository includes `backend/schema/ilmora_schema.sql` as the schema-only
baseline. Apply it once to a new, empty Neon database using a restricted
operator connection before starting the app. Do not configure an automatic
migration or pre-deploy command for the free service.

For `backend/backup_database.py`, use an administrative machine with PostgreSQL
client tools installed. The utility currently takes `DB_HOST`, `DB_PORT`,
`DB_NAME`, `DB_USER`, and `DB_PASSWORD` from the root `.env`; use Neon's direct
connection endpoint for `pg_dump` where possible, enable TLS with
`DB_SSLMODE=require`, and keep the environment file out of Git. Verify each
archive before copying it to encrypted, access-controlled off-host storage.
Restore drills must target a separate empty test database only. The app's
Render filesystem and the Blob bucket are not a substitute for PostgreSQL
backups; back up PDFs separately and keep the object key mapping recoverable.

## PostgreSQL backup and restore safety

`backend/backup_database.py` writes a timestamped custom-format archive under
the root `backups/` directory. It creates files exclusively (never overwrites)
and retains an archive only after `pg_restore --list` succeeds. That listing
checks archive readability; it is not a substitute for a restore drill.

Keep backups out of Git (the root `backups/` path is ignored). Store encrypted
copies in access-controlled storage separate from the application host. Use
strong encryption at rest, preferably client-side before off-host transfer,
and keep encryption keys separately in a secrets manager. Define a retention
policy (for example, daily, weekly, and monthly recovery points) and make sure
retention automation never removes the only verified copy. The backup utility
does not automatically prune or encrypt archives.

### Restore drill to a separate test database only

Never use the production database name as the restore target. Use a dedicated,
empty database named `ilmora_restore_test`; do not use `--clean` or `--create`.
First verify the archive listing, then create the test database and restore into
that explicit target. Substitute connection placeholders locally and allow the
tools to prompt for the password; do not put a password in a command or shell
history.

```powershell
$pgBin = 'C:\Program Files\PostgreSQL\18\bin'
$archive = '.\backups\<verified-backup-filename>.dump'
$testDatabase = 'ilmora_restore_test'

& "$pgBin\pg_restore.exe" --list $archive
if ($LASTEXITCODE -ne 0) { throw 'Archive verification failed; stop here.' }

& "$pgBin\createdb.exe" --host '<test-db-host>' --port '<port>' `
  --username '<test-db-user>' --password $testDatabase
if ($LASTEXITCODE -ne 0) { throw 'Test database creation failed; stop here.' }

& "$pgBin\pg_restore.exe" --host '<test-db-host>' --port '<port>' `
  --username '<test-db-user>' --password --no-owner --no-acl `
  --exit-on-error --dbname $testDatabase $archive
if ($LASTEXITCODE -ne 0) { throw 'Restore to the test database failed.' }
```

Use a test PostgreSQL instance or credentials restricted to the test database
where possible. Confirm the target is exactly `ilmora_restore_test` before
running the restore. No restore is run by the application or backup utility.
