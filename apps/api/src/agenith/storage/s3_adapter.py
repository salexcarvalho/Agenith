import boto3
from botocore.exceptions import BotoCoreError, ClientError

from agenith.config import Settings


class S3StorageAdapter:
    def __init__(self, settings: Settings) -> None:
        self._bucket = settings.RUSTFS_BUCKET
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
