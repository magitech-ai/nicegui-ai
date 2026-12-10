"""nicegui-ai: Modern AI agent UI primitives for NiceGUI."""

from nicegui_ai import antigravity, mth
from nicegui_ai.adapters import (
    AgUiStreamAdapter,
    BaseStreamAdapter,
    GeminiStreamAdapter,
    OpenCodeStreamAdapter,
    OpenRouterStreamAdapter,
)
from nicegui_ai.antigravity import AntigravityApp
from nicegui_ai.approval_modal import ApprovalModal
from nicegui_ai.artifact import ArtifactCard
from nicegui_ai.artifact_viewer import ArtifactViewerDrawer
from nicegui_ai.branch import BranchPicker
from nicegui_ai.code_block import CodeBlock
from nicegui_ai.composer import AiComposer
from nicegui_ai.drawer import SlideOverDrawer
from nicegui_ai.header import FloatingHeader, TokenRing
from nicegui_ai.icons import LucideIcon, get_lucide_svg
from nicegui_ai.markdown import AiMarkdown, autolink_bare_urls, parse_markdown_blocks
from nicegui_ai.message import AgentMessage, UserMessage
from nicegui_ai.model_selector import (
    ModelOption,
    ModelSelector,
    ReasoningEffortSelector,
)
from nicegui_ai.mth import MthApp
from nicegui_ai.mth.icons import install_coolicons
from nicegui_ai.queued_messages import QueuedMessagesTray
from nicegui_ai.reasoning import ReasoningCard
from nicegui_ai.schema import (
    AgUiEvent,
    AgUiEventType,
    ChatMessage,
    MessageBranch,
    MessageRole,
    QueuedMessage,
    ReasoningStep,
    RunningTask,
    SuggestionPrompt,
    ToolCall,
    ToolStatus,
)
from nicegui_ai.stream import StreamBridge, StreamResult
from nicegui_ai.task_tray import TaskHandle, TaskTray
from nicegui_ai.theme import THEME_CSS, setup_ai_theme
from nicegui_ai.thread import AiThread
from nicegui_ai.tool_call import ToolCallCard
from nicegui_ai.voice_pill import VoicePill

__version__ = "0.4.1"

# Importing the package installs its icon set for every NiceGUI app in the process.
install_coolicons()


__all__ = [
    "AgUiEvent",
    "AgUiEventType",
    "AgUiStreamAdapter",
    "AgentMessage",
    "AiComposer",
    "AiMarkdown",
    "AiThread",
    "AntigravityApp",
    "ApprovalModal",
    "ArtifactCard",
    "ArtifactViewerDrawer",
    "BaseStreamAdapter",
    "BranchPicker",
    "ChatMessage",
    "CodeBlock",
    "FloatingHeader",
    "GeminiStreamAdapter",
    "LucideIcon",
    "MessageBranch",
    "MessageRole",
    "ModelOption",
    "ModelSelector",
    "MthApp",
    "OpenCodeStreamAdapter",
    "OpenRouterStreamAdapter",
    "QueuedMessage",
    "QueuedMessagesTray",
    "ReasoningCard",
    "ReasoningEffortSelector",
    "ReasoningStep",
    "RunningTask",
    "SlideOverDrawer",
    "StreamBridge",
    "StreamResult",
    "SuggestionPrompt",
    "THEME_CSS",
    "TaskHandle",
    "TaskTray",
    "TokenRing",
    "ToolCall",
    "ToolCallCard",
    "ToolStatus",
    "UserMessage",
    "VoicePill",
    "antigravity",
    "get_lucide_svg",
    "mth",
    "autolink_bare_urls",
    "parse_markdown_blocks",
    "setup_ai_theme",
]
