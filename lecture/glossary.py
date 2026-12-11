"""Domain glossary for Vietnamese ASR hotwords and safe phrase corrections."""

from __future__ import annotations

import re
import unicodedata
from pathlib import Path
from typing import Any

import yaml

GLOSSARY_PATH = Path(__file__).resolve().parents[1] / "assets" / "branding" / "ban-hoc-tap-httt" / "glossary.yaml"


def normalise_tokens(text: str) -> list[str]:
    text = unicodedata.normalize("NFD", str(text).lower().replace("đ", "d"))
    text = "".join(char for char in text if not unicodedata.combining(char))
    return re.findall(r"[a-z0-9]+", text)


def load_glossary(path: Path = GLOSSARY_PATH) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    entries = []
    for row in data.get("terms", []):
        canonical = str(row.get("canonical", "")).strip()
        if not canonical:
            continue
        aliases = [str(value).strip() for value in row.get("aliases", []) if str(value).strip()]
        entries.append({"canonical": canonical, "aliases": aliases})
    return entries


def glossary_hotwords(user_terms: str = "", script_text: str = "", path: Path = GLOSSARY_PATH) -> str:
    """Build a restrained hotword hint list from user terms and terms present in the script."""
    selected = [value.strip() for value in re.split(r"[,;\n]+", user_terms) if value.strip()]
    script_tokens = normalise_tokens(script_text)

    def contains_phrase(phrase: list[str]) -> bool:
        if not phrase or len(phrase) > len(script_tokens):
            return False
        return any(script_tokens[index:index + len(phrase)] == phrase
                   for index in range(len(script_tokens) - len(phrase) + 1))

    for entry in load_glossary(path):
        canonical = entry["canonical"]
        if contains_phrase(normalise_tokens(canonical)):
            selected.append(canonical)
    # Whisper expects a string, not an unbounded dump of the full glossary.
    unique = list(dict.fromkeys(selected))
    return ", ".join(unique)[:500]


def apply_glossary(words: list[dict[str, Any]], path: Path = GLOSSARY_PATH) -> list[dict[str, Any]]:
    """Apply only explicit alias-to-canonical matches, retaining a joined time span.

    A canonical phrase replaces the matched word sequence as one timestamped unit.
    No fuzzy matching is used: uncertain ASR output remains visible for human review.
    """
    result = [dict(word) for word in words]
    entries = []
    for entry in load_glossary(path):
        canonical = entry["canonical"]
        for alias in [canonical, *entry["aliases"]]:
            tokens = normalise_tokens(alias)
            if tokens:
                entries.append((len(tokens), tokens, canonical))
    entries.sort(key=lambda row: row[0], reverse=True)

    index = 0
    while index < len(result):
        matched = None
        for token_count, target_tokens, canonical in entries:
            collected: list[str] = []
            for end in range(index, min(len(result), index + token_count + 2)):
                collected.extend(normalise_tokens(result[end].get("w", "")))
                if len(collected) >= token_count:
                    if collected == target_tokens:
                        matched = (end, canonical)
                    break
                if collected != target_tokens[: len(collected)]:
                    break
            if matched:
                break
        if not matched:
            index += 1
            continue

        end, canonical = matched
        first, last = result[index], result[end]
        prefix = re.match(r"^\s*", str(first.get("w", ""))).group(0)
        suffix_match = re.search(r"[.,!?;:]+[\"'’”)]*$", str(last.get("w", "")))
        suffix = suffix_match.group(0) if suffix_match else ""
        merged = {
            **first,
            "w": prefix + canonical + suffix,
            "e": last.get("e", first.get("e")),
            "p": min(float(item.get("p", 1.0)) for item in result[index : end + 1]),
        }
        result[index : end + 1] = [merged]
        index += 1
    return result
