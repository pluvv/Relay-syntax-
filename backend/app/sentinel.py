"""SENTINEL v0: explainable investigation leads, never automated causal conclusions.

This first version deliberately uses deterministic signals. It is a transparent
baseline that can be benchmarked before any model-assisted reasoning is added.
"""
from dataclasses import asdict, dataclass
from .domain import Report
from .matching import tokens


@dataclass(frozen=True)
class InvestigationLead:
    report_id: str
    title: str
    score: float
    evidence: list[str]
    interpretation: str
    limitations: list[str]


def investigate(source: Report, reports: list[Report], limit: int = 5) -> dict:
    leads: list[InvestigationLead] = []
    source_terms = tokens(f"{source.title} {source.description}")
    for candidate in reports:
        if candidate.id == source.id:
            continue
        candidate_terms = tokens(f"{candidate.title} {candidate.description}")
        shared_terms = sorted(source_terms & candidate_terms)
        same_location = source.location_label.strip().casefold() == candidate.location_label.strip().casefold()
        same_category = source.category.strip().casefold() == candidate.category.strip().casefold()
        age_gap = abs((source.created_at - candidate.created_at).total_seconds())
        near_in_time = age_gap <= 7 * 24 * 60 * 60
        # Time proximity is supporting context only; it must not create a lead by itself.
        if not (same_location or same_category or shared_terms):
            continue
        evidence: list[str] = []
        score = 0.0
        if same_location:
            evidence.append("Both reports name the same location.")
            score += 0.35
        if same_category:
            evidence.append("Both reports use the same category.")
            score += 0.15
        if shared_terms:
            evidence.append("Shared descriptive terms: " + ", ".join(shared_terms[:8]) + ".")
            score += min(0.35, 0.07 * len(shared_terms))
        if near_in_time:
            evidence.append("Reports were submitted within seven days of one another.")
            score += 0.15
        if not evidence:
            continue
        limitations = [
            "Text, category, place labels, and timestamps are reporter-supplied metadata.",
            "Similarity does not establish a common cause or confirm either report.",
            "A coordinator must inspect the original reports and gather independent evidence.",
        ]
        leads.append(InvestigationLead(
            report_id=str(candidate.id),
            title=candidate.title,
            score=round(min(score, 0.95), 2),
            evidence=evidence,
            interpretation="Potential relationship worth human review." if score >= 0.35 else "Weak contextual overlap; review only if operationally relevant.",
            limitations=limitations,
        ))
    leads.sort(key=lambda item: (-item.score, item.report_id))
    selected = leads[:limit]
    return {
        "engine": "SENTINEL-rules-v0",
        "source_report_id": str(source.id),
        "summary": f"{len(selected)} potential lead(s) surfaced for human review.",
        "notice": "These are investigative leads, not verified relationships, root causes, or proof.",
        "leads": [asdict(item) for item in selected],
        "method": {
            "signals": ["same reported location", "same category", "shared descriptive terms", "submission within seven days"],
            "weights": {"same_location": 0.35, "same_category": 0.15, "shared_terms": 0.07, "near_in_time": 0.15},
            "score_is_probability": False,
        },
    }
