"""Probes for bare-URL autolinking, including CJK punctuation termination."""

from __future__ import annotations

import markdown2

from nicegui_ai.markdown import autolink_bare_urls


def _render(text: str) -> str:
    return markdown2.markdown(autolink_bare_urls(text), extras=["tables"])


def test_autolink_stops_before_cjk_sentence_punctuation() -> None:
    # The pinned DSH autolink-cjk-punctuation case: the URL is a link, the
    # following full-width full stop and sentence stay plain text.
    text = "工作台还在 http://127.0.0.1:8790/。建议先按时间轴彩排一遍"
    html = _render(text)
    assert 'href="http://127.0.0.1:8790/"' in html
    assert "http://127.0.0.1:8790/。" not in html
    assert "。建议先按时间轴彩排一遍" in html


def test_autolink_stops_at_fullwidth_punctuation_set() -> None:
    for punct in "，。；：！？、・「」":
        html = _render(f"link http://x.test/a{punct}tail")
        assert 'href="http://x.test/a"' in html, punct
        assert f"http://x.test/a{punct}" not in html, punct


def test_autolink_trims_trailing_ascii_punctuation() -> None:
    assert autolink_bare_urls("see http://x.test/a.") == "see <http://x.test/a>."
    assert autolink_bare_urls("see http://x.test/a, then") == (
        "see <http://x.test/a>, then"
    )
    assert autolink_bare_urls("(see http://x.test/a(b))") == (
        "(see <http://x.test/a(b)>)"
    )
    assert autolink_bare_urls("wow http://x.test/a!") == "wow <http://x.test/a>!"


def test_autolink_www_links_over_http() -> None:
    html = _render("visit www.example.com/path。next")
    assert 'href="http://www.example.com/path"' in html
    assert "www.example.com/path。" not in html


def test_autolink_leaves_protected_spans_untouched() -> None:
    cases = [
        "already [label](http://x.test/a) linked",
        "angle <http://x.test/a> here",
        "code `http://x.test/a` here",
        "```\nhttp://x.test/a\n```",
        'html <a href="http://x.test/a">label</a> here',
        "![alt](http://x.test/a.png) image",
    ]
    for text in cases:
        assert autolink_bare_urls(text) == text, text


def test_autolink_mixed_prose() -> None:
    text = "Go to https://example.com/docs?q=1&r=2#frag now, or mail none@example.com."
    html = _render(text)
    assert 'href="https://example.com/docs?q=1&r=2#frag"' in html
    assert autolink_bare_urls("no links here 。") == "no links here 。"
