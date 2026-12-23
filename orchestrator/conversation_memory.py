"""Долговременная память диалога: карточка фактов + скользящее резюме + выборка ходов."""
from __future__ import annotations

import json
import logging
import math
import re
import threading
from pathlib import Path
from typing import Callable, Sequence

logger = logging.getLogger(__name__)

_TOKEN_RE = re.compile(r"[\wа-яё]+", re.IGNORECASE)


def _tokens(text: str) -> list[str]:
    return _TOKEN_RE.findall(text or "")


def _cos(a: Sequence[float], b: Sequence[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a)) or 1.0
    nb = math.sqrt(sum(y * y for y in b)) or 1.0
    return dot / (na * nb)


class ConversationMemory:
    """Слой 1: карточка проекта (всегда в системе).
    Слой 2: скользящее резюме старых ходов.
    Слой 3: top-k релевантных прошлых обменов по текущему запросу."""

    def __init__(
        self,
        llm: Callable[[str, str], str] | None = None,
        embed: Callable[[str], Sequence[float]] | None = None,
        path: Path | None = None,
        card_max_lines: int = 40,
        window: int = 6,       # последние обмены живут «сырыми»
        roll_every: int = 8,   # как часто досжимать резюме
    ):
        self._llm = llm
        self._embed = embed
        self._path = path
        self._card: list[str] = []
        self._summary = ""
        self._turns: list[dict] = []
        self._vecs: list[Sequence[float] | None] = []
        self._card_max = card_max_lines
        self._window = window
        self._roll_every = roll_every
        self._since_roll = 0
        self._lock = threading.Lock()
        self._file_lock = threading.Lock()
        if path:
            self._load(path)

    # ── запись ────────────────────────────────────────────────────
    def add_turn(self, role: str, text: str) -> None:
        text = (text or "").strip()
        if not text:
            return
        rec = {"role": role, "text": text[:4000]}
        with self._lock:
            self._turns.append(rec)
            self._vecs.append(self._embed(text[:1000]) if self._embed else None)
            self._since_roll += 1
        if self._path:
            try:
                self._path.parent.mkdir(parents=True, exist_ok=True)
                with self._file_lock, open(self._path, "a", encoding="utf-8") as fh:
                    fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
            except OSError:
                logger.warning("memory file append failed", exc_info=True)

    # ── слой 3: выборка прошлых ходов ────────────────────────────
    def retrieve_turns(self, query: str, k: int = 3) -> list[str]:
        with self._lock:
            turns, vecs = list(self._turns), list(self._vecs)
        if not turns:
            return []
        qv = self._embed(query) if self._embed else None
        qtok = set(_tokens(query))
        scored = []
        for t, v in zip(turns, vecs):
            if qv is not None and v is not None:
                score = _cos(qv, v)
            else:  # фолбэк без эмбеддера: перекрытие токенов
                ttok = set(_tokens(t["text"]))
                score = len(qtok & ttok) / max(1, len(qtok | ttok))
            scored.append((score, t))
        scored.sort(key=lambda p: p[0], reverse=True)
        return [f"{t['role']}: {t['text'][:600]}" for s, t in scored[:k] if s > 0.02]

    # ── слой 2: скользящее резюме ─────────────────────────────────
    def maybe_roll(self) -> None:
        if self._llm is None or self._since_roll < self._roll_every:
            return
        self._since_roll = 0
        with self._lock:
            old = self._turns[:-self._window] if len(self._turns) > self._window else []
            summary = self._summary
        if not old:
            return
        log = "\n".join(f"{t['role']}: {t['text'][:300]}" for t in old[-12:])
        try:
            self._summary = self._llm(
                "Сожми диалог в резюме ≤120 слов. Сохрани: решения, факты, имена "
                "файлов/функций, незавершённые задачи. Без воды.",
                f"Старое резюме:\n{summary or '(пусто)'}\n\nХоды:\n{log}",
            ).strip()
        except Exception:
            logger.warning("memory roll failed", exc_info=True)

    # ── слой 1: карточка фактов ───────────────────────────────────
    def extract_facts(self, user_text: str, assistant_text: str) -> None:
        if self._llm is None:
            return
        try:
            raw = self._llm(
                "Извлеки ДОЛГОВРЕЧНЫЕ факты диалога: стек, пути, соглашения, принятые "
                "решения, предпочтения пользователя. По одному факту на строку; "
                "если фактов нет — верни пустую строку.",
                f"user: {user_text[:600]}\nassistant: {assistant_text[:600]}",
            )
        except Exception:
            logger.warning("fact extraction failed", exc_info=True)
            return
        with self._lock:
            for line in raw.splitlines():
                fact = line.strip("- •\t").strip()
                if 3 < len(fact) < 200 and fact not in self._card:
                    self._card.append(fact)
            self._card = self._card[-self._card_max:]

    # ── выдача в контекст ─────────────────────────────────────────
    def note(self) -> str:
        parts = []
        if self._card:
            parts.append("КАРТОЧКА ПРОЕКТА (факты ИЗВЕСТНЫ — не переспрашивай):\n"
                         + "\n".join(f"- {c}" for c in self._card))
        if self._summary:
            parts.append("РЕЗЮМЕ ДИАЛОГА:\n" + self._summary)
        if not parts:
            return ""
        parts.append("ПАМЯТЬ: факты из карточки/резюме и блоков «Память диалога» используй без "
                     "уточнений. Переспрашивай только отсутствующее — одним вопросом.")
        return "\n\n".join(parts)

    def after_turn(self, query: str, reply: str) -> None:
        """Фоновая обработка хода: запись + извлечение фактов + дожим резюме."""
        self.add_turn("user", query)
        self.add_turn("assistant", reply)
        self.extract_facts(query, reply)
        self.maybe_roll()

    # ── персистентность ───────────────────────────────────────────
    def _load(self, path: Path) -> None:
        if not path.exists():
            return
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                rec = json.loads(line)
                self._turns.append(rec)
                self._vecs.append(self._embed(rec["text"][:1000]) if self._embed else None)
            except Exception:
                continue
