"""Deterministic, evidence-preserving grouping of article discoveries.

Clusters are candidate stories, not confirmed events. No market impact or
location is inferred from a headline.
"""

from __future__ import annotations

import re
import unicodedata
from datetime import timedelta
from typing import TYPE_CHECKING
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

if TYPE_CHECKING:
    from .intelligence import EventItem


def _story_url(url: str) -> str:
    try:
        parts = urlsplit(url)
    except ValueError:
        return url
    query = [
        (key, value)
        for key, value in parse_qsl(parts.query, keep_blank_values=True)
        if not key.lower().startswith("utm_") and key.lower() not in {"fbclid", "gclid"}
    ]
    return urlunsplit(
        (parts.scheme.lower(), parts.netloc.lower(), parts.path, urlencode(sorted(query)), "")
    )


def _words(title: str) -> tuple[str, ...]:
    return tuple(re.findall(r"[^\W_]+", unicodedata.normalize("NFKC", title).casefold()))


def _same_story(left: EventItem, right: EventItem) -> bool:
    if _story_url(left.source_url) == _story_url(right.source_url):
        return True
    # Discovery times bound grouping when publication times are unavailable.
    left_time = left.published_at or left.observed_at
    right_time = right.published_at or right.observed_at
    if not left_time or not right_time or abs(left_time - right_time) > timedelta(days=2):
        return False
    left_words, right_words = _words(left.title), _words(right.title)
    if not left_words or not right_words:
        return False
    if left_words == right_words:
        return True
    a, b = set(left_words), set(right_words)
    # Different numbers or explicit negation can reverse the meaning of a story.
    numbers_a = {w for w in a if any(c.isdigit() for c in w)}
    numbers_b = {w for w in b if any(c.isdigit() for c in w)}
    if numbers_a != numbers_b:
        return False
    if (a ^ b) & {"not", "no", "never", "denies", "denied"}:
        return False
    return len(a & b) >= 4 and len(a & b) / len(a | b) >= 0.8


def story_groups(items: list[EventItem]) -> list[list[EventItem]]:
    """Group against a stable representative, avoiding transitive headline drift."""
    groups: list[list[EventItem]] = []
    for item in sorted(items, key=lambda entry: entry.id):
        group = next((group for group in groups if _same_story(group[0], item)), None)
        if group is None:
            groups.append([item])
        else:
            group.append(item)
    return groups


# Only explicit mentions of instruments in the reference catalogue are linked.
# A mention is evidence of text appearing in a headline, never of an effect.
ASSET_ALIASES = {
    "TCS": ("Tata Consultancy Services", "TCS"),
    "NIFTY50TRI": ("NIFTY 50 Total Returns Index", "NIFTY 50 TRI"),
    "INDIAVIX": ("India VIX",),
}


def mentioned_assets(title: str) -> list[tuple[str, str]]:
    matches = []
    for asset, aliases in ASSET_ALIASES.items():
        for alias in aliases:
            if re.search(r"(?<!\w)" + re.escape(alias) + r"(?!\w)", title, re.IGNORECASE):
                matches.append((asset, alias))
                break
    return matches
