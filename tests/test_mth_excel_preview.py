"""Probes for independent-writer XLSX (OPC) previews in the document pane."""

from __future__ import annotations

import base64
import io
import zipfile

import pytest
from nicegui import ui

from nicegui_ai.mth import MthInspectorDrawer
from nicegui_ai.mth.excel_preview import parse_xlsx, unsupported_notice

NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
RNS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"


def _xlsx(parts: dict[str, str]) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name, content in parts.items():
            archive.writestr(name, content)
    return buffer.getvalue()


def _workbook_xml(sheets: str) -> str:
    return (
        f'<workbook xmlns="{NS}" xmlns:r="{RNS}"><sheets>{sheets}</sheets></workbook>'
    )


def _rels_xml(rels: str) -> str:
    return (
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        + rels
        + "</Relationships>"
    )


def _basic_parts() -> dict[str, str]:
    return {
        "xl/workbook.xml": _workbook_xml(
            '<sheet name="数据" sheetId="1" r:id="rId1"/>'
            '<sheet name="隐藏页" sheetId="2" state="hidden" r:id="rId2"/>'
        ),
        "xl/_rels/workbook.xml.rels": _rels_xml(
            '<Relationship Id="rId1" Type="worksheet" Target="worksheets/sheet1.xml"/>'
            '<Relationship Id="rId2" Type="worksheet" Target="worksheets/sheet2.xml"/>'
        ),
        "xl/sharedStrings.xml": (
            f'<sst xmlns="{NS}"><si><t>It</t><t>em</t></si><si><t>shared</t></si></sst>'
        ),
        "xl/worksheets/sheet1.xml": (
            f'<worksheet xmlns="{NS}"><sheetData>'
            '<row r="1"><c r="A1" t="s"><v>0</v></c>'
            '<c r="B1"><v>42</v></c>'
            '<c r="C1" t="inlineStr"><is><t>inline</t></is></c></row>'
            '<row r="2"><c r="B2" t="s"><v>1</v></c>'
            '<c r="C2" t="str"><f>TEXT(A1,"0")</f><v>cached</v></c>'
            '<c r="D2" t="b"><v>1</v></c></row>'
            "</sheetData></worksheet>"
        ),
        "xl/worksheets/sheet2.xml": (
            f'<worksheet xmlns="{NS}"><sheetData><row r="1">'
            '<c r="A1" t="inlineStr"><is><t>secret</t></is></c>'
            "</row></sheetData></worksheet>"
        ),
    }


def test_parse_xlsx_reads_cells_and_omits_hidden_sheet() -> None:
    workbook = parse_xlsx(_xlsx(_basic_parts()))
    assert [sheet.name for sheet in workbook.sheets] == ["数据"]
    assert workbook.sheets[0].rows == [
        ["Item", "42", "inline", ""],
        ["", "shared", "cached", "TRUE"],
    ]
    assert workbook.unsupported == []
    assert unsupported_notice(workbook) is None


def test_parse_xlsx_relocated_absolute_target() -> None:
    parts = _basic_parts()
    parts["xl/_rels/workbook.xml.rels"] = _rels_xml(
        '<Relationship Id="rId1" Type="worksheet" Target="/xl/worksheets/sheet1.xml"/>'
        '<Relationship Id="rId2" Type="worksheet" Target="/xl/worksheets/sheet2.xml"/>'
    )
    workbook = parse_xlsx(_xlsx(parts))
    assert workbook.sheets[0].rows[0][0] == "Item"


def test_parse_xlsx_reports_unsupported_features_in_dsh_order() -> None:
    parts = _basic_parts()
    parts["xl/workbook.xml"] = _workbook_xml(
        '<sheet name="数据" sheetId="1" r:id="rId1"/>'
    )
    parts["xl/_rels/workbook.xml.rels"] = _rels_xml(
        '<Relationship Id="rId1" Type="worksheet" Target="worksheets/sheet1.xml"/>'
    )
    parts["xl/worksheets/sheet1.xml"] = parts["xl/worksheets/sheet1.xml"].replace(
        "</worksheet>",
        "<conditionalFormatting/></worksheet>",
    )
    parts["xl/charts/chart1.xml"] = "<chart/>"
    parts["xl/media/image1.png"] = "png"
    parts["xl/drawings/drawing1.xml"] = "<drawing/>"
    workbook = parse_xlsx(_xlsx(parts))
    assert workbook.unsupported == [
        "charts",
        "images",
        "shapes",
        "conditional formatting",
    ]
    assert unsupported_notice(workbook) == (
        "This preview does not support charts, images, shapes, "
        "conditional formatting in this workbook. Open it in a system "
        "application for the full experience."
    )
    # Unsupported features never hide cell data (DSH excel-opc contract).
    assert workbook.sheets[0].rows[0] == ["Item", "42", "inline", ""]


def test_parse_xlsx_rejects_non_workbooks() -> None:
    with pytest.raises(ValueError, match="not an XLSX"):
        parse_xlsx(b"not a zip")
    with pytest.raises(ValueError, match="not an XLSX"):
        parse_xlsx(_xlsx({"docProps/core.xml": "<core/>"}))


def test_inspector_renders_excel_preview_and_notice() -> None:
    parts = _basic_parts()
    parts["xl/charts/chart1.xml"] = "<chart/>"
    data_url = (
        "data:application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        ";base64," + base64.b64encode(_xlsx(parts)).decode()
    )
    with ui.column():
        drawer = MthInspectorDrawer()
        view = drawer.diff_view
        view.set_binary_preview(
            "book.xlsx",
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            data_url,
        )
    assert view.excel_workbook is not None
    assert [sheet.name for sheet in view.excel_workbook.sheets] == ["数据"]
    assert view.excel_notice == (
        "This preview does not support charts in this workbook. "
        "Open it in a system application for the full experience."
    )
    labels = _label_texts(view)
    assert "Item" in labels
    assert "inline" in labels
    assert "42" in labels


def test_inspector_excel_fallback_for_invalid_bytes() -> None:
    with ui.column():
        drawer = MthInspectorDrawer()
        view = drawer.diff_view
        view.set_binary_preview(
            "broken.xlsx",
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            "data:application/vnd.openxmlformats-officedocument.spreadsheetml.sheet;base64,bm90LXppcA==",
        )
    assert view.excel_workbook is None
    assert "Preview not available for this format" in _label_texts(view)


def _label_texts(root: object) -> list[str]:
    texts: list[str] = []
    elements = [root, *list(root.descendants())]  # type: ignore[attr-defined]
    for element in elements:
        text = getattr(element, "text", None)
        if isinstance(text, str) and text:
            texts.append(text)
    return texts
