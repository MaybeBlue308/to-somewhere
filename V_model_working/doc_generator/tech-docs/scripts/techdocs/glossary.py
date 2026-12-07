"""Glossary: English technical terms kept as-is, with a definition per language and the Vietnamese
translations to avoid. The skill ships a base glossary; a project adds its own file(s) on top.

Entry: {term, definition_vi, definition_en, aliases?: [...], avoid?: [...], avoid_level?: error|warning}
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

CODE_SPAN_RE = re.compile(r"`[^`]*`")


@dataclass
class Term:
    term: str
    definition: dict
    aliases: list = field(default_factory=list)
    avoid: list = field(default_factory=list)
    avoid_level: str = "error"
    _re: re.Pattern | None = None

    @property
    def pattern(self) -> re.Pattern:
        if self._re is None:
            names = sorted({self.term, *self.aliases}, key=len, reverse=True)
            # Acronyms match case-sensitively ("IT" the test level, not "it"); words do not.
            alt = "|".join(re.escape(n) if re.fullmatch(r"[A-Z0-9][A-Za-z0-9/-]*[A-Z0-9]", n) and n[:2].isupper()
                           else f"(?i:{re.escape(n)})" for n in names)
            self._re = re.compile(rf"(?<![\w-])(?:{alt})(?![\w])")
        return self._re


def load(files: list[Path]) -> dict[str, Term]:
    terms: dict[str, Term] = {}
    for f in files:
        if not f.is_file():
            continue
        with f.open(encoding="utf-8") as fh:
            data = yaml.safe_load(fh) or []
        for e in data:
            t = Term(str(e["term"]),
                     {"vi": e.get("definition_vi", ""), "en": e.get("definition_en", "")},
                     list(e.get("aliases") or []), list(e.get("avoid") or []), e.get("avoid_level", "error"))
            terms[t.term.lower()] = t          # project files override the base entry
    return terms


def prose(text: str) -> str:
    """Text without `code spans`: identifiers and register names are not prose."""
    return CODE_SPAN_RE.sub(" ", text)


def used_terms(terms: dict[str, Term], texts: list[str]) -> list[Term]:
    """Terms found in prose, plus terms quoted whole as code (a tool such as `hw_server`): the reader
    still needs the definition, while identifiers that merely contain a term do not count."""
    blob = "\n".join(prose(t) for t in texts)
    spans = {m.group(0)[1:-1].strip().lower() for t in texts for m in CODE_SPAN_RE.finditer(t)}
    def quoted(t: Term) -> bool:
        return any(n.lower() in spans for n in [t.term, *t.aliases])
    return sorted((t for t in terms.values() if t.pattern.search(blob) or quoted(t)), key=lambda t: t.term.lower())


def avoid_hits(terms: dict[str, Term], text: str):
    """(term, phrase, level) for every discouraged translation found in prose."""
    p = prose(text)
    for t in terms.values():
        hits = [ph for ph in t.avoid if re.search(rf"(?<![\w]){re.escape(ph)}(?![\w])", p, re.IGNORECASE)]
        for phrase in hits:            # report "xả L2" once, not also "xả"
            if not any(phrase != o and phrase.lower() in o.lower() for o in hits):
                yield t, phrase, t.avoid_level
