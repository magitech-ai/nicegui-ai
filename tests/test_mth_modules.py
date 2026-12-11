"""Tests for mth composer, timeline, stats_pills, context_meter, command_picker modules."""

from nicegui_ai.mth.command_picker import DEFAULT_COMMANDS
from nicegui_ai.mth.composer import MthComposer
from nicegui_ai.mth.context_meter import MthContextMeter
from nicegui_ai.mth.state import MthSessionStats
from nicegui_ai.mth.stats_pills import MthStatsPills
from nicegui_ai.mth.timeline import MthTimeline


def test_mth_composer_init():
    composer = MthComposer()
    assert composer is not None


def test_mth_timeline_init():
    timeline = MthTimeline()
    assert timeline is not None


def test_mth_timeline_start_stop_running():
    timeline = MthTimeline()
    timeline.start_running_tail("Thinking...")
    timeline.stop_running_tail()


def test_mth_stats_pills_init():
    pills = MthStatsPills()
    assert pills is not None


def test_mth_context_meter_init():
    meter = MthContextMeter()
    assert meter is not None


def test_mth_command_catalog_init():
    assert {cmd.token for cmd in DEFAULT_COMMANDS} == {
        "/model",
        "/plan",
        "/goal",
        "/compact",
        "/permission",
        "/export",
        "/help",
    }


def test_mth_stats_pills_update_metrics_displays_live_telemetry():
    pills = MthStatsPills()

    metrics = MthSessionStats(
        turns=3,
        steps=7,
        llm_ms=1200.0,
        tool_ms=300.0,
        ttft_ms=450.0,
        ttft_steps=3,
        decode_ms=800.0,
        decode_tokens=400,
        uncached_input_tokens=200,
        cache_read_tokens=100,
        cache_write_tokens=0,
        output_tokens=400,
    )
    pills.update_metrics(metrics)

    # Activity pill: turns/steps + decoding speed from live metrics (400 tok / 0.8s = 500 tok/s)
    assert "Turn 3 · Step 7" in pills.activity_label.text
    assert "500.0 tok/s" in pills.activity_label.text

    # Usage pill: total tokens + cache-hit ratio from live metrics (300 billed input + 400 output)
    assert "700 tokens" in pills.usage_label.text
    assert "Cache 33.3%" in pills.usage_label.text

    # Pills are visible once telemetry exists
    assert "hidden" not in pills.classes
