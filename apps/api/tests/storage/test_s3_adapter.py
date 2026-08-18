"""Unit tests for S3StorageAdapter's presigned-URL/delete methods (feature 008, T015),
against a stubbed boto3 client — extends 001's ping()-only coverage."""
from unittest.mock import MagicMock

import pytest
from botocore.exceptions import ClientError

from agenith.config import Settings
from agenith.storage.s3_adapter import S3StorageAdapter


@pytest.fixture()
def settings() -> Settings:
    return Settings(
        DATABASE_URL="postgresql+psycopg://u:p@localhost/db",
        REDIS_URL="redis://localhost",
        RUSTFS_ENDPOINT="http://localhost:9000",
        RUSTFS_BUCKET="test-bucket",
        RUSTFS_ACCESS_KEY="key",
        RUSTFS_SECRET_KEY="secret",
        SMTP_HOST="localhost",
        SMTP_PORT=1025,
        SMTP_FROM="noreply@agenith.test",
        STORAGE_PRESIGNED_URL_TTL_SECONDS=120,
    )


@pytest.fixture()
def adapter(settings, monkeypatch) -> tuple[S3StorageAdapter, MagicMock]:
    fake_client = MagicMock()
    monkeypatch.setattr("agenith.storage.s3_adapter.boto3.client", lambda *a, **kw: fake_client)
    return S3StorageAdapter(settings), fake_client


class TestS3StorageAdapterUrls:
    def test_ping_still_works(self, adapter):
        instance, fake_client = adapter
        fake_client.list_buckets.return_value = {"Buckets": []}
        assert instance.ping() is True

    def test_presigned_upload_url_uses_configured_ttl(self, adapter):
        instance, fake_client = adapter
        fake_client.generate_presigned_url.return_value = "https://example.test/put"

        url = instance.presigned_upload_url("k", "text/plain", 1024)

        assert url == "https://example.test/put"
        args, kwargs = fake_client.generate_presigned_url.call_args
        assert args[0] == "put_object"
        assert kwargs["ExpiresIn"] == 120
        assert kwargs["Params"]["Key"] == "k"
        assert kwargs["Params"]["Bucket"] == "test-bucket"
        assert kwargs["Params"]["ContentType"] == "text/plain"

    def test_presigned_download_url_uses_configured_ttl(self, adapter):
        instance, fake_client = adapter
        fake_client.generate_presigned_url.return_value = "https://example.test/get"

        url = instance.presigned_download_url("k")

        assert url == "https://example.test/get"
        args, kwargs = fake_client.generate_presigned_url.call_args
        assert args[0] == "get_object"
        assert kwargs["ExpiresIn"] == 120

    def test_delete_calls_delete_object(self, adapter):
        instance, fake_client = adapter
        instance.delete("k")
        fake_client.delete_object.assert_called_once_with(Bucket="test-bucket", Key="k")


def _client_error(code: str) -> ClientError:
    return ClientError({"Error": {"Code": code, "Message": code}}, "operation")


# Regression: RUSTFS_BUCKET was never provisioned anywhere (not in docker-compose, not in
# scripts/dev-up.sh, not in this adapter) — 001 explicitly deferred "bucket lifecycle" to this
# feature (see ping()'s comment), and 008 never actually implemented it. Confirmed live: every
# presigned upload/download URL 404'd with `NoSuchBucket` on a freshly provisioned RustFS
# instance. ensure_bucket() closes that gap and is called once at API startup (main.py lifespan).
class TestEnsureBucket:
    def test_does_nothing_when_the_bucket_already_exists(self, adapter):
        instance, fake_client = adapter
        fake_client.head_bucket.return_value = {}

        instance.ensure_bucket()

        fake_client.head_bucket.assert_called_once_with(Bucket="test-bucket")
        fake_client.create_bucket.assert_not_called()

    def test_creates_the_bucket_when_missing(self, adapter):
        instance, fake_client = adapter
        fake_client.head_bucket.side_effect = _client_error("404")

        instance.ensure_bucket()

        fake_client.create_bucket.assert_called_once_with(Bucket="test-bucket")

    def test_a_concurrent_create_is_not_an_error(self, adapter):
        instance, fake_client = adapter
        fake_client.head_bucket.side_effect = _client_error("404")
        fake_client.create_bucket.side_effect = _client_error("BucketAlreadyOwnedByYou")

        instance.ensure_bucket()  # must not raise

    def test_an_unrelated_create_failure_propagates(self, adapter):
        instance, fake_client = adapter
        fake_client.head_bucket.side_effect = _client_error("404")
        fake_client.create_bucket.side_effect = _client_error("AccessDenied")

        with pytest.raises(ClientError):
            instance.ensure_bucket()
