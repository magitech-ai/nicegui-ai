"""Canonical Magitech (01 · Spark) SVG marks, wordmark, and favicon helpers."""

from __future__ import annotations

from html import escape
from importlib.metadata import PackageNotFoundError, version
from urllib.parse import quote

# Product name is independent of the parent brand: the Spark mark and the
# MAGITECH wordmark stay parent-brand assets, while user-facing product copy
# uses the product name. Repo, package and wire ids are deliberately unchanged.
PRODUCT_NAME = "Magimoire"

SPARK_EMBER_PATH = (
    "M64,8h8v8h-8zM32,16h8v8h-8zM56,16h16v8h-16zM48,24h32v8h-32z"
    "M32,32h8v8h-8zM48,32h40v8h-40zM96,32h8v8h-8zM24,40h32v8h-32z"
    "M72,40h32v8h-32zM24,48h24v8h-24zM80,48h24v8h-24zM16,56h24v16h-24z"
    "M88,56h24v16h-24zM24,72h16v16h-16zM88,72h16v16h-16zM32,88h16v8h-16z"
    "M80,88h16v8h-16zM32,96h64v8h-64zM40,104h16v8h-16zM72,104h16v8h-16z"
)

SPARK_SOLAR_PATH = (
    "M56,40h16v8h-16zM48,48h32v8h-32zM40,56h48v8h-48zM40,64h8v16h-8z"
    "M56,64h16v16h-16zM80,64h8v16h-8zM40,80h48v8h-48zM48,88h32v8h-32z"
)

SPARK_EYE_PATH = "M48,64h8v16h-8zM72,64h8v16h-8z"

MAGITECH_WORDMARK_PATH = (
    "M45.5,23.75h7.5v7.5h-7.5zM75.5,23.75h7.5v7.5h-7.5zM102.5,23.75h22.5v7.5h-22.5z"
    "M152,23.75h30v7.5h-30zM194,23.75h22.5v7.5h-22.5zM228.5,23.75h37.5v7.5h-37.5z"
    "M278,23.75h37.5v7.5h-37.5zM335,23.75h30v7.5h-30zM377,23.75h7.5v7.5h-7.5z"
    "M407,23.75h7.5v7.5h-7.5zM45.5,31.25h15v7.5h-15zM68,31.25h15v7.5h-15z"
    "M95,31.25h7.5v7.5h-7.5zM125,31.25h7.5v7.5h-7.5zM144.5,31.25h7.5v7.5h-7.5z"
    "M201.5,31.25h7.5v7.5h-7.5zM243.5,31.25h7.5v7.5h-7.5zM278,31.25h7.5v7.5h-7.5z"
    "M327.5,31.25h7.5v7.5h-7.5zM377,31.25h7.5v7.5h-7.5zM407,31.25h7.5v7.5h-7.5z"
    "M45.5,38.75h7.5v7.5h-7.5zM60.5,38.75h7.5v7.5h-7.5zM75.5,38.75h7.5v7.5h-7.5z"
    "M95,38.75h7.5v7.5h-7.5zM125,38.75h7.5v7.5h-7.5zM144.5,38.75h7.5v7.5h-7.5z"
    "M201.5,38.75h7.5v7.5h-7.5zM243.5,38.75h7.5v7.5h-7.5zM278,38.75h7.5v7.5h-7.5z"
    "M327.5,38.75h7.5v7.5h-7.5zM377,38.75h7.5v7.5h-7.5zM407,38.75h7.5v7.5h-7.5z"
    "M45.5,46.25h7.5v7.5h-7.5zM60.5,46.25h7.5v7.5h-7.5zM75.5,46.25h7.5v7.5h-7.5z"
    "M95,46.25h37.5v7.5h-37.5zM144.5,46.25h7.5v7.5h-7.5zM159.5,46.25h22.5v7.5h-22.5z"
    "M201.5,46.25h7.5v7.5h-7.5zM243.5,46.25h7.5v7.5h-7.5zM278,46.25h30v7.5h-30z"
    "M327.5,46.25h7.5v7.5h-7.5zM377,46.25h37.5v7.5h-37.5zM45.5,53.75h7.5v7.5h-7.5z"
    "M75.5,53.75h7.5v7.5h-7.5zM95,53.75h7.5v7.5h-7.5zM125,53.75h7.5v7.5h-7.5z"
    "M144.5,53.75h7.5v7.5h-7.5zM174.5,53.75h7.5v7.5h-7.5zM201.5,53.75h7.5v7.5h-7.5z"
    "M243.5,53.75h7.5v7.5h-7.5zM278,53.75h7.5v7.5h-7.5zM327.5,53.75h7.5v7.5h-7.5z"
    "M377,53.75h7.5v7.5h-7.5zM407,53.75h7.5v7.5h-7.5zM45.5,61.25h7.5v7.5h-7.5z"
    "M75.5,61.25h7.5v7.5h-7.5zM95,61.25h7.5v7.5h-7.5zM125,61.25h7.5v7.5h-7.5z"
    "M144.5,61.25h7.5v7.5h-7.5zM174.5,61.25h7.5v7.5h-7.5zM201.5,61.25h7.5v7.5h-7.5z"
    "M243.5,61.25h7.5v7.5h-7.5zM278,61.25h7.5v7.5h-7.5zM327.5,61.25h7.5v7.5h-7.5z"
    "M377,61.25h7.5v7.5h-7.5zM407,61.25h7.5v7.5h-7.5zM45.5,68.75h7.5v7.5h-7.5z"
    "M75.5,68.75h7.5v7.5h-7.5zM95,68.75h7.5v7.5h-7.5zM125,68.75h7.5v7.5h-7.5z"
    "M152,68.75h30v7.5h-30zM194,68.75h22.5v7.5h-22.5zM243.5,68.75h7.5v7.5h-7.5z"
    "M278,68.75h37.5v7.5h-37.5zM335,68.75h30v7.5h-30zM377,68.75h7.5v7.5h-7.5z"
    "M407,68.75h7.5v7.5h-7.5z"
)

SPARK_MARK_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128" width="24" height="24"'
    ' aria-hidden="true" style="display:block;flex-shrink:0;">'
    f'<path fill="var(--mg-spark-ember, #E85D35)" d="{SPARK_EMBER_PATH}"/>'
    f'<path fill="var(--mg-spark-solar, #F7C844)" d="{SPARK_SOLAR_PATH}"/>'
    f'<path fill="var(--mg-spark-eye, #0D0C0F)" d="{SPARK_EYE_PATH}"/>'
    "</svg>"
)

MAGITECH_WORDMARK_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 460 100" height="18"'
    ' aria-label="MAGITECH" style="display:block;flex-shrink:0;">'
    f'<path fill="currentColor" d="{MAGITECH_WORDMARK_PATH}"/>'
    "</svg>"
)

FAVICON_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128" width="128" height="128">'
    '<rect width="128" height="128" fill="#0D0C0F"/>'
    f'<path fill="#E85D35" d="{SPARK_EMBER_PATH}"/>'
    f'<path fill="#F7C844" d="{SPARK_SOLAR_PATH}"/>'
    f'<path fill="#0D0C0F" d="{SPARK_EYE_PATH}"/>'
    "</svg>"
)


def favicon_data_url() -> str:
    """Return an encoded SVG data URI for `<link rel="icon">`."""
    return "data:image/svg+xml," + quote(FAVICON_SVG)


def spark_mark_html(size: int = 24, *, css_class: str = "") -> str:
    """Render a bare Magitech Spark mark at *size* px without any framing container."""
    cls = f' class="{css_class}"' if css_class else ""
    return (
        f'<svg{cls} xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128"'
        f' width="{size}" height="{size}" aria-hidden="true" style="display:block;flex-shrink:0;">'
        f'<path fill="var(--mg-spark-ember, #E85D35)" d="{SPARK_EMBER_PATH}"/>'
        f'<path fill="var(--mg-spark-solar, #F7C844)" d="{SPARK_SOLAR_PATH}"/>'
        f'<path fill="var(--mg-spark-eye, #0D0C0F)" d="{SPARK_EYE_PATH}"/>'
        "</svg>"
    )


def installed_build_version() -> str:
    """Installed nicegui-ai build version for the header chip; '' when unknown."""
    try:
        return version("nicegui-ai")
    except PackageNotFoundError:
        return ""


def build_chip_html(build_version: str) -> str:
    """Render the mono build-version chip seated under the wordmark (DSH parity)."""
    if not build_version:
        return ""
    return (
        '<span style="display:inline-block;margin-top:3px;margin-left:28px;'
        "padding:1px 6px;border-radius:4px;"
        "border:1px solid var(--mg-surface-seam);"
        "background:var(--mg-surface-recessed);"
        "color:var(--mg-ink-muted);font-family:var(--mg-font-mono);"
        f'font-size:9px;line-height:1.4;white-space:nowrap;">{escape(build_version)}</span>'
    )


def spark_lockup_html(
    mark_size: int = 22, wordmark_height: int = 20, *, version: str = ""
) -> str:
    """Render the Magitech Spark mark alongside the pure-path MAGITECH wordmark.

    A non-empty *version* seats the analogous DSH build chip under the
    wordmark; the default renders the bare lockup.
    """
    lockup = (
        '<span style="display:inline-flex;align-items:center;gap:8px;color:var(--mg-ink-primary);">'
        f"{spark_mark_html(size=mark_size)}"
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 460 100" height="{wordmark_height}"'
        ' aria-label="MAGITECH" style="display:block;flex-shrink:0;">'
        f'<path fill="currentColor" d="{MAGITECH_WORDMARK_PATH}"/>'
        "</svg>"
        "</span>"
    )
    chip = build_chip_html(version)
    if not chip:
        return lockup
    return (
        '<span style="display:inline-flex;flex-direction:column;">'
        f"{lockup}{chip}</span>"
    )


__all__ = [
    "FAVICON_SVG",
    "PRODUCT_NAME",
    "build_chip_html",
    "installed_build_version",
    "MAGITECH_WORDMARK_PATH",
    "MAGITECH_WORDMARK_SVG",
    "SPARK_EMBER_PATH",
    "SPARK_EYE_PATH",
    "SPARK_MARK_SVG",
    "SPARK_SOLAR_PATH",
    "favicon_data_url",
    "spark_lockup_html",
    "spark_mark_html",
]
