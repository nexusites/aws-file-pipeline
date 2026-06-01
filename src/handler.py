import json
import os
import urllib.parse
from datetime import datetime, timezone

import boto3

s3 = boto3.client("s3")
dynamodb = boto3.resource("dynamodb")
table = dynamodb.Table(os.environ["TABLE_NAME"])

IMAGE_EXTENSIONS = (".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp")
DOCUMENT_EXTENSIONS = (".pdf", ".doc", ".docx", ".txt", ".csv", ".xlsx")


def _human_size(num_bytes):
    size = float(num_bytes)
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1024 or unit == "GB":
            return f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} GB"


def _classify(key):
    lower = key.lower()
    if lower.endswith(IMAGE_EXTENSIONS):
        return "image"
    if lower.endswith(DOCUMENT_EXTENSIONS):
        return "document"
    return "other"


def process_record(record):
    bucket = record["s3"]["bucket"]["name"]
    key = urllib.parse.unquote_plus(record["s3"]["object"]["key"])
    head = s3.head_object(Bucket=bucket, Key=key)
    size_bytes = head.get("ContentLength", 0)
    content_type = head.get("ContentType", "unknown")
    return {
        "file_key": key,
        "bucket": bucket,
        "category": _classify(key),
        "size_bytes": size_bytes,
        "size_human": _human_size(size_bytes),
        "content_type": content_type,
        "processed_at": datetime.now(timezone.utc).isoformat(),
    }


def save_metadata(metadata):
    table.put_item(Item=metadata)


def lambda_handler(event, _context):
    records = event.get("Records", [])
    processed = []
    for record in records:
        try:
            metadata = process_record(record)
            save_metadata(metadata)
            print(f"Processed: {json.dumps(metadata)}")
            processed.append(metadata)
        except Exception as exc:
            print(f"Error processing record: {exc}")
            raise
    return {
        "statusCode": 200,
        "body": json.dumps({"processed_count": len(processed), "files": processed}),
    }
