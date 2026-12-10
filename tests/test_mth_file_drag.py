"""Probes for composer file intake: dropped/uploaded files become attachments.

The attach dialog's QUploader accepts browser file drops (and picks); each
upload must land as a composer attachment carrying its real name, media type,
and bytes decoded as base64 for the host.
"""

from __future__ import annotations

import base64
from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any

from nicegui import Client, ui
from nicegui.elements.upload import Upload

from nicegui_ai.mth.composer import MthComposer


class _FakeUpload(Upload.FileUpload):
    def __init__(self, name: str, content_type: str, data: bytes) -> None:
        super().__init__(name=name, content_type=content_type)
        self._data = data

    @property
    def size(self) -> int:
        return len(self._data)

    async def read(self) -> bytes:
        return self._data

    async def text(self, encoding: str = "utf-8") -> str:
        return self._data.decode(encoding)

    async def iterate(self, *, chunk_size: int = 1024 * 1024) -> AsyncIterator[bytes]:
        yield self._data

    async def save(self, path: str | Path) -> None:
        Path(path).write_bytes(self._data)


def _event(uploaded: Any) -> Any:
    from nicegui.events import UploadEventArguments

    return UploadEventArguments(sender=None, client=None, file=uploaded)


def _find_upload(composer: MthComposer) -> Any:
    uploads = [
        element
        for element in composer.client.elements.values()
        if isinstance(element, Upload)
    ]
    assert len(uploads) == 1
    return uploads[0]


async def test_upload_lands_as_attachment_with_name_bytes_and_media_type() -> None:
    added: list[Any] = []
    client = Client(ui.page("/test_file_drag"))
    with client:
        composer = MthComposer(on_attachment_add=added.append)
        composer._handle_attach_click()
    upload = _find_upload(composer)
    # handle_uploads schedules onto NiceGUI background tasks, which need a
    # running app; invoke the handler registered on the real element instead.
    handler = upload._upload_handlers[0]
    png_bytes = b"\x89PNG\r\n\x1a\n"
    with client:
        await handler(_event(_FakeUpload("dropped.png", "image/png", png_bytes)))
    assert len(composer.attachments) == 1
    attachment = composer.attachments[0]
    assert attachment.name == "dropped.png"
    assert attachment.media_type == "image/png"
    assert attachment.is_image is True
    assert attachment.data_b64 == base64.b64encode(png_bytes).decode()
    assert added == [attachment]

    with client:
        await handler(_event(_FakeUpload("notes.txt", "text/plain", b"hello")))
    assert composer.attachments[-1].name == "notes.txt"
    assert composer.attachments[-1].is_image is False
    assert composer.attachments[-1].data_b64 == base64.b64encode(b"hello").decode()
