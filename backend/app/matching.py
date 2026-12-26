"""Deterministic candidate matching; suggestions are never facts or automatic merges."""
import re
from dataclasses import dataclass
from .domain import Report

MIN_SUGGESTION_SCORE = 0.20

STOP_WORDS = {"the", "and", "near", "with", "from", "this", "that", "there", "have", "has", "was", "were", "for", "not", "are", "into", "nearby"}


def tokens(text: str) -> set[str]:
    return {word for word in re.findall(r"[a-z0-9]+", text.lower()) if len(word) > 2 and word not in STOP_WORDS}


@dataclass(frozen=True)
class MatchSuggestion:
    report_id: str
    score: float
    reasons: tuple[str, ...]


def suggest_related(source: Report, candidates: list[Report], limit: int = 5) -> list[MatchSuggestion]:
    """Return lexical candidates with human-readable reasons, not causal claims."""
    source_terms = tokens(f"{source.title} {source.description}")
    suggestions = []
    for candidate in candidates:
        if candidate.id == source.id:
            continue
        candidate_terms = tokens(f"{candidate.title} {candidate.description}")
        shared = source_terms & candidate_terms
        union = source_terms | candidate_terms
        jaccard = len(shared) / len(union) if union else 0.0
        same_place = source.location_label.strip().casefold() == candidate.location_label.strip().casefold()
        same_category = source.category.strip().casefold() == candidate.category.strip().casefold()
        score = min(1.0, jaccard * 0.85 + (0.05 if same_place else 0) + (0.05 if same_category else 0))
        reasons = []
        if shared:
            reasons.append("Shared terms: " + ", ".join(sorted(shared)))
        if same_place:
            reasons.append("Same reported location")
        if same_category:
            reasons.append("Same category")
        if score >= MIN_SUGGESTION_SCORE:
            suggestions.append(MatchSuggestion(str(candidate.id), round(score, 3), tuple(reasons)))
    return sorted(suggestions, key=lambda item: (-item.score, item.report_id))[:limit]
