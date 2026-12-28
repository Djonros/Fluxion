--- a/orchestrator/assistant.py
+++ b/orchestrator/assistant.py
@@ -4,6 +4,8 @@
 from __future__ import annotations
 
 import logging
 import re
+import threading
 from collections.abc import Iterator
 from dataclasses import dataclass, field
 from typing import TYPE_CHECKING
@@ -12,6 +14,7 @@
 from .prompt_builder import PromptBuilder, PromptContext, SYSTEM_BASE
 from .router import Router
 from .strategy import QuerySignals, Strategy
+from .conversation_memory import ConversationMemory
 
 if TYPE_CHECKING:
@@ -38,6 +41,7 @@
         web_search: "WebSearch | None" = None,
         prompt_builder: PromptBuilder | None = None,
+        memory: "ConversationMemory | None" = None,
     ):
         self.backend = backend
@@ -52,6 +56,9 @@
         self.history: list[dict[str, str]] = []
+        self.memory = memory if memory is not None else ConversationMemory(
+            llm=self._mem_llm,
+        )
         # False after «Забыть проект»: answers do not look into the project index
         self.use_project = True
@@ -95,12 +102,14 @@
         if source is not None:
             result = AskResult(strategy=Strategy.RAG, signals=self.router.classify(query))
             self._do_rag(query, result, source)
-            result.messages = self._build_messages(query, result, history, style)
-            return result, self.backend.stream(result.messages, gen=gen)
+            result.messages = self._build_messages(
+                query, result, history, style,
+                memory_snippets=self.memory.retrieve_turns(query, k=3))
+            return result, self._record_stream(query, self.backend.stream(result.messages, gen=gen))
 
         result = self._prepare(query, force_strategy)
-        result.messages = self._build_messages(query, result, history, style)
-        return result, self.backend.stream(result.messages, gen=gen)
+        result.messages = self._build_messages(
+            query, result, history, style,
+            memory_snippets=self.memory.retrieve_turns(query, k=3))
+        return result, self._record_stream(query, self.backend.stream(result.messages, gen=gen))
@@ -178,9 +187,12 @@
     def _build_messages(
         self,
         query: str,
         result: AskResult,
         history: list[dict[str, str]] | None,
         style: str = "",
+        memory_snippets: list[str] | None = None,
     ) -> list[dict[str, str]]:
         rag_snippets: list[tuple[str, str]] = []
         web_snippets: list[tuple[str, str]] = []
@@ -190,6 +202,10 @@
             rag_snippets = [("rag", ctx_text)]
         note = self.archive_note()
+        mem_note = self.memory.note()
+        if mem_note:
+            note = f"{note}\n\n{mem_note}" if note else mem_note
         if note:
             style = f"{style}\n\n{note}" if style else note
@@ -199,8 +215,12 @@
             ctx_text = WS.build_context(self._last_web_contexts)
             web_snippets = [("web", ctx_text)]
+        snippets: list[tuple[str, str]] = []
+        if memory_snippets:
+            snippets.append(("память", "\n\n".join(memory_snippets)))
+        snippets += rag_snippets + web_snippets
         return self.prompt_builder.build(
             PromptContext(
-                rag_snippets=rag_snippets,
+                rag_snippets=snippets,
                 web_snippets=web_snippets,
                 history=history or self.history,
                 query=query,
                 style=style,
             )
         )
+
+    # ── память диалога ────────────────────────────────────────────
+    def _mem_llm(self, system: str, user: str) -> str:
+        msgs = [{"role": "system", "content": system}, {"role": "user", "content": user}]
+        return "".join(self.backend.stream(msgs))
+
+    def _record_stream(self, query: str, stream):
+        buf: list[str] = []
+        for chunk in stream:
+            buf.append(chunk)
+            yield chunk
+        reply = "".join(buf)
+        self.history.append({"role": "user", "content": query})
+        self.history.append({"role": "assistant", "content": reply})
+        del self.history[:-200]
+        threading.Thread(target=self.memory.after_turn,
+                         args=(query, reply), daemon=True).start()