"""Unit tests for blob_storage.py."""

import os
from unittest.mock import MagicMock, patch

from blob_storage import _get_blob_service_client, upload_file


class TestGetBlobServiceClient:
    def test_returns_none_without_env(self):
        with patch.dict(os.environ, {}, clear=True):
            # Remove the env var if set
            os.environ.pop("AZURE_STORAGE_CONNECTION_STRING", None)
            assert _get_blob_service_client() is None

    @patch("blob_storage.os.getenv")
    def test_returns_none_for_empty_string(self, mock_getenv):
        mock_getenv.return_value = ""
        assert _get_blob_service_client() is None


class TestUploadFile:
    def test_skips_upload_without_connection_string(self, tmp_path):
        """When AZURE_STORAGE_CONNECTION_STRING is not set, returns None."""
        f = tmp_path / "test.csv"
        f.write_text("data")
        with patch("blob_storage._get_blob_service_client", return_value=None):
            result = upload_file(str(f), "evidence")
        assert result is None

    def test_skips_nonexistent_file(self):
        """When file doesn't exist, returns None."""
        mock_client = MagicMock()
        with patch("blob_storage._get_blob_service_client", return_value=mock_client):
            result = upload_file("/nonexistent/file.csv", "evidence")
        assert result is None

    def test_successful_upload(self, tmp_path):
        """Simulates a successful upload."""
        f = tmp_path / "report.csv"
        f.write_text("col1,col2\nval1,val2")

        mock_blob_client = MagicMock()
        mock_blob_client.url = "https://storage.blob.core.windows.net/container/evidence/report.csv"

        mock_container = MagicMock()
        mock_container.get_blob_client.return_value = mock_blob_client

        mock_client = MagicMock()
        mock_client.get_container_client.return_value = mock_container

        with patch("blob_storage._get_blob_service_client", return_value=mock_client):
            result = upload_file(str(f), "evidence")

        assert result == mock_blob_client.url
        mock_blob_client.upload_blob.assert_called_once()

    def test_creates_container_if_not_exists(self, tmp_path):
        """If container doesn't exist, creates it."""
        f = tmp_path / "data.csv"
        f.write_text("content")

        mock_blob_client = MagicMock()
        mock_blob_client.url = "https://example.com/blob"

        mock_container = MagicMock()
        mock_container.get_container_properties.side_effect = Exception("NotFound")
        mock_container.get_blob_client.return_value = mock_blob_client

        mock_client = MagicMock()
        mock_client.get_container_client.return_value = mock_container

        with patch("blob_storage._get_blob_service_client", return_value=mock_client):
            upload_file(str(f), "reports")

        mock_container.create_container.assert_called_once()

    def test_blob_name_format(self, tmp_path):
        """Blob name should be folder/filename."""
        f = tmp_path / "my_report.pdf"
        f.write_text("pdf content")

        mock_blob_client = MagicMock()
        mock_blob_client.url = "https://example.com/blob"

        mock_container = MagicMock()
        mock_container.get_blob_client.return_value = mock_blob_client

        mock_client = MagicMock()
        mock_client.get_container_client.return_value = mock_container

        with patch("blob_storage._get_blob_service_client", return_value=mock_client):
            upload_file(str(f), "reports")

        mock_container.get_blob_client.assert_called_with("reports/my_report.pdf")
