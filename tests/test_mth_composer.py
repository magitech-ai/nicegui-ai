"""Tests for mth composer module."""

from nicegui_ai.mth.composer import MthComposer


def test_mth_composer_init():
    composer = MthComposer()
    assert composer is not None


def test_mth_composer_model_catalog_grouping_and_fallback():
    """set_available_models groups by provider and falls back when unserved."""
    from nicegui_ai.mth.state import MthModelOption

    composer = MthComposer()
    assert composer.available_models == []

    options = [
        MthModelOption(
            provider="pollinations", id="openai-fast", name="openai-fast", badge="Free"
        ),
        MthModelOption(
            provider="openrouter",
            id="nvidia/nemotron-3.5-super-vl:free",
            name="NVIDIA: Nemotron 3.5 Super VL (free)",
            badge="Free",
        ),
        MthModelOption(
            provider="openrouter", id="google/gemma-4-31b-it:free", badge="Free"
        ),
    ]
    composer.current_model = "claude-3-5-sonnet"
    composer.set_available_models(options)
    assert composer.current_model == "openai-fast"  # unserved -> first discovered

    groups = dict(composer._model_options_by_provider())
    assert list(groups) == ["pollinations", "openrouter"]
    assert groups["openrouter"][1].label() == "google/gemma-4-31b-it:free"

    composer.set_available_models(
        [MthModelOption(provider="mock", id="default-chat")], current="default-chat"
    )
    assert composer.current_model == "default-chat"


def test_mth_composer_empty_catalog_keeps_last_selection():
    """An empty host catalog is truthful: no fake entries, last pick retained."""
    from nicegui_ai.mth.state import MthModelOption

    composer = MthComposer(
        current_model="default-chat",
        available_models=[MthModelOption(provider="mock", id="default-chat")],
    )
    composer.set_available_models([])
    assert composer.available_models == []
    assert composer.current_model == "default-chat"


def test_mth_composer_dsh_parity_interactions():
    """Verify >4 models search pane, /model-/plan-/goal, busy queue, question takeover, risk confirm."""
    from nicegui_ai.mth.state import MthModelOption

    sent: list[str] = []
    queued: list[str] = []
    answers: list[dict] = []
    goals: list[str] = []
    composer = MthComposer(
        on_send=lambda t: sent.append(t),
        on_queue_message=lambda m: queued.append(m.text),
        on_goal_change=lambda g: goals.append(g.objective),
    )

    # > 4 models triggers inline search pane
    many = [
        MthModelOption(
            provider="openrouter", id=f"m-{i}", name=f"Model {i}", badge="Free"
        )
        for i in range(6)
    ]
    composer.set_available_models(many)
    assert composer._selected_model_option() is not None
    assert composer._selected_model_option().id == "m-0"

    # /model, /plan, /goal dispatch locally instead of sending chat prompt
    composer.set_text("/model")
    composer.submit()
    assert sent == []
    composer.set_text("/plan")
    composer.submit()
    assert composer.plan_mode is True
    assert sent == []
    composer.set_text("/goal")
    composer.submit()
    assert sent == []

    # Busy-Enter queue mode enqueues and pop_next_queued drains
    composer.set_running(True)
    composer.set_busy_send_mode("queue")
    composer.set_text("queued follow-up")
    composer.submit()
    assert sent == []
    assert queued == ["queued follow-up"]
    nxt = composer.pop_next_queued()
    assert nxt is not None and nxt.text == "queued follow-up"
    assert composer.pop_next_queued() is None

    # Busy-Enter steer mode sends immediately
    composer.set_busy_send_mode("steer")
    composer.set_text("steer now")
    composer.submit()
    assert sent == ["steer now"]
    composer.set_running(False)

    # @ reference live filtering & insertion
    composer.input.set_value("check @READ")
    composer._handle_input_change(None)
    composer._insert_reference("README.md")
    assert "@README.md" in (composer.input.value or "")

    # Permission risk dialog for elevated presets
    composer._request_permission_change("full-access")
    composer._request_permission_change("read-only")
    assert composer.permission_preset == "read-only"

    # User question takeover + settle
    composer.show_user_question(
        "q-1",
        "Which mode?",
        options=["Fast", "Thorough"],
        on_answer=lambda p: answers.append(p),
    )
    composer._settle_question(
        "q-1",
        {"questionId": "q-1", "selected": ["Fast"]},
        on_answer=lambda p: answers.append(p),
    )
    composer._settle_question("q-2", None, on_answer=lambda p: answers.append(p))
    assert answers[0]["selected"] == ["Fast"]
    assert answers[1]["skipped"] is True

    # Goal toggle/clear notify callback
    composer._toggle_goal_pause()
    composer._clear_goal()
    assert len(goals) >= 2
