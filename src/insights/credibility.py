"""
Source credibility scoring for Reddit posts and PubMed articles.
Scores range from 0-100.
"""

from dataclasses import dataclass
from typing import List

# High-impact medical journal keywords
HIGH_IMPACT_JOURNALS = [
    "new england journal", "lancet", "jama", "nature", "science",
    "british medical journal", "bmj", "annals of internal medicine",
    "journal of clinical endocrinology", "endocrinology", "fertility",
    "clinical endocrinology", "human reproduction"
]


@dataclass
class CredibilityScore:
    source_id: str
    source_type: str        # "pubmed" or "reddit"
    score: float            # 0-100
    label: str              # "High", "Medium", "Low"
    reasons: List[str]


def score_pubmed(article) -> CredibilityScore:
    """
    Score a PubMed article.
    Base: 70 (peer-reviewed by default)
    +15 if published in a high-impact journal
    +15 if abstract is detailed (>300 chars)
    """
    score = 70.0
    reasons = ["Peer-reviewed medical literature"]

    journal_lower = article.journal.lower()
    if any(j in journal_lower for j in HIGH_IMPACT_JOURNALS):
        score += 15
        reasons.append(f"High-impact journal: {article.journal}")

    if len(article.content) > 300:
        score += 15
        reasons.append("Detailed abstract")

    score = min(score, 100)
    return CredibilityScore(
        source_id=article.id,
        source_type="pubmed",
        score=round(score, 1),
        label=_label(score),
        reasons=reasons
    )


def score_reddit(post) -> CredibilityScore:
    """
    Score a Reddit post.
    Base: 30 (anecdotal/community discussion)
    +20 if post score (upvotes) > 50
    +10 if post score > 10
    +20 if content length > 500 chars (detailed experience)
    +10 if content length > 200 chars
    """
    score = 30.0
    reasons = ["Community/anecdotal discussion"]

    post_score = getattr(post, "score", 0)
    if post_score > 50:
        score += 20
        reasons.append(f"Highly upvoted post (score: {post_score})")
    elif post_score > 10:
        score += 10
        reasons.append(f"Upvoted post (score: {post_score})")

    content_len = len(getattr(post, "content", ""))
    if content_len > 500:
        score += 20
        reasons.append("Detailed personal account")
    elif content_len > 200:
        score += 10
        reasons.append("Moderate detail")

    score = min(score, 100)
    return CredibilityScore(
        source_id=getattr(post, "id", ""),
        source_type="reddit",
        score=round(score, 1),
        label=_label(score),
        reasons=reasons
    )


def _label(score: float) -> str:
    if score >= 70:
        return "High"
    elif score >= 45:
        return "Medium"
    return "Low"


def summarize_credibility(scores: List[CredibilityScore]) -> dict:
    """
    Produce a summary comparing Reddit vs PubMed credibility.
    Returns averages and counts per source type.
    """
    reddit_scores = [s for s in scores if s.source_type == "reddit"]
    pubmed_scores = [s for s in scores if s.source_type == "pubmed"]

    def avg(lst):
        return round(sum(s.score for s in lst) / len(lst), 1) if lst else 0.0

    return {
        "reddit": {
            "count": len(reddit_scores),
            "average_score": avg(reddit_scores),
            "label": _label(avg(reddit_scores)),
            "description": "Patient-reported experiences — useful for real-world side effects and timelines"
        },
        "pubmed": {
            "count": len(pubmed_scores),
            "average_score": avg(pubmed_scores),
            "label": _label(avg(pubmed_scores)),
            "description": "Peer-reviewed clinical literature — higher scientific reliability"
        },
        "recommendation": (
            "PubMed articles provide stronger clinical evidence. "
            "Reddit posts reflect real patient experiences and may capture "
            "side effects not yet documented in literature."
        )
    }
