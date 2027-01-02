from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from pathlib import Path

log = logging.getLogger(__name__)


class UploadBackend(ABC):
    live: bool = False

    @abstractmethod
    def upload_session(self, session_id: str, files: dict[str, Path]) -> bool:
        ...

    @abstractmethod
    def test_connection(self) -> bool:
        ...

    @abstractmethod
    def retry_pending(self) -> int:
        ...

    def pending(self) -> int:
        """Files that still have to be sent."""
        return 0


def create_upload(cfg: dict, dev: bool = False) -> UploadBackend:
    upload_cfg = cfg.get("upload", {})
    share_url = (upload_cfg.get("share_url") or "").strip()
    from photobooth.backends.mock_upload import MockUpload

    if not upload_cfg.get("enabled", True) or not share_url or dev:
        return MockUpload()
    from photobooth.backends.nextcloud_upload import NextcloudUpload

    try:
        return NextcloudUpload(cfg)
    except ValueError as exc:
        log.error("Upload disabled, check upload.share_url: %s", exc)
        return MockUpload()
