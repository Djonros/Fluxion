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