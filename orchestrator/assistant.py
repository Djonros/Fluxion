"""Assistant: single entry point that routes queries and assembles context."""
from __future__ import annotations

import logging
import re
import threading
from collections.abc import Iterator
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from core.inference import ModelBackend
from core.config import GenerationSettings, Settings
from .conversation_memory import ConversationMemory
from .prompt_builder import PromptBuilder, PromptContext, SYSTEM_BASE
from .router import Router
from .strategy import QuerySignals, Strategy

if TYPE_CHECKING:
    from rag.service import RAGService
    from web.pipeline import WebSearch

logger = logging.getLogger(__name__)

RAG_FALLBACK_THRESHOLD = 0.3
ARCHIVE_HITS = 3  # pieces of the design archive next to those of the project
# a question about the design documentation: the archive is searched whatever the router chose
ARCHIVE_HINT_RE = re.compile(r"\d{6}\.\d{7}|\bчерт[её]ж|спецификац|сборочн\w*\s+черт|\bкд\b|архив|"
                             r"извещени|обозначени", re.IGNORECASE)

# memory=NO_MEMORY выключает память совсем (многопользовательский сервер:
# ходы и фасадная история одного пользователя не должны попадать к другому)
NO_MEMORY = object()


@dataclass
class AskResult:
    """Metadata returned alongside streaming tokens."""
    strategy: Strategy
    signals: QuerySignals
    rag_used: bool = False
    rag_sources: list[str] = field(default_factory=list)
    # documents behind the answer: [{"n": 1, "file": path, "label": "Договор.pdf, стр. 3"}]
    citations: list[dict] = field(default_factory=list)
    web_used: bool = False
    web_sources: list[str] = field(default_factory=list)
    messages: list[dict[str, str]] = field(default_factory=list)
    archive_used: int = 0  # pieces of the design archive among the RAG ones


class Assistant:
    """Facade connecting Router → RAG → Web → PromptBuilder → Backend."""

    def __init__(
        self,
        backend: ModelBackend,
        settings: Settings,
        rag_service: "RAGService | None" = None,
        web_search: "WebSearch | None" = None,
        prompt_builder: PromptBuilder | None = None,
        memory: ConversationMemory | None = None,
    ):
        self.backend = backend
        self.settings = settings
        self.rag_service = rag_service
        self.web_search = web_search
        self.prompt_builder = prompt_builder or PromptBuilder(
            num_ctx=settings.generation.num_ctx,
            max_predict=settings.generation.max_tokens,
        )
        self.router = Router()
        self.history: list[dict[str, str]] = []
        # Долговременная память диалога: карточка фактов + резюме + выборка ходов.
        # NO_MEMORY — выключить совсем (multi-user server); иначе по умолчанию
        # создаётся с llm-колбэком (_mem_llm) и файлом data/dialog_memory.jsonl.
        if memory is NO_MEMORY:
            self.memory = ConversationMemory()
            self._memory_off = True
        else:
            self._memory_off = False
            self.memory = memory if memory is not None else ConversationMemory(
                llm=self._mem_llm,
            )
        # False after «Забыть проект»: answers do not look into the project index
        self.use_project = True
        # the design archive (rag/archive.ArchiveIndex) searched together with the project; None — off
        self.archive = None
        self._last_rag_results: list = []
        self._last_web_contexts: list = []

    @property
    def web_available(self) -> bool:
        return self.web_search is not None

    # ── public API ─────────────────────────────────────────────────────────

    def ask(
        self,
        query: str,
        history: list[dict[str, str]] | None = None,
        gen: GenerationSettings | None = None,
        force_strategy: Strategy | None = None,
    ) -> Iterator[str]:
        """Stream a response for *query*. Yields token chunks."""
        result, token_stream = self.ask_stream(query, history, gen, force_strategy)
        yield from token_stream

    def ask_stream(
        self,
        query: str,
        history: list[dict[str, str]] | None = None,
        gen: GenerationSettings | None = None,
        force_strategy: Strategy | None = None,
        style: str = "",
        source=None,
    ) -> tuple[AskResult, Iterator[str]]:
        """Like ask() but also returns AskResult metadata before streaming.
        *style*: the user's manner of writing («Мой стиль»), added to the system prompt.
        *source*: where to look instead of the project index — anything with
        ``search(query, top_k)``, e.g. the design archive (rag/archive.py); no web then."""
        if source is not None:
            result = AskResult(strategy=Strategy.RAG, signals=self.router.classify(query))
            self._do_rag(query, result, source)
            result.messages = self._build_messages(
                query, result, history, style,
                memory_snippets=self.memory.retrieve_turns(query, k=3))
            return result, self._record_stream(
                query, self.backend.stream(result.messages, gen=gen),
                owns_history=history is None)
        result = self._prepare(query, force_strategy)
        result.messages = self._build_messages(
            query, result, history, style,
            memory_snippets=self.memory.retrieve_turns(query, k=3))
        return result, self._record_stream(
            query, self.backend.stream(result.messages, gen=gen),
            owns_history=history is None)

    def classify(self, query: str) -> QuerySignals:
        """Return routing signals without making a backend call."""
        return self.router.classify(query)

    def reset(self) -> None:
        self.history.clear()

    # ── memory plumbing ───────────────────────────────────────────────────

    def _mem_llm(self, system: str, user: str) -> str:
        """Не-стримящий вызов бэкенда для нужд памяти (резюме, факты)."""
        msgs = [{"role": "system", "content": system}, {"role": "user", "content": user}]
        return "".join(self.backend.stream(msgs))

    def _record_stream(self, query: str, stream, owns_history: bool = False):
        """Обёртка потока: пишет ход в фасадную историю и память.

        owns_history: True — caller не ведёт свою историю (history не передан):
        фасад дописывает ход в self.history. Если caller передал свой список
        (GUI, боты), он сам ведёт историю — дубль в фасаде ломал чередование
        ролей и ронял GGUF-модели («roles must alternate») на повторе хода.
        """
        buf: list[str] = []

        def gen():
            for chunk in stream:
                buf.append(chunk)
                yield chunk
            reply = "".join(buf)
            if self._memory_off:
                return  # NO_MEMORY: фасад не пишет историю, память выключена
            if owns_history:
                self.history.append({"role": "user", "content": query})
                self.history.append({"role": "assistant", "content": reply})
                del self.history[:-200]
            threading.Thread(target=self.memory.after_turn,
                             args=(query, reply), daemon=True,
                             name="fluxion-memory").start()

        return gen()

    # ── internals ─────────────────────────────────────────────────────────

    def _prepare(self, query: str, force_strategy: Strategy | None = None) -> AskResult:
        signals = self.router.classify(query)
        if force_strategy:
            signals.strategy = force_strategy
        result = AskResult(strategy=signals.strategy, signals=signals)

        strategy = result.strategy

        # ── RAG ──
        if strategy in (Strategy.RAG, Strategy.RAG_THEN_WEB) and self.rag_service and self.use_project:
            self._do_rag(query, result)
        if self.archive is not None and (strategy in (Strategy.RAG, Strategy.RAG_THEN_WEB)
                                         or ARCHIVE_HINT_RE.search(query)):
            self._do_archive(query, result)

        # ── WEB (always, or fallback from weak RAG) ──
        if strategy == Strategy.WEB and self.web_search:
            self._do_web(query, result)
        elif strategy == Strategy.RAG_THEN_WEB:
            rag_top_score = self._rag_top_score()
            if rag_top_score < RAG_FALLBACK_THRESHOLD and self.web_search:
                self._do_web(query, result)
            elif not result.rag_used and self.web_search:
                self._do_web(query, result)

        # ── Force web if web forced ──
        if force_strategy == Strategy.WEB and self.web_search and not result.web_used:
            self._do_web(query, result)

        return result

    def _do_rag(self, query: str, result: AskResult, source=None) -> None:
        try:
            results = (source or self.rag_service).search(query, top_k=5)
        except Exception:
            logger.warning("RAG retrieval failed", exc_info=True)
            results = []
        if results:
            result.rag_used = True
            result.rag_sources = [
                f"{r.file_path}::{r.name or r.node_type}" for r in results
            ]
            from rag.service import citation_label

            result.citations = [
                {"n": i, "file": r.file_path, "label": citation_label(r)}
                for i, r in enumerate(results[:5], 1) if citation_label(r)
            ]
        self._last_rag_results = results

    def _do_archive(self, query: str, result: AskResult) -> None:
        """Pieces of the design archive after those of the project; cited as «Архив КД: …»."""
        try:
            hits = self.archive.search(query, top_k=ARCHIVE_HITS)
        except Exception:
            logger.warning("Archive search failed", exc_info=True)
            hits = []
        if not hits:
            return
        from rag.service import citation_label

        project = list(self._last_rag_results) if result.rag_used else []
        self._last_rag_results = project + list(hits)
        result.rag_used = True
        result.archive_used = len(hits)
        result.rag_sources += [f"{h.file_path}::{h.name or h.node_type}" for h in hits]
        result.citations += [{"n": len(project) + i, "file": h.file_path, "label": citation_label(h)}
                             for i, h in enumerate(hits, 1)]

    def archive_note(self) -> str:
        """What the model is told about the connected archive (so it knows it is there)."""
        if self.archive is None:
            return ""
        try:
            count = self.archive.file_count
        except Exception:
            return ""
        return (f"К Fluxion подключён архив КД предприятия: {count} файлов (чертежи и модели КОМПАС-3D, PDF, "
                "документы). Фрагменты из него в контексте помечены «Архив КД». Если спрашивают про чертёж, "
                "деталь или изделие, а в контексте их нет — скажи, что в архиве не нашлось, и предложи спросить "
                "точнее: «/архив» и обозначение.")

    def _do_web(self, query: str, result: AskResult) -> None:
        try:
            contexts = self.web_search.run(query)
        except Exception:
            logger.warning("Web search failed", exc_info=True)
            contexts = []
        if contexts:
            result.web_used = True
            result.web_sources = [c.url for c in contexts]
        self._last_web_contexts = contexts

    def _rag_top_score(self) -> float:
        if not self._last_rag_results:
            return 0.0
        return max(r.score for r in self._last_rag_results)

    def _build_messages(
        self,
        query: str,
        result: AskResult,
        history: list[dict[str, str]] | None,
        style: str = "",
        memory_snippets: list[str] | None = None,
    ) -> list[dict[str, str]]:
        rag_snippets: list[tuple[str, str]] = []
        web_snippets: list[tuple[str, str]] = []

        if result.rag_used and self._last_rag_results:
            from rag.service import RAGService
            ctx_text = RAGService.build_context(self._last_rag_results, max_chunks=max(5, len(self._last_rag_results)))
            rag_snippets = [("rag", ctx_text)]

        note = self.archive_note()
        mem_note = self.memory.note()
        if mem_note:
            note = f"{note}\n\n{mem_note}" if note else mem_note
        if memory_snippets:
            # прошлые ходы — в системный блок, не отдельным user-сообщением:
            # user-блок перед историей давал два user подряд и ронял
            # GGUF-модели («roles must alternate»)
            mem_block = "ПАМЯТЬ ДИАЛОГА (прошлые обмены по теме):\n" + "\n\n".join(memory_snippets)
            note = f"{note}\n\n{mem_block}" if note else mem_block
        if note:
            style = f"{style}\n\n{note}" if style else note

        if result.web_used and self._last_web_contexts:
            from web.pipeline import WebSearch as WS
            ctx_text = WS.build_context(self._last_web_contexts)
            web_snippets = [("web", ctx_text)]

        snippets: list[tuple[str, str]] = []
        snippets += rag_snippets + web_snippets

        return self.prompt_builder.build(
            PromptContext(
                rag_snippets=snippets,
                web_snippets=web_snippets,
                history=history or self.history,
                query=query,
                style=style,
            )
        )
