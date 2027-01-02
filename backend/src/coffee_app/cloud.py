"""AWS とのやり取り。秘密の値を読み、薦めた記録を S3 に置く。"""

import json
from uuid import uuid4

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError

QUICK = Config(connect_timeout=2, read_timeout=3, retries={"total_max_attempts": 2})


class S3Shelf:
    """1件を1つのファイルにする。同時に書いても、ほかの記録を消さない。"""

    def __init__(self, bucket: str, client=None):
        self._bucket = bucket
        self._client = client or boto3.client("s3", config=QUICK)

    def put(self, entry: dict) -> None:
        name = f"records/{entry['at'].replace(':', '')}-{uuid4().hex}.json"
        body = json.dumps(entry, ensure_ascii=False) + "\n"
        try:
            self._client.put_object(Bucket=self._bucket, Key=name, Body=body.encode())
        except (BotoCoreError, ClientError) as error:
            raise OSError("S3 に書けません") from error


def read_secrets(path: str, client=None) -> dict[str, str]:
    """path の下のパラメータを、path を除いた名前で返す。"""
    pages = (client or boto3.client("ssm")).get_paginator("get_parameters_by_path")
    return {
        parameter["Name"].removeprefix(f"{path}/"): parameter["Value"]
        for page in pages.paginate(Path=path, Recursive=True, WithDecryption=True)
        for parameter in page["Parameters"]
    }
