"""Plain-text boundary between the host and the composer's Lexical document."""

from typing import Any, Literal

from nicegui.elements.mixins.disableable_element import DisableableElement
from nicegui.elements.mixins.value_element import ValueElement

type CompletionKind = Literal["command", "skill", "file", "session", "drill"]


class DraftEditor(
    ValueElement[str],
    DisableableElement,
    component="draft_editor.js",
    esm={"nicegui-ai-lexical": "lexical"},
    default_classes="mth-draft-editor",
):
    """Lexical owns selection and undo. Only host writes replace the document."""

    LOOPBACK = False

    def __init__(self, placeholder: str) -> None:
        self.caret: int | None = None
        self.after_chip = False
        super().__init__(value="")
        self.props["placeholder"] = placeholder
        self.props["aria-label"] = "Message"

    @property
    def prefix(self) -> str:
        return str(self.value)[: self.caret]

    def _start_revision(self) -> None:
        self.caret = None
        self.after_chip = False
        self.props["completion"] = None
        self.props["revision"] = self.props.get("revision", 0) + 1

    def _handle_value_change(self, value: Any) -> None:
        if self._send_update_on_value_change:
            self._start_revision()
        super()._handle_value_change(value)

    def restore(self, text: str) -> None:
        # Two sessions can have identical drafts but must never share undo.
        if self.value == text:
            self._start_revision()
        else:
            self.set_value(text)

    def complete(self, start: int, token: str, kind: CompletionKind) -> None:
        """Replace only the trigger at the caret and keep the rest of the draft."""
        prefix = self.prefix
        suffix = self.value[len(prefix) :]
        before = prefix[:start]
        if before and not before[-1].isspace():
            before += " "
        # Tab on a directory keeps the path open for the next query.
        space = " " if kind != "drill" and not suffix[:1].isspace() else ""
        self.restore(before + token + space + suffix)
        # Step past one separator whether we inserted it or reused the
        # existing whitespace. Drilling leaves the caret inside the path.
        self.caret = len(before) + len(token) + int(kind != "drill")
        self.props["completion"] = {
            "kind": kind,
            "start": len(before),
            "token": token,
            "caret": self.caret,
        }
