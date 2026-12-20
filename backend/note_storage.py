"""Private storage backends for study-note PDF attachments."""

import os
import re
from pathlib import Path


_SAFE_FILENAME = re.compile(r"[0-9a-f]{32}(?:_[A-Za-z0-9._-]+)?\.pdf\Z")


class NoteStorageError(Exception):
    """A storage error safe for the application to handle generically."""


def validate_note_storage_configuration(
    app_env=None,
    backend=None,
    blob_token=None,
):
    """Validate the selected backend without revealing credential values."""
    app_env = (app_env if app_env is not None else os.getenv("APP_ENV", "development"))
    backend = (backend if backend is not None else os.getenv("NOTE_STORAGE_BACKEND", "local"))
    backend = backend.strip().lower()

    if backend not in {"local", "upstash_blob"}:
        raise RuntimeError("NOTE_STORAGE_BACKEND must be local or upstash_blob.")

    if app_env.strip().lower() == "production" and backend != "upstash_blob":
        raise RuntimeError("Production requires NOTE_STORAGE_BACKEND=upstash_blob.")

    if backend == "upstash_blob":
        blob_token = blob_token if blob_token is not None else os.getenv("UPSTASH_BLOB_TOKEN", "")
        if not blob_token.strip():
            raise RuntimeError("UPSTASH_BLOB_TOKEN is required for Upstash Blob storage.")

    return backend


def _validate_filename(filename):
    if not isinstance(filename, str) or _SAFE_FILENAME.fullmatch(filename) is None:
        raise NoteStorageError("Invalid attachment key.")


class LocalNoteStorage:
    """Filesystem backend preserving local development behavior."""

    def __init__(self, upload_directory):
        self.upload_directory = Path(upload_directory)

    def save(self, filename, content):
        _validate_filename(filename)
        try:
            self.upload_directory.mkdir(parents=True, exist_ok=True)
            with (self.upload_directory / filename).open("xb") as target:
                target.write(content)
        except Exception as error:
            raise NoteStorageError("Could not store the attachment.") from error

    def read(self, filename):
        _validate_filename(filename)
        try:
            path = self.upload_directory / filename
            if not path.is_file():
                return None
            return path.read_bytes()
        except Exception as error:
            raise NoteStorageError("Could not read the attachment.") from error

    def delete(self, filename):
        _validate_filename(filename)
        try:
            (self.upload_directory / filename).unlink(missing_ok=True)
        except Exception as error:
            raise NoteStorageError("Could not remove the attachment.") from error


class UpstashBlobNoteStorage:
    """Private Upstash Blob backend; never returns provider URLs to callers."""

    def __init__(self, bucket):
        self.bucket = bucket

    @classmethod
    def from_environment(cls):
        try:
            from upstash_blob import Bucket

            return cls(Bucket.from_env(enable_telemetry=False))
        except Exception as error:
            raise NoteStorageError("Private attachment storage is unavailable.") from error

    @staticmethod
    def _key(filename):
        _validate_filename(filename)
        return f"notes/{filename}"

    def save(self, filename, content):
        key = self._key(filename)
        try:
            # Resolve bucket visibility before sending any attachment bytes.
            if self.bucket.public_url(key) is not None:
                raise NoteStorageError("The attachment bucket must be private.")
            stored = self.bucket.put(
                key,
                content,
                content_type="application/pdf",
                allow_overwrite=False,
            )
            # A private bucket has no object URL. Fail closed if the supplied
            # bucket token is for a public bucket and remove the object.
            if getattr(stored, "url", None):
                self.bucket.delete(key)
                raise NoteStorageError("The attachment bucket must be private.")
        except NoteStorageError:
            raise
        except Exception as error:
            raise NoteStorageError("Could not store the attachment.") from error

    def create_signed_upload(self, filename, size):
        key = self._key(filename)
        try:
            if self.bucket.public_url(key) is not None:
                raise NoteStorageError("The attachment bucket must be private.")
            upload = self.bucket.signed_upload_url(
                key,
                expires_in=300,
                content_type="application/pdf",
                size=size,
                allow_overwrite=False,
            )
            return {"url": upload.url, "headers": dict(upload.headers)}
        except Exception as error:
            raise NoteStorageError("Could not prepare the attachment upload.") from error

    def create_signed_download(self, filename, download_name):
        key = self._key(filename)
        try:
            if self.bucket.public_url(key) is not None:
                raise NoteStorageError("The attachment bucket must be private.")
            if not self.bucket.exists(key):
                return None
            download = self.bucket.signed_read_url(
                key,
                expires_in=300,
                download_as=download_name,
                content_type="application/pdf",
            )
            return download.url
        except Exception as error:
            raise NoteStorageError("Could not prepare the attachment download.") from error

    def read(self, filename):
        key = self._key(filename)
        try:
            if not self.bucket.exists(key):
                return None
            return self.bucket.get(key).content
        except Exception as error:
            raise NoteStorageError("Could not read the attachment.") from error

    def delete(self, filename):
        key = self._key(filename)
        try:
            self.bucket.delete(key)
        except Exception as error:
            raise NoteStorageError("Could not remove the attachment.") from error
