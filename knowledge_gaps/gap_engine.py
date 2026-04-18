"""Gap detection + question generation + prioritization.

Generalized from Gnosia's engine/thinking.py for use on any markdown vault.
The algorithmic moat (concept canonicalization, fuzzy bidirectional matching,
sortition sampling) is preserved; Gnosia-specific machinery (Prolog synonyms,
brain regions, KN-* prefix, autobiographical weighting) is removed.
"""
from __future__ import annotations

import csv
import math
import random
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path


_NORMALIZE_PREFIXES = [
    'what is ', 'what are ', 'what is a ', 'what is an ',
    'what is the ', 'how to ', 'how the ', 'how does ',
    'the ', 'a ', 'an ',
]


@dataclass
class Gap:
    concept: str
    referenced_in: int
    priority_score: float = 0.0
    factors: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "concept": self.concept,
            "referenced_in": self.referenced_in,
            "priority_score": self.priority_score,
            "factors": self.factors,
        }


@dataclass
class VaultIndex:
    normalized_titles: list[str]
    concept_counts: Counter
    # "bucket" = top-level directory under vault_path. Used instead of Gnosia's
    # brain regions — tells us how topically-distributed a concept is.
    bucket_concepts: dict[str, set[str]]


def normalize_concept(text: str) -> str:
    """Canonicalize a concept: lowercase, strip prefixes, drop parentheticals."""
    t = text.lower().strip()
    for prefix in _NORMALIZE_PREFIXES:
        if t.startswith(prefix):
            t = t[len(prefix):]
            break
    t = re.sub(r'\s*\([^)]*\)\s*$', '', t).strip()
    t = re.sub(r'\s+', ' ', t)
    return t


def concept_matches_title(concept_norm: str, title_norm: str) -> bool:
    """Bidirectional fuzzy matching: exact, 70% substring, or 80% word overlap."""
    if concept_norm == title_norm:
        return True
    if concept_norm in title_norm and len(concept_norm) >= len(title_norm) * 0.7:
        return True
    if title_norm in concept_norm and len(title_norm) >= len(concept_norm) * 0.7:
        return True
    c_words = set(concept_norm.split())
    t_words = set(title_norm.split())
    if not c_words or not t_words:
        return False
    overlap = len(c_words & t_words)
    larger = max(len(c_words), len(t_words))
    return larger > 0 and overlap / larger >= 0.8


def load_vault_index(vault_path: Path) -> VaultIndex:
    """Scan a markdown vault and build the concept index.

    For each .md file we collect:
      * The filename stem (as a known title)
      * A frontmatter `title:` field if present
      * All bold text (`**text**`) as candidate concepts
      * Wikilink targets (`[[target]]`) as known titles (Obsidian-friendly)
    """
    vault_path = Path(vault_path).expanduser().resolve()
    known_titles: set[str] = set()
    concept_counts: Counter = Counter()
    bucket_concepts: dict[str, set[str]] = defaultdict(set)

    title_re = re.compile(r'^title:\s*"?(.+?)"?\s*$', re.MULTILINE)
    bold_re = re.compile(r'\*\*(.+?)\*\*')
    wikilink_re = re.compile(r'\[\[([^\]|]+?)(?:\|[^\]]*)?\]\]')

    for f in vault_path.rglob("*.md"):
        # Filename stem is a known title.
        known_titles.add(normalize_concept(f.stem))

        # Determine the top-level bucket (first subdirectory under vault_path).
        try:
            rel = f.relative_to(vault_path)
            bucket = rel.parts[0] if len(rel.parts) > 1 else "_root_"
        except ValueError:
            bucket = "_root_"

        try:
            content = f.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue

        # Frontmatter title.
        m = title_re.search(content)
        if m:
            known_titles.add(normalize_concept(m.group(1)))

        # Bold text = candidate concepts. Reject labels: `**branch:**` is a
        # metadata label, not a concept. Labels have ':' INSIDE the bold
        # asterisks (captured with trailing colon); real concepts don't.
        for bold in bold_re.findall(content):
            raw = bold.strip()
            if not raw:
                continue
            # Reject label-style: ends with : ; , . ! ? or contains colon.
            if raw[-1] in ":;,.!?" or ":" in raw:
                continue
            concept = raw.lower()
            concept_counts[concept] += 1
            bucket_concepts[bucket].add(concept)

        # Wikilinks resolve to note titles — they're KNOWN targets.
        for link in wikilink_re.findall(content):
            known_titles.add(normalize_concept(link))

    normalized_titles = sorted(set(known_titles))
    return VaultIndex(
        normalized_titles=normalized_titles,
        concept_counts=concept_counts,
        bucket_concepts=dict(bucket_concepts),
    )


def detect_gaps(
    vault_path: Path | str,
    min_references: int = 2,
    min_concept_length: int = 4,
) -> list[Gap]:
    """Find concepts referenced in >= min_references notes without a matching title.

    Returns a list of Gap objects (unranked — call prioritize_gaps to rank).
    """
    from .noise_filter import NOISE_CONCEPTS, is_valid_concept

    index = load_vault_index(Path(vault_path))

    gaps: list[Gap] = []
    for concept, count in index.concept_counts.most_common():
        if len(concept) < min_concept_length or count < min_references:
            continue
        if concept.lower() in NOISE_CONCEPTS:
            continue
        if not is_valid_concept(concept):
            continue

        concept_norm = normalize_concept(concept)

        has_note = any(
            concept_matches_title(concept_norm, t)
            for t in index.normalized_titles
        )
        if has_note:
            continue

        gaps.append(Gap(concept=concept, referenced_in=count))

    return gaps


def prioritize_gaps(gaps: list[Gap], vault_path: Path | str) -> list[Gap]:
    """Rank gaps by priority_score = freq × diversity × novelty.

    * frequency: log-scaled reference count (avoids domination by common terms)
    * diversity: how many top-level vault buckets reference the concept
    * novelty:   inverse of how much overlap with known concept names

    Returns the SAME list with priority_score and factors filled in, sorted
    descending by score.
    """
    index = load_vault_index(Path(vault_path))

    for g in gaps:
        freq_score = math.log(1 + g.referenced_in) * 2.0

        buckets_with = sum(
            1 for concepts in index.bucket_concepts.values()
            if g.concept in concepts
        )
        diversity_score = buckets_with * 1.5

        known_overlap = sum(
            1 for kc in index.concept_counts
            if g.concept in kc or kc in g.concept
        )
        novelty_score = max(0.0, 3.0 - known_overlap * 0.5)

        g.priority_score = round(freq_score + diversity_score + novelty_score, 2)
        g.factors = {
            "frequency": round(freq_score, 2),
            "diversity": round(diversity_score, 2),
            "novelty": round(novelty_score, 2),
            "buckets": buckets_with,
        }

    gaps.sort(key=lambda g: -g.priority_score)
    return gaps


def generate_questions(gaps: list[Gap]) -> list[dict]:
    """Turn ranked gaps into definitional research questions."""
    out = []
    for g in gaps:
        out.append({
            "question": f"What is {g.concept}?",
            "concept": g.concept,
            "referenced_in": g.referenced_in,
            "priority_score": g.priority_score,
            "factors": g.factors,
        })
    return out


def sortition_sample(gaps: list[Gap], n: int = 3, seed: int | None = None) -> list[Gap]:
    """Pick n random gaps from the LOW-priority half (below-median score).

    Motivation: the default priority-ranked path always surfaces what's already
    central to the graph — the rich get richer. Sortition deliberately breaks
    this by uniform-sampling the long tail, exposing the user to topics they'd
    never have prioritized on their own. Direct analog of lottocracy in
    political theory, applied here at the cognitive layer.
    """
    if not gaps:
        return []

    ranked = list(gaps)
    ranked.sort(key=lambda g: -g.priority_score)

    midpoint = len(ranked) // 2
    long_tail = ranked[midpoint:]
    if not long_tail:
        return []

    rng = random.Random(seed) if seed is not None else random
    k = min(n, len(long_tail))
    return rng.sample(long_tail, k)


def export_review_csv(gaps: list[Gap], output_csv: str, limit: int = 50) -> int:
    """Write top-`limit` gaps to a CSV (Anki-compatible format). Returns row count."""
    out_path = Path(output_csv).expanduser().resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    top = gaps[:limit]
    with out_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["front", "back", "tags"])
        for g in top:
            front = f"What is {g.concept}?"
            back = (
                f"(gap: no dedicated note yet)\n"
                f"referenced in {g.referenced_in} notes, "
                f"priority {g.priority_score}"
            )
            writer.writerow([front, back, "knowledge-gap"])

    return len(top)
