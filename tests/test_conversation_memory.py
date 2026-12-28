"""Тесты долговременной памяти диалога (orchestrator/conversation_memory.py)."""
from __future__ import annotations

import json
import threading
import time

from core.config import Settings

from orchestrator.conversation_memory import ConversationMemory, _tokens


# ── helpers ────────────────────────────────────────────────────────────────

class FakeBackend:
    """Мини-бэкенд: стримит заранее заданный ответ, запоминает вызовы."""

    model = "fake"

    def __init__(self, reply="факт один"):
        self.reply = reply
        self.calls: list[list[dict]] = []

    def stream(self, messages, gen=None):
        self.calls.append(list(messages))
        yield self.reply

    def generate(self, messages, gen=None):
        return "".join(self.stream(messages))

    def is_available(self):
        return True


def _settings(tmp_path):
    s = Settings()
    s.paths.data_dir = str(tmp_path / "data")
    return s


# ── unit: ConversationMemory ───────────────────────────────────────────────

class TestConversationMemory:
    def test_tokens_russian(self):
        assert _tokens("Привет, мир! abc123") == ["Привет", "мир", "abc123"]

    def test_add_turn_and_retrieve_by_tokens(self):
        mem = ConversationMemory()  # без LLM и эмбеддера: фолбэк по токенам
        mem.add_turn("user", "где файл config.py в проекте")
        mem.add_turn("assistant", "config.py лежит в core/config.py")
        mem.add_turn("user", "какая погода в Пекине")
        hits = mem.retrieve_turns("config.py где лежит")
        assert 0 < len(hits) <= 3
        assert any("config.py" in h for h in hits)

    def test_retrieve_threshold_drops_unrelated(self):
        mem = ConversationMemory()
        mem.add_turn("user", "какая погода в Пекине")
        assert mem.retrieve_turns("настройки лицензии Макси") == []

    def test_note_empty_memory(self):
        assert ConversationMemory().note() == ""

    def test_note_with_card_and_summary(self):
        mem = ConversationMemory()
        mem._card = ["стек: Python 3.14"]
        mem._summary = "Обсуждали память диалога"
        note = mem.note()
        assert "КАРТОЧКА ПРОЕКТА" in note and "стек: Python 3.14" in note
        assert "РЕЗЮМЕ ДИАЛОГА" in note and "Обсуждали" in note

    def test_extract_facts_dedup_and_cap(self):
        mem = ConversationMemory(llm=lambda s, u: "- факт а\n- факт б\n- факт а")
        mem.extract_facts("вопрос", "ответ")
        assert mem._card == ["факт а", "факт б"]
        mem._card_max = 3
        mem.extract_facts("в2", "о2")
        assert len(mem._card) <= 3

    def test_extract_facts_llm_failure_is_silent(self):
        def boom(system, user):
            raise RuntimeError("offline")

        mem = ConversationMemory(llm=boom)
        mem.extract_facts("в", "о")  # не должно падать
        assert mem._card == []

    def test_maybe_roll_requires_enough_turns(self):
        calls = []

        def llm(system, user):
            calls.append(user)
            return "резюме"

        mem = ConversationMemory(llm=llm, roll_every=4, window=2)
        mem.add_turn("user", "раз")
        mem.maybe_roll()
        assert calls == []
        for i in range(4):
            mem.add_turn("user", f"ход {i}")
        mem.maybe_roll()
        assert calls and mem._summary == "резюме"

    def test_after_turn_records_both_sides(self):
        mem = ConversationMemory(llm=lambda s, u: "факт")
        mem.after_turn("вопрос", "ответ")
        assert [t["role"] for t in mem._turns] == ["user", "assistant"]

    def test_persistence_roundtrip(self, tmp_path):
        path = tmp_path / "dialog_memory.jsonl"
        mem = ConversationMemory(path=path)
        mem.add_turn("user", "сохранись")
        assert path.exists()
        rec = json.loads(path.read_text(encoding="utf-8").splitlines()[0])
        assert rec == {"role": "user", "text": "сохранись"}
        mem2 = ConversationMemory(path=path)
        assert len(mem2._turns) == 1 and mem2._turns[0]["text"] == "сохранись"

    # regression: desktop chat and a messenger bot may finish a turn together
    def test_parallel_add_turn_is_thread_safe(self, tmp_path):
        path = tmp_path / "mem.jsonl"
        mem = ConversationMemory(path=path)
        errors: list[Exception] = []

        def writer(n):
            try:
                for i in range(50):
                    mem.add_turn("user", f"{n}-{i}")
            except Exception as exc:  # pragma: no cover
                errors.append(exc)

        threads = [threading.Thread(target=writer, args=(n,)) for n in range(4)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        assert not errors
        assert len(mem._turns) == 200
        assert len(path.read_text(encoding="utf-8").splitlines()) == 200


# ── integration: Assistant ─────────────────────────────────────────────────

class TestAssistantMemory:
    def test_facade_history_and_memory_recorded(self, tmp_path):
        from orchestrator.assistant import Assistant

        backend = FakeBackend(reply="хорошо")
        assistant = Assistant(backend=backend, settings=_settings(tmp_path))
        result, stream = assistant.ask_stream("старое имя Джон")
        reply = "".join(stream)
        assert reply == "хорошо"
        # фасадная история теперь наполняется и без внешнего history
        assert assistant.history[-1] == {"role": "assistant", "content": "хорошо"}
        assert assistant.history[-2]["role"] == "user"
        # ход попал в память
        assert any("Джон" in t["text"] for t in assistant.memory._turns)

    def test_facade_history_not_duplicated_on_retry(self, tmp_path):
        """Регрессия «roles must alternate»: фасад дописывает ход в свою историю
        только когда caller не ведёт свою (history=None). Повтор хода с тем же
        внешним history не должен давать два user подряд в сообщениях модели."""
        from orchestrator.assistant import Assistant

        calls: list[list[dict]] = []

        class TracingBackend(FakeBackend):
            def stream(self, messages, gen=None):
                calls.append(list(messages))
                yield from super().stream(messages, gen)

        backend = TracingBackend(reply="ок")
        assistant = Assistant(backend=backend, settings=_settings(tmp_path))
        # ход 1: GUI передаёт копию истории без текущего user
        _r, s = assistant.ask_stream("проверка связи", history=[])
        "".join(s)
        # ход 2: GUI передаёт [user1, assistant1]
        h = [{"role": "user", "content": "проверка связи"},
             {"role": "assistant", "content": "ок"}]
        _r, s = assistant.ask_stream("ещё раз", history=h)
        "".join(s)
        # повтор («ещё раз»): тот же внешний history — user не дублируется
        _r, s = assistant.ask_stream("ещё раз", history=h)
        "".join(s)
        time.sleep(0.2)
        chats = [c for c in calls if c[-1]["content"] == "ещё раз"]
        assert chats, "чат-вызов не найден"
        for c in chats:
            roles = [m["role"] for m in c]
            user_positions = [i for i, r in enumerate(roles) if r == "user"]
            for a_pos in [i for i, r in enumerate(roles) if r == "assistant"]:
                assert user_positions[0] < a_pos, roles
            assert roles.count("user") == roles.count("assistant") + 1

    def test_facade_history_written_when_no_history_given(self, tmp_path):
        """history не передан: фасад сам ведёт историю (прежний баг пустого history)."""
        from orchestrator.assistant import Assistant

        backend = FakeBackend(reply="хорошо")
        assistant = Assistant(backend=backend, settings=_settings(tmp_path))
        result, stream = assistant.ask_stream("старое имя Джон")
        "".join(stream)
        assert assistant.history[-1] == {"role": "assistant", "content": "хорошо"}
        assert assistant.history[-2]["role"] == "user"

    def test_memory_note_reaches_system_prompt(self, tmp_path):
        from orchestrator.assistant import Assistant

        backend = FakeBackend(reply="ок")
        assistant = Assistant(backend=backend, settings=_settings(tmp_path))
        assistant.memory._card = ["пользователя зовут Джон"]
        result, stream = assistant.ask_stream("как меня зовут")
        "".join(stream)
        # calls[-1] может быть фоновым вызовом памяти (факты/резюме);
        # чат-вызов — тот, где последнее сообщение совпадает с запросом
        chat = next(c for c in backend.calls if c[-1]["content"] == "как меня зовут")
        assert "пользователя зовут Джон" in chat[0]["content"]

    def test_memory_snippets_in_system_block(self, tmp_path):
        """Прошлые ходы — в системном блоке (не отдельным user-сообщением):
        user-блок перед историей давал два user подряд и ронял GGUF-модели."""
        from orchestrator.assistant import Assistant

        backend = FakeBackend(reply="ок")
        assistant = Assistant(backend=backend, settings=_settings(tmp_path))
        assistant.memory.add_turn("user", "работаем с 714094.2801094")
        result, stream = assistant.ask_stream("продолжаем с той же деталью")
        "".join(stream)
        chat = next(c for c in backend.calls if c[-1]["content"] == "продолжаем с той же деталью")
        roles = [m["role"] for m in chat]
        # два user подряд запрещены (GGUF «roles must alternate»)
        for i in range(1, len(roles)):
            assert not (roles[i] == "user" and roles[i - 1] == "user"), roles
        assert roles[0] == "system"
        body = "\n".join(m["content"] for m in chat)
        assert "714094.2801094" in body  # прошлый ход дошёл до модели
        assert "ПАМЯТЬ ДИАЛОГА" in chat[0]["content"]  # в system, отдельного user-блока нет

    def test_no_memory_mode(self, tmp_path):
        from orchestrator.assistant import NO_MEMORY, Assistant

        backend = FakeBackend(reply="ок")
        assistant = Assistant(backend=backend, settings=_settings(tmp_path), memory=NO_MEMORY)
        result, stream = assistant.ask_stream("привет")
        "".join(stream)
        time.sleep(0.1)
        assert assistant.history == []
        assert assistant.memory._turns == []

    def test_stop_stream_leaves_no_memory_thread_hang(self, tmp_path):
        """Закрытие потока («Стоп») не должно ронять следующий ход."""
        from orchestrator.assistant import Assistant

        backend = FakeBackend(reply="длинный ответ")
        assistant = Assistant(backend=backend, settings=_settings(tmp_path))
        _result, stream = assistant.ask_stream("первый вопрос")
        next(stream)  # начали читать и бросили («Стоп»)
        stream.close()
        time.sleep(0.1)
        result, stream2 = assistant.ask_stream("второй вопрос")
        assert "".join(stream2) == "длинный ответ"

    def test_reset_clears_only_history(self, tmp_path):
        from orchestrator.assistant import Assistant

        backend = FakeBackend(reply="ок")
        assistant = Assistant(backend=backend, settings=_settings(tmp_path))
        result, stream = assistant.ask_stream("вопрос")
        "".join(stream)
        time.sleep(0.2)  # фоновая запись хода в память
        assistant.reset()
        assert assistant.history == []
        assert assistant.memory._turns  # память переживает сброс истории
