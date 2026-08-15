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
