import json
import os
import sys
from unittest.mock import MagicMock, patch

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

os.environ.setdefault("TABLE_NAME", "file-pipeline-metadata")
os.environ.setdefault("AWS_DEFAULT_REGION", "eu-west-1")

_client_patch = patch("boto3.client")
_resource_patch = patch("boto3.resource")
_mock_client = _client_patch.start()
_mock_resource = _resource_patch.start()
_mock_s3 = MagicMock()
_mock_table = MagicMock()
_mock_client.return_value = _mock_s3
_mock_resource.return_value.Table.return_value = _mock_table

import handler

_client_patch.stop()
_resource_patch.stop()


@pytest.fixture(autouse=True)
def reset_mocks():
    _mock_s3.reset_mock()
    _mock_table.reset_mock()
    handler.s3 = _mock_s3
    handler.table = _mock_table
    yield


def _s3_event(key="photo.jpg", bucket="my-bucket"):
    return {"Records": [{"s3": {"bucket": {"name": bucket}, "object": {"key": key}}}]}


class TestHumanSize:
    def test_bytes(self):
        assert handler._human_size(512) == "512.0 B"

    def test_kilobytes(self):
        assert handler._human_size(2048) == "2.0 KB"

    def test_megabytes(self):
        assert handler._human_size(5 * 1024 * 1024) == "5.0 MB"


class TestClassify:
    def test_image(self):
        assert handler._classify("vacation.PNG") == "image"

    def test_document(self):
        assert handler._classify("report.pdf") == "document"

    def test_other(self):
        assert handler._classify("archive.zip") == "other"


class TestProcessRecord:
    def test_extracts_metadata(self):
        _mock_s3.head_object.return_value = {"ContentLength": 1024, "ContentType": "image/jpeg"}
        record = _s3_event("photo.jpg")["Records"][0]
        meta = handler.process_record(record)
        assert meta["file_key"] == "photo.jpg"
        assert meta["bucket"] == "my-bucket"
        assert meta["category"] == "image"
        assert meta["size_bytes"] == 1024
        assert meta["content_type"] == "image/jpeg"

    def test_handles_url_encoded_key(self):
        _mock_s3.head_object.return_value = {"ContentLength": 10, "ContentType": "text/plain"}
        record = {"s3": {"bucket": {"name": "b"}, "object": {"key": "my+file.txt"}}}
        meta = handler.process_record(record)
        assert meta["file_key"] == "my file.txt"


class TestSaveMetadata:
    def test_writes_to_dynamodb(self):
        meta = {"file_key": "f.jpg", "bucket": "b", "category": "image"}
        handler.save_metadata(meta)
        _mock_table.put_item.assert_called_once_with(Item=meta)


class TestLambdaHandler:
    def test_processes_event(self):
        _mock_s3.head_object.return_value = {"ContentLength": 2048, "ContentType": "image/png"}
        resp = handler.lambda_handler(_s3_event("pic.png"), None)
        assert resp["statusCode"] == 200
        body = json.loads(resp["body"])
        assert body["processed_count"] == 1
        _mock_table.put_item.assert_called_once()

    def test_empty_event(self):
        resp = handler.lambda_handler({"Records": []}, None)
        body = json.loads(resp["body"])
        assert body["processed_count"] == 0
