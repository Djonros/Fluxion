"""Orchestrator: router, prompt builder, assistant facade, and ReAct agent."""
from .strategy import Strategy, QuerySignals
from .router import Router
from .prompt_builder import PromptBuilder, PromptContext, SYSTEM_BASE
from .assistant import Assistant, AskResult, NO_MEMORY
from .agent import CodingAgent, AgentResult, AgentStep, ToolResult
from . import git_helper

__all__ = [
    "Strategy",
    "QuerySignals",
    "Router",
    "PromptBuilder",
    "PromptContext",
    "SYSTEM_BASE",
    "Assistant",
    "AskResult",
    "NO_MEMORY",
    "CodingAgent",
    "AgentResult",
    "AgentStep",
    "ToolResult",
    "git_helper",
]
