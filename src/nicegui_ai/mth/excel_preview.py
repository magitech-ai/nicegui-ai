"""Read-only XLSX (OPC) previews for independent-writer workbooks.

Parses the Office Open XML package with the standard library only: visible
sheets and their cell values, with hidden sheets omitted and unsupported
features (charts, images, shapes, conditional formatting) reported instead of
hiding cell data. Independent writers encode the same parts differently
(shared vs inline strings, relative vs absolute OPC targets), so lookups are
namespace-agnostic and target-normalizing.
"""

from __future__ import annotations

import io
import re
import zipfile
from dataclasses import dataclass, field
from xml.etree import ElementTree

MAX_ROWS = 200
MAX_COLS = 64
_CELL_REF = re.compile(r"^([A-Z]+)(\d+)$")


@dataclass
class ExcelSheet:
    """One visible worksheet rendered as display strings."""

    name: str
    rows: list[list[str]] = field(default_factory=list)


@dataclass
class ExcelWorkbook:
    """Parsed workbook: visible sheets plus unsupported feature labels."""

    sheets: list[ExcelSheet] = field(default_factory=list)
    unsupported: list[str] = field(default_factory=list)


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _children(element: ElementTree.Element, name: str) -> list[ElementTree.Element]:
    return [child for child in element.iter() if _local(child.tag) == name]


def _text_of(element: ElementTree.Element, name: str) -> str:
    return "".join(node.text or "" for node in _children(element, name))


def _column_index(letters: str) -> int:
    index = 0
    for letter in letters:
        index = index * 26 + (ord(letter) - ord("A") + 1)
    return index - 1


def _normalize_target(target: str) -> str:
    normalized = target.lstrip("/")
    if normalized.startswith("xl/"):
        return normalized
    return "xl/" + normalized


def _shared_strings(archive: zipfile.ZipFile) -> list[str]:
    try:
        raw = archive.read("xl/sharedStrings.xml")
    except KeyError:
        return []
    root = ElementTree.fromstring(raw)
    return [_text_of(item, "t") for item in root if _local(item.tag) == "si"]


def _cell_value(cell: ElementTree.Element, shared: list[str]) -> str:
    kind = cell.get("t")
    if kind == "inlineStr":
        return "".join(_text_of(node, "t") for node in _children(cell, "is"))
    value = ""
    for child in cell:
        if _local(child.tag) == "v":
            value = child.text or ""
            break
    if kind == "s":
        try:
            return shared[int(value)]
        except (ValueError, IndexError):
            return ""
    if kind == "b":
        return "TRUE" if value == "1" else "FALSE"
    return value


def _parse_sheet(raw: bytes, shared: list[str]) -> tuple[list[list[str]], bool]:
    root = ElementTree.fromstring(raw)
    has_conditional = any(
        _local(element.tag) == "conditionalFormatting" for element in root.iter()
    )
    cells: dict[tuple[int, int], str] = {}
    sequential_row = 0
    for row_element in _children(root, "row"):
        row_ref = row_element.get("r")
        row_index = (
            int(row_ref) - 1 if row_ref and row_ref.isdigit() else sequential_row
        )
        sequential_row = row_index + 1
        if row_index >= MAX_ROWS:
            continue
        sequential_col = 0
        for cell in row_element:
            if _local(cell.tag) != "c":
                continue
            ref_match = _CELL_REF.match(cell.get("r", ""))
            if ref_match:
                col_index = _column_index(ref_match.group(1))
            else:
                col_index = sequential_col
            sequential_col = col_index + 1
            if col_index < MAX_COLS:
                cells[(row_index, col_index)] = _cell_value(cell, shared)
    if not cells:
        return [], has_conditional
    max_row = max(row for row, _col in cells)
    max_col = max(col for _row, col in cells)
    rows = [
        [cells.get((row, col), "") for col in range(max_col + 1)]
        for row in range(max_row + 1)
    ]
    return rows, has_conditional


def parse_xlsx(data: bytes) -> ExcelWorkbook:
    """Parse XLSX bytes into visible sheets and unsupported feature labels."""
    try:
        archive = zipfile.ZipFile(io.BytesIO(data))
        names = archive.namelist()
        workbook_raw = archive.read("xl/workbook.xml")
        rels_raw = archive.read("xl/_rels/workbook.xml.rels")
    except (zipfile.BadZipFile, KeyError, OSError) as exc:
        raise ValueError("not an XLSX workbook") from exc

    try:
        rels_root = ElementTree.fromstring(rels_raw)
        workbook_root = ElementTree.fromstring(workbook_raw)
    except ElementTree.ParseError as exc:
        raise ValueError("not an XLSX workbook") from exc
    targets: dict[str, str] = {}
    for rel in rels_root:
        rel_id = rel.get("Id")
        target = rel.get("Target")
        if rel_id and target and rel.get("Type", "").endswith("worksheet"):
            targets[rel_id] = _normalize_target(target)

    shared = _shared_strings(archive)
    workbook = ExcelWorkbook()
    has_conditional = False
    for sheet_element in _children(workbook_root, "sheet"):
        if sheet_element.get("state") in ("hidden", "veryHidden"):
            continue
        rel_id = next(
            (
                value
                for key, value in sheet_element.attrib.items()
                if _local(key) == "id"
            ),
            None,
        )
        target = targets.get(rel_id or "")
        if target is None or target not in names:
            continue
        rows, sheet_conditional = _parse_sheet(archive.read(target), shared)
        has_conditional = has_conditional or sheet_conditional
        workbook.sheets.append(
            ExcelSheet(name=sheet_element.get("name", ""), rows=rows)
        )

    unsupported: list[str] = []
    if any(name.startswith("xl/charts/") for name in names):
        unsupported.append("charts")
    if any(name.startswith("xl/media/") for name in names):
        unsupported.append("images")
    if any(name.startswith("xl/drawings/") for name in names):
        unsupported.append("shapes")
    if has_conditional:
        unsupported.append("conditional formatting")
    workbook.unsupported = unsupported
    return workbook


def unsupported_notice(workbook: ExcelWorkbook) -> str | None:
    """The DSH unsupported-features notice, or None when fully supported."""
    if not workbook.unsupported:
        return None
    features = ", ".join(workbook.unsupported)
    return (
        f"This preview does not support {features} in this workbook. "
        "Open it in a system application for the full experience."
    )
