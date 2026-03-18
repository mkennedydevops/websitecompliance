#uploads local output files to azure blob storage.
#container: compliance-outputs/{evidence,reports}/
#reads AZURE_STORAGE_CONNECTION_STRING from environment.
#silently skips upload if the env var is not set (so local runs still work).

import logging
import os
from pathlib import Path

logger = logging.getLogger(__name__)

CONTAINER_NAME = os.getenv("AZURE_BLOB_CONTAINER", "websitecompliancedata")


def _get_blob_service_client():
    conn_str = os.getenv("AZURE_STORAGE_CONNECTION_STRING", "")
    if not conn_str:
        return None
    from azure.storage.blob import BlobServiceClient
    return BlobServiceClient.from_connection_string(conn_str)


def upload_file(local_path: str, blob_folder: str) -> str | None:
    """upload a local file to azure blob storage.

    args:
        local_path: path to the file on disk (csv or pdf).
        blob_folder: subfolder inside the container (e.g. "evidence" or "reports").

    returns:
        the blob url if uploaded, or None if skipped.
    """
    client = _get_blob_service_client()
    if client is None:
        logger.info("AZURE_STORAGE_CONNECTION_STRING not set — skipping blob upload.")
        return None

    p = Path(local_path)
    if not p.is_file():
        logger.warning("file not found, skipping upload: %s", local_path)
        return None

    blob_name = f"{blob_folder}/{p.name}"
    container_client = client.get_container_client(CONTAINER_NAME)

    try:
        container_client.get_container_properties()
    except Exception:
        container_client.create_container()

    blob_client = container_client.get_blob_client(blob_name)
    with open(p, "rb") as f:
        blob_client.upload_blob(f, overwrite=True)

    logger.info("uploaded %s -> %s/%s", p.name, CONTAINER_NAME, blob_name)
    return blob_client.url
