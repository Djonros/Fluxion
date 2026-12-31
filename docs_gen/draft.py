"""Draft — черновик записки: секции с абзацами и таблицами.

Строится кодом или агентом (add_text/add_table), конвертируется в спеку
DOCX (to_docx_spec) и идёт в docs_gen.specs.pz_spec / builder.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Section:
    num: str
    title: str


@dataclass
class Draft:
    title: str
    sections: list = field(default_factory=list)  # [(Section, [("text"|"table", данные)])]

    def add_section(self, num: str, title: str) -> Section:
        section = Section(num, title)
        self.sections.append((section, []))
        return section

    def add_text(self, section: Section, text: str) -> None:
        for sec, blocks in self.sections:
            if sec is section:
                blocks.append(("text", text))
                return
        raise ValueError(f"Секция {section.num} не в этом черновике")

    def add_table(self, section: Section, headers: list[str], rows: list[list]) -> None:
        for sec, blocks in self.sections:
            if sec is section:
                blocks.append(("table", {"headers": headers, "rows": rows}))
                return
        raise ValueError(f"Секция {section.num} не в этом черновике")

    def to_docx_spec(self) -> dict:
        return {
            "title": self.title,
            "sections": [
                {"num": sec.num, "title": sec.title,
                 "paragraphs": [t for kind, t in blocks if kind == "text"],
                 "tables": [t for kind, t in blocks if kind == "table"]}
                for sec, blocks in self.sections
            ],
        }
