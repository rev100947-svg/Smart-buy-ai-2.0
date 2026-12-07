from collections import Counter
from typing import Any, Dict, List

from app.ai.math_utils import mean, pairwise_max_tfidf_duplicates
from app.models.models import Review


class ReviewAnalysisService:
    """NLP & statistical Review Trust Intelligence engine."""

    MODEL_VERSION = "nlp-tfidf-trust-v1.0"
    GENERIC_PHRASES = {"nice product", "good product", "best product", "value for money", "awesome", "very good", "superb"}

    def analyze(self, reviews: List[Review]) -> Dict[str, Any]:
        sample_size = len(reviews)
        if sample_size == 0:
            return {
                "trust_score": 50.0,
                "sample_size": 0,
                "positive_summary": [],
                "negative_summary": [],
                "common_complaints": [],
                "suspicious_indicators": ["No reviews available to analyze."],
                "reliability_indicators": [],
                "limitations_note": "Automated review analysis has no sample data for this product.",
                "model_version": self.MODEL_VERSION,
            }

        ratings = [r.rating for r in reviews]
        verified_ratio = sum(1 for r in reviews if r.verified_purchase) / sample_size

        # 1. Near-duplicate review text detection via TF-IDF cosine similarity
        texts = [f"{r.title} {r.body}".strip() for r in reviews]
        dup_pairs = pairwise_max_tfidf_duplicates(texts, threshold=0.82)

        # 2. Rating distribution polarization (lots of 5s and 1s, few 3s/4s)
        five_star_ratio = sum(1 for rt in ratings if rt >= 4.5) / sample_size
        one_star_ratio = sum(1 for rt in ratings if rt <= 1.5) / sample_size
        mid_ratio = sum(1 for rt in ratings if 1.5 < rt < 4.5) / sample_size

        # 3. Review burst detection (same calendar date cluster)
        date_counts = Counter(r.reviewed_at.date() for r in reviews if r.reviewed_at)
        max_day_share = (max(date_counts.values()) / sample_size) if date_counts else 0.0

        # 4. Generic / short language ratio
        generic_count = sum(
            1 for r in reviews if len(r.body.split()) < 6 or r.body.lower().strip(" .!") in self.GENERIC_PHRASES
        )
        generic_ratio = generic_count / sample_size

        trust = 88.0
        suspicious_indicators: List[str] = []
        reliability_indicators: List[str] = []

        if dup_pairs > 0:
            trust -= min(25.0, dup_pairs * 8.0)
            suspicious_indicators.append(f"Detected {dup_pairs} near-duplicate review text pair(s).")

        if max_day_share > 0.45 and sample_size >= 5:
            trust -= 15.0
            suspicious_indicators.append(f"Review burst: {int(max_day_share * 100)}% of sampled reviews were posted on a single day.")

        if generic_ratio > 0.35:
            trust -= 12.0
            suspicious_indicators.append(f"{int(generic_ratio * 100)}% of reviews use very short or generic phrasing.")

        if verified_ratio < 0.65:
            trust -= 12.0
            suspicious_indicators.append(f"Only {int(verified_ratio * 100)}% of sampled reviews are marked as verified purchases.")
        else:
            reliability_indicators.append(f"{int(verified_ratio * 100)}% of analyzed reviews are verified purchases.")

        if five_star_ratio > 0.75 and one_star_ratio > 0.15 and mid_ratio < 0.10:
            trust -= 10.0
            suspicious_indicators.append("Polarized rating distribution (high 5-star & 1-star spikes with few moderate ratings).")

        avg_rating = mean(ratings)
        reliability_indicators.append(f"Average rating across {sample_size} reviews: {avg_rating:.2f}/5.0.")

        # Extract positive & negative summaries
        pos_reviews = [r for r in reviews if r.rating >= 4.0]
        neg_reviews = [r for r in reviews if r.rating <= 2.5]

        positive_summary = [f"{r.title}: {r.body[:120]}..." if len(r.body) > 120 else f"{r.title}: {r.body}" for r in pos_reviews[:3]]
        negative_summary = [f"{r.title}: {r.body[:120]}..." if len(r.body) > 120 else f"{r.title}: {r.body}" for r in neg_reviews[:3]]

        complaint_keywords = {
            "heating": ["heat", "heating", "thermal", "warm", "hot"],
            "battery_drain": ["battery", "drain", "backup", "discharge"],
            "build_or_hinge": ["hinge", "plastic", "flex", "build", "creak"],
            "display_or_glare": ["brightness", "glare", "bleed", "screen"],
            "service_delay": ["service", "support", "warranty", "replacement"],
        }
        common_complaints = []
        neg_blob = " ".join(r.body.lower() for r in neg_reviews + [r for r in reviews if r.rating <= 3.0])
        for label, kws in complaint_keywords.items():
            hits = sum(neg_blob.count(k) for k in kws)
            if hits > 0:
                common_complaints.append({"issue": label.replace("_", " ").title(), "mentions": hits})
        common_complaints.sort(key=lambda x: x["mentions"], reverse=True)

        return {
            "trust_score": round(max(10.0, min(98.0, trust)), 1),
            "sample_size": sample_size,
            "average_rating": round(avg_rating, 2),
            "verified_purchase_pct": round(verified_ratio * 100, 1),
            "positive_summary": positive_summary,
            "negative_summary": negative_summary,
            "common_complaints": common_complaints[:5],
            "suspicious_indicators": suspicious_indicators,
            "reliability_indicators": reliability_indicators,
            "limitations_note": (
                "Automated NLP analysis detects statistical anomalies and text similarity patterns; "
                "it cannot prove with certainty that an individual review is fake based solely on writing style."
            ),
            "model_version": self.MODEL_VERSION,
        }
