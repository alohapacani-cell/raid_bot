"""In-memory search index for 1000+ bosses — O(1) alias/id, fast partial name."""

from __future__ import annotations

import bisect
import re
from dataclasses import dataclass, field
from typing import Any

_TOKEN_RE = re.compile(r"[a-z0-9]+", re.I)


def _norm(text: str) -> str:
    return text.strip().lower()


def _tokens(text: str) -> list[str]:
    return _TOKEN_RE.findall(text.lower())


@dataclass
class SearchHit:
    boss_id: str
    score: float
    match_type: str


@dataclass
class BossIndex:
    """Built once per cache load; all lookups are in-memory."""

    bosses: dict[str, dict[str, Any]] = field(default_factory=dict)
    enabled_ids: list[str] = field(default_factory=list)

    _alias: dict[str, str] = field(default_factory=dict, repr=False)
    _name_exact: dict[str, str] = field(default_factory=dict, repr=False)
    _prefix_sorted: list[tuple[str, str]] = field(default_factory=list, repr=False)
    _token_index: dict[str, set[str]] = field(default_factory=dict, repr=False)
    _by_category: dict[str, set[str]] = field(default_factory=dict, repr=False)

    @classmethod
    def build(cls, bosses: dict[str, dict[str, Any]]) -> BossIndex:
        idx = cls()
        idx.bosses = bosses
        prefix_entries: list[tuple[str, str]] = []
        token_index: dict[str, set[str]] = {}
        by_category: dict[str, set[str]] = {}

        for boss_id, info in bosses.items():
            if not info.get("enabled", True):
                continue
            bid = str(boss_id)
            idx.enabled_ids.append(bid)

            cat = str(info.get("category", "field")).lower()
            by_category.setdefault(cat, set()).add(bid)

            name = info.get("name", "")
            name_l = _norm(name)
            idx._name_exact[name_l] = bid
            prefix_entries.append((name_l, bid))
            prefix_entries.append((_norm(bid), bid))

            for tok in _tokens(name):
                token_index.setdefault(tok, set()).add(bid)
            for alias in info.get("aliases") or []:
                al = _norm(str(alias))
                if not al:
                    continue
                idx._alias[al] = bid
                prefix_entries.append((al, bid))
                for tok in _tokens(al):
                    token_index.setdefault(tok, set()).add(bid)

        prefix_entries.sort(key=lambda x: x[0])
        idx._prefix_sorted = prefix_entries
        idx._token_index = token_index
        idx._by_category = by_category
        return idx

    def get(self, boss_id: str) -> dict[str, Any] | None:
        return self.bosses.get(str(boss_id))

    def ids_by_category(self, category: str | None) -> set[str]:
        if not category:
            return set(self.enabled_ids)
        return set(self._by_category.get(category.lower(), set()))

    def resolve_exact(self, query: str) -> str | None:
        """Exact id / alias / name — safe for /track."""
        q = _norm(query)
        if not q:
            return None
        if q in self.bosses:
            return q
        if q in self._alias:
            return self._alias[q]
        return self._name_exact.get(q)

    def search_prefix(self, query: str, limit: int = 15, category: str | None = None) -> list[str]:
        q = _norm(query)
        if not q:
            return []
        allowed = self.ids_by_category(category)
        keys = self._prefix_sorted
        lo = bisect.bisect_left(keys, (q, ""))
        seen: set[str] = set()
        result: list[str] = []
        i = lo
        while i < len(keys) and keys[i][0].startswith(q) and len(result) < limit:
            bid = keys[i][1]
            if bid in allowed and bid not in seen:
                seen.add(bid)
                result.append(bid)
            i += 1
        return result

    def search_partial(
        self,
        query: str,
        limit: int = 15,
        category: str | None = None,
    ) -> list[SearchHit]:
        """
        Ranked search: exact > prefix > token overlap.
        Suitable for /find and autocomplete at 1000+ scale.
        """
        q = _norm(query)
        if not q:
            return []
        allowed = self.ids_by_category(category)
        hits: dict[str, SearchHit] = {}

        def add(bid: str, score: float, match_type: str) -> None:
            if bid not in allowed:
                return
            prev = hits.get(bid)
            if prev is None or score > prev.score:
                hits[bid] = SearchHit(bid, score, match_type)

        exact = self.resolve_exact(query)
        if exact:
            add(exact, 100.0, "exact")

        for bid in self.search_prefix(q, limit=limit * 2, category=category):
            add(bid, 80.0 - len(q) * 0.01, "prefix")

        q_tokens = _tokens(q)
        if q_tokens:
            sets = [self._token_index.get(t, set()) for t in q_tokens]
            if sets:
                intersection = set.intersection(*sets) if len(sets) > 1 else sets[0]
                for bid in intersection:
                    add(bid, 60.0 + len(q_tokens), "token_all")
                union: set[str] = set()
                for s in sets:
                    union |= s
                for bid in union - (intersection or set()):
                    overlap = sum(1 for t in q_tokens if bid in self._token_index.get(t, set()))
                    add(bid, 40.0 + overlap * 5, "token_part")

        ranked = sorted(hits.values(), key=lambda h: (-h.score, h.boss_id))
        return ranked[:limit]

    def search_ids(self, query: str, limit: int = 15, category: str | None = None) -> list[str]:
        return [h.boss_id for h in self.search_partial(query, limit, category)]

    def stats(self) -> dict[str, Any]:
        cats = {k: len(v) for k, v in self._by_category.items()}
        return {
            "total": len(self.bosses),
            "enabled": len(self.enabled_ids),
            "aliases": len(self._alias),
            "prefix_keys": len(self._prefix_sorted),
            "token_keys": len(self._token_index),
            "categories": cats,
        }
