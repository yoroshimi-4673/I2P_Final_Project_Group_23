"""Display translations. Game identifiers and saved state remain language independent."""
import json
import re
from functools import lru_cache
from pathlib import Path
from string import Formatter

CATALOG_PATH = Path(__file__).resolve().parent / "data" / "locales" / "en.json"
LANGUAGES = ("zh-TW", "en")
_language = "zh-TW"
_han = re.compile("[一-鿿]")


@lru_cache(maxsize=1)
def _english_resources():
    catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    templates = json.loads(CATALOG_PATH.with_name("en_dynamic.json").read_text(encoding="utf-8"))
    rules = []
    for source, target in templates.items():
        if "{" not in source:
            catalog.setdefault(source, target)
            continue
        parts = []
        for literal, field, _, _ in Formatter().parse(source):
            parts.append(re.escape(literal))
            if field:
                if field == "doors":
                    value = r"T[+-]\d(?:、T[+-]\d)*"
                elif field in ("name", "label", "value", "room", "route"):
                    value = r".+?"
                else:
                    value = r"[0-9.]+"
                parts.append(f"(?P<{field}>{value})")
        rules.append((re.compile("".join(parts)), target))
    return catalog, rules


def set_language(language):
    global _language
    _language = language if language in LANGUAGES else "zh-TW"
    translate.cache_clear()


def get_language():
    return _language


@lru_cache(maxsize=8192)
def english(text):
    """Resolve complete labels without translating fragments of unrelated words."""
    if not _han.search(text):
        return text
    catalog, rules = _english_resources()
    if text in catalog:
        return catalog[text]
    if "\n" in text:
        return "\n".join(english(line) for line in text.split("\n"))
    # The corridor terminal joins status sentences according to unlocked doors.
    if text.count("。") > 1 and text.endswith("。"):
        sentences = [part + "。" for part in text[:-1].split("。")]
        translated = [english(sentence) for sentence in sentences]
        if all(not _han.search(sentence) for sentence in translated):
            return " ".join(translated)
    for pattern, target in rules:
        if match := pattern.fullmatch(text):
            return target.format(**{k: v.replace("、", ", ") if k == "doors" else english(v) for k, v in match.groupdict().items()})
    return text


@lru_cache(maxsize=8192)
def translate(text):
    return english(text) if _language == "en" and isinstance(text, str) else text


class LocalizedFont:
    def __init__(self, font):
        self.font = font

    def render(self, text, *args, **kwargs):
        return self.font.render(translate(text), *args, **kwargs)

    def size(self, text):
        return self.font.size(translate(text))

    def __getattr__(self, name):
        return getattr(self.font, name)


def localized_font(*args, **kwargs):
    import pygame
    return LocalizedFont(pygame.font.SysFont(*args, **kwargs))
