"""Tests for P1 UI primitives in nicegui_ai.mth (action cards, voice, stats, forge, inspector, timeline)."""

from __future__ import annotations

from types import SimpleNamespace

from nicegui import ui

from nicegui_ai.mth import (
    MthActionCard,
    MthApp,
    MthAppState,
    MthComposer,
    MthForgePanel,
    MthInspectorDrawer,
    MthRuntimeInspectorPanel,
    MthSession,
    MthStatsView,
    MthTimeline,
    MthTimelineTreePanel,
    MthTurnItem,
    extract_action_card_blocks,
    strip_action_card_blocks,
)
from nicegui_ai.mth.state import MthCapabilities


def test_action_card_parser_stripper_and_widget() -> None:
    md = (
        "Here is a suggestion:\n\n"
        "```action-card\n"
        '{"action": "enable-plugin", "title": "Enable Verify", "brief": "Run repo checks", "details": {"plugin": "verify-repo-tool"}}\n'
        "```\n\n"
        "After text."
    )
    cards, cleaned = extract_action_card_blocks(md)
    assert len(cards) == 1
    assert cards[0]["action"] == "enable-plugin"
    assert "Enable Verify" not in cleaned
    assert "Here is a suggestion:" in cleaned
    assert "After text." in cleaned
    assert strip_action_card_blocks("plain text") == "plain text"
    assert extract_action_card_blocks("") == ([], "")

    acted: list[tuple[str, str]] = []
    with ui.column():
        card = MthActionCard(
            card_id="1:5",
            action="enable-plugin",
            title="Enable Verify",
            brief="Run checks",
            details={"plugin": "verify-repo-tool", "meta": {"x": 1}},
            on_act=lambda cid, verb: acted.append((cid, verb)),
        )
        card._trigger("enable")
        assert card.phase == "acting"
        assert acted == [("1:5", "enable")]
        card.set_decision("settled", details={"enabled": True})
        assert card.phase == "settled"
        assert card.details["enabled"] is True
        card.set_decision("refused", reason="sandbox is read-only")
        assert card.reason == "sandbox is read-only"


def test_timeline_action_card_and_tts_read_aloud() -> None:
    acted: list[tuple[str, str]] = []
    spoken: list[str] = []
    with ui.column():
        timeline = MthTimeline(
            on_action_card_act=lambda cid, verb: acted.append((cid, verb)),
            on_read_aloud=lambda text: spoken.append(text),
            tts_available=False,
        )
        turn = MthTurnItem(
            turn_id="t1",
            user_text="hi",
            assistant_text=(
                "Done.\n"
                "```action-card\n"
                '{"action": "enter-worktree", "title": "Isolate", "details": {"slug": "wt-1"}}\n'
                "```"
            ),
        )
        timeline.render_turn(turn)
        bubble = timeline._assistant_bubbles["t1"]
        assert "Isolate" not in bubble.markdown.content
        assert bubble.read_aloud_btn.visible is False

        timeline.set_tts_available(True)
        assert bubble.read_aloud_btn.visible is True
        bubble._handle_read_aloud()
        assert spoken == ["Done."]

        widget = timeline.set_action_card(
            "t1",
            {
                "cardId": "1:2",
                "action": "enter-worktree",
                "title": "Isolate",
                "brief": "Branch wt-1",
                "details": {"slug": "wt-1"},
            },
        )
        assert widget is not None
        timeline.update_action_card("1:2", "settled", details={"path": "/tmp/wt-1"})
        assert widget.phase == "settled"


def test_composer_voice_stt_and_draft_insertion() -> None:
    audio_events: list[str] = []
    with ui.column():
        composer = MthComposer(
            on_voice_audio=lambda b64: audio_events.append(b64),
            stt_available=False,
        )
        assert composer.mic_btn.visible is False
        composer.set_voice_available(True)
        assert composer.mic_btn.visible is True

        composer.insert_draft("hello")
        assert composer.get_text() == "hello"
        composer.insert_draft("world")
        assert composer.get_text() == "hello world"
        composer.set_text("prefix ")
        composer.insert_draft("tail")
        assert composer.get_text() == "prefix tail"

        composer.set_recording(True)
        assert composer.is_recording is True
        composer._handle_voice_audio_event(
            SimpleNamespace(args={"audioBase64": "UklGRg=="})
        )
        assert composer.is_recording is False
        assert audio_events == ["UklGRg=="]


def test_stats_view_forge_inspector_and_timeline_tree() -> None:
    refreshed: list[str] = []
    created_wt: list[tuple[str, str]] = []
    entered_wt: list[str] = []
    exited_wt: list[bool] = []
    removed_wt: list[str] = []
    rerun_prs: list[int | None] = []
    annotated: list[tuple[str, str | None]] = []

    with ui.column():
        stats_view = MthStatsView(on_refresh=lambda: refreshed.append("stats"))
        stats_view.set_stats(
            {
                "summary": {
                    "turns": 1,
                    "steps": 2,
                    "tps": 42.5,
                    "llmMs": 1200.0,
                    "toolMs": 300.0,
                    "cacheHitPercent": 75.0,
                    "contextTokens": 12000,
                    "contextWindow": 128000,
                    "totalTokens": 15000,
                    "costUsd": 0.0123,
                },
                "turns": [
                    {
                        "turn": 1,
                        "steps": 2,
                        "model": "gpt-5",
                        "contextTokens": 12000,
                        "ttftMs": 180.0,
                        "llmMs": 1200.0,
                        "toolMs": 300.0,
                        "tps": 42.5,
                        "uncachedInputTokens": 3000,
                        "cacheReadTokens": 9000,
                        "cacheWriteTokens": 0,
                        "outputTokens": 3000,
                        "cacheHitPercent": 75.0,
                        "costUsd": 0.0123,
                    }
                ],
                "steps": [
                    {
                        "turn": 1,
                        "step": 1,
                        "model": "gpt-5",
                        "contextTokens": 12000,
                        "ttftMs": 180.0,
                        "llmMs": 600.0,
                        "toolMs": 300.0,
                        "tps": 40.0,
                        "uncachedInputTokens": 3000,
                        "cacheReadTokens": 9000,
                        "cacheWriteTokens": 0,
                        "outputTokens": 1500,
                        "cacheHitPercent": 75.0,
                        "costUsd": 0.006,
                    }
                ],
            }
        )
        stats_view._set_scope("steps")
        assert stats_view.scope == "steps"

        forge = MthForgePanel(
            on_refresh=lambda: refreshed.append("forge"),
            on_create_worktree=lambda slug, base: created_wt.append((slug, base)),
            on_enter_worktree=lambda p: entered_wt.append(p),
            on_exit_worktree=lambda rm: exited_wt.append(rm),
            on_remove_worktree=lambda p: removed_wt.append(p),
            on_rerun_checks=lambda n: rerun_prs.append(n),
        )
        forge.set_state(
            {
                "repositoryRoot": "/tmp/repo",
                "branch": "feat/p1",
                "isWorktree": True,
                "dirty": [{"path": "foo.py", "status": "M"}],
                "worktrees": [
                    {
                        "path": "/tmp/repo",
                        "branch": "main",
                        "isMain": True,
                        "isCurrent": False,
                    },
                    {
                        "path": "/tmp/repo.worktrees/p1",
                        "branch": "feat/p1",
                        "isMain": False,
                        "isCurrent": True,
                    },
                ],
                "pullRequest": {
                    "number": 42,
                    "title": "P1 PR",
                    "state": "OPEN",
                    "mergeable": "MERGEABLE",
                    "reviewDecision": "APPROVED",
                    "checks": [{"name": "ci", "conclusion": "SUCCESS"}],
                },
            }
        )
        assert forge.state["branch"] == "feat/p1"

        tl_panel = MthTimelineTreePanel(
            on_refresh=lambda: refreshed.append("timeline"),
            on_annotate=lambda text, tid: annotated.append((text, tid)),
        )
        tl_panel.set_state(
            {
                "activeTreeId": "tree-1",
                "trees": [
                    {
                        "id": "tree-1",
                        "title": "P1 Rollout",
                        "description": "Ship P1",
                        "tasks": [
                            {"id": "t1", "title": "Wave 1", "status": "completed"},
                            {
                                "id": "t2",
                                "parent": "t1",
                                "title": "Subtask",
                                "status": "in_progress",
                            },
                        ],
                    }
                ],
                "annotations": [{"text": "Looks good"}],
            }
        )
        assert tl_panel.state["activeTreeId"] == "tree-1"

        insp = MthRuntimeInspectorPanel(on_refresh=lambda: refreshed.append("insp"))
        insp.set_snapshot(
            runtime_data={
                "services": [{"name": "actionCards", "type": "ActionCardsService"}],
                "fibers": [
                    {
                        "uid": 0,
                        "name": "root",
                        "state": "ACTIVE",
                        "services": ["actionCards"],
                    },
                ],
            },
            session_data={
                "projections": {"as_of_seq": 3, "values": {"title": "Session"}},
                "events": [
                    {"seq": 0, "type": "user/message", "payload": {"text": "hi"}}
                ],
                "llmFetches": [
                    {
                        "seq": 1,
                        "type": "assistant/message",
                        "provider": "p",
                        "model": "m",
                        "usage": {"totalTokens": 10},
                    }
                ],
            },
        )
        for subtab in ("projections", "events", "fetches", "animas"):
            insp._set_subtab(subtab)
            assert insp.subtab == subtab

        drawer = MthInspectorDrawer(
            capabilities=MthCapabilities(
                worktrees=True,
                github_forge=True,
                timeline=True,
                inspector=True,
            ),
            on_refresh_forge=lambda: refreshed.append("drawer-forge"),
            on_refresh_timeline=lambda: refreshed.append("drawer-timeline"),
            on_refresh_inspector=lambda: refreshed.append("drawer-inspector"),
        )
        drawer.update_forge({"branch": "main", "worktrees": [], "dirty": []})
        drawer.update_timeline_tree({"trees": []})
        drawer.update_inspector(
            runtime_data={"fibers": []}, session_data={"events": []}
        )
        drawer.set_tab("forge")
        assert drawer.forge_panel.visible is True
        drawer.set_tab("timeline")
        assert drawer.timeline_tree_panel.visible is True
        drawer.set_tab("inspector")
        assert drawer.runtime_inspector.visible is True
        assert refreshed == ["drawer-forge", "drawer-timeline", "drawer-inspector"]

        disabled_drawer = MthInspectorDrawer(
            capabilities=MthCapabilities(
                worktrees=False,
                github_forge=False,
                timeline=False,
                inspector=False,
            ),
            on_refresh_forge=lambda: refreshed.append("disabled-forge"),
            on_refresh_timeline=lambda: refreshed.append("disabled-timeline"),
            on_refresh_inspector=lambda: refreshed.append("disabled-inspector"),
        )
        for tab in ("forge", "timeline", "inspector", "diff"):
            disabled_drawer.set_tab(tab)
        assert "disabled-forge" not in refreshed
        assert "disabled-timeline" not in refreshed
        assert "disabled-inspector" not in refreshed

        app_state = MthAppState(sessions=[MthSession(id="s1", title="Test")])
        app = MthApp(
            state=app_state,
            on_refresh_stats=lambda: refreshed.append("app-stats"),
        )
        app.apply_capabilities(
            MthCapabilities(
                voice_stt=True,
                voice_tts=True,
                worktrees=True,
                github_forge=True,
                timeline=True,
                inspector=True,
            )
        )
        assert app.composer.mic_btn.visible is True
        app.set_active_view("stats")
        assert app.state.active_view == "stats"
        assert "app-stats" in refreshed
        app.set_active_view("chat")
        assert app.state.active_view == "chat"


def test_p1_panels_empty_truncation_and_cycle_guards() -> None:
    notes: list[tuple[str, str]] = []
    with ui.column():
        card = MthActionCard(
            card_id="c-unk",
            action="custom-action",
            title="Custom Action",
            brief="Custom brief",
            details={"key": "val"},
            phase="pending",
        )
        assert card.action == "custom-action"

        stats = MthStatsView()
        stats.set_stats({})
        assert stats.stats_data == {}

        forge = MthForgePanel()
        forge.set_state(
            {
                "branch": "feat/x",
                "dirty": [{"path": f"f{i}.py", "status": "M"} for i in range(18)],
                "worktrees": [],
                "ghAvailable": False,
            }
        )
        forge.set_state(
            {
                "branch": "feat/x",
                "dirty": [],
                "worktrees": [],
                "pullRequest": {
                    "number": 9,
                    "title": "PR",
                    "state": "OPEN",
                    "mergeable": "MERGEABLE",
                    "checks": [
                        {"name": f"c{i}", "conclusion": "SUCCESS"} for i in range(15)
                    ],
                },
            }
        )
        assert len(forge.state["pullRequest"]["checks"]) == 15

        tl = MthTimelineTreePanel(
            on_annotate=lambda tid, txt: notes.append((tid, txt)),
        )
        tl.set_state({"trees": []})
        # Cyclic tasks + deep tasks should terminate safely without RecursionError
        tl.set_state(
            {
                "activeTreeId": "cyc",
                "trees": [
                    {
                        "id": "cyc",
                        "title": "Cycle Test",
                        "tasks": [
                            {
                                "id": "a",
                                "parent": "b",
                                "title": "A",
                                "status": "pending",
                            },
                            {
                                "id": "b",
                                "parent": "a",
                                "title": "B",
                                "status": "failed",
                            },
                            {"id": "root", "title": "Root", "status": "completed"},
                        ],
                    }
                ],
            }
        )
        assert tl.state["activeTreeId"] == "cyc"

        insp = MthRuntimeInspectorPanel()
        insp.type_filter = "turn"
        insp.set_snapshot(
            runtime_data={"services": [], "fibers": []},
            session_data={
                "projections": {"as_of_seq": 1, "values": {}},
                "events": [
                    {"seq": 0, "type": "turn/start", "payload": {}},
                    {"seq": 1, "type": "user/message", "payload": {}},
                ],
                "llmFetches": [],
            },
        )
        assert insp.type_filter == "turn"
