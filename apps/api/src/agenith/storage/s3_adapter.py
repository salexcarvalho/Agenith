import boto3
from botocore.exceptions import BotoCoreError, ClientError

from agenith.config import Settings


class S3StorageAdapter:
    def __init__(self, settings: Settings) -> None:
        self._bucket = settings.RUSTFS_BUCKET
        self._ttl_seconds = settings.STORAGE_PRESIGNED_URL_TTL_SECONDS
        self._client = boto3.client(
            "s3",
            endpoint_url=settings.RUSTFS_ENDPOINT,
            aws_access_key_id=settings.RUSTFS_ACCESS_KEY,
            aws_secret_access_key=settings.RUSTFS_SECRET_KEY,
        )

    def ping(self) -> bool:
        try:
            # Reachability/credentials check, independent of whether RUSTFS_BUCKET has been
            # provisioned yet — bucket lifecycle is a later spec's concern (008-files-storage),
            # not this foundation's.
            self._client.list_buckets()
            return True
        except (BotoCoreError, ClientError):
            return False

    def ensure_bucket(self) -> None:
        """Idempotent create-if-missing for `RUSTFS_BUCKET` (008-files-storage: bucket
        lifecycle, deferred by 001's foundation — see `ping()`'s comment above). Called once at
        API startup so a freshly provisioned RustFS instance doesn't 404 every upload/download
        with `NoSuchBucket` until someone creates the bucket by hand. Safe to call on every boot:
        a concurrent create from another replica surfaces as `BucketAlreadyOwnedByYou` (RustFS)
        or `BucketAlreadyExists`, both treated as success; any other error propagates so a real
        misconfiguration (bad credentials, unreachable endpoint) fails startup loudly instead of
        being silently swallowed.
        """
        try:
            self._client.head_bucket(Bucket=self._bucket)
            return
        except ClientError:
            pass
        try:
            self._client.create_bucket(Bucket=self._bucket)
        except ClientError as exc:
            code = exc.response.get("Error", {}).get("Code", "")
            if code not in ("BucketAlreadyOwnedByYou", "BucketAlreadyExists"):
                raise

    def presigned_upload_url(self, key: str, content_type: str, max_size_bytes: int) -> str:
        # max_size_bytes is validated by the application layer before this is called
        # (FR-003) — it is accepted here for interface symmetry/future enforcement via
        # presigned POST policy conditions, not re-validated by this adapter.
        return self._client.generate_presigned_url(
            "put_object",
            Params={"Bucket": self._bucket, "Key": key, "ContentType": content_type},
            ExpiresIn=self._ttl_seconds,
        )

    def presigned_download_url(self, key: str) -> str:
        return self._client.generate_presigned_url(
            "get_object",
            Params={"Bucket": self._bucket, "Key": key},
            ExpiresIn=self._ttl_seconds,
        )

    def delete(self, key: str) -> None:
        self._client.delete_object(Bucket=self._bucket, Key=key)
