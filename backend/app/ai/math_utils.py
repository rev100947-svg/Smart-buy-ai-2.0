from collections import Counter
import math
import re
from typing import Dict, List, Sequence

STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "has", "he",
    "in", "is", "it", "its", "of", "on", "that", "the", "to", "was", "were", "will", "with",
}


def tokenize(text: str) -> List[str]:
    words = [w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOP_WORDS and len(w) > 1]
    bigrams = [f"{words[i]}_{words[i + 1]}" for i in range(len(words) - 1)]
    return words + bigrams


def tfidf_cosine_scores(docs: List[str], query: str) -> List[float]:
    all_texts = docs + [query]
    tokenized = [tokenize(t) for t in all_texts]
    n_docs = len(all_texts)

    df: Counter[str] = Counter()
    for toks in tokenized:
        for term in set(toks):
            df[term] += 1

    def build_vec(toks: List[str]) -> Dict[str, float]:
        tf = Counter(toks)
        total = max(1, len(toks))
        vec: Dict[str, float] = {}
        for term, cnt in tf.items():
            idf = math.log((1 + n_docs) / (1 + df[term])) + 1.0
            vec[term] = (cnt / total) * idf
        norm = math.sqrt(sum(v * v for v in vec.values())) or 1.0
        return {k: v / norm for k, v in vec.items()}

    vecs = [build_vec(toks) for toks in tokenized]
    q_vec = vecs[-1]
    scores: List[float] = []
    for d_vec in vecs[:-1]:
        dot = sum(val * q_vec.get(term, 0.0) for term, val in d_vec.items())
        scores.append(dot)
    return scores


def pairwise_max_tfidf_duplicates(texts: List[str], threshold: float = 0.82) -> int:
    if len(texts) < 2:
        return 0
    tokenized = [tokenize(t) for t in texts]
    n_docs = len(texts)
    df: Counter[str] = Counter()
    for toks in tokenized:
        for term in set(toks):
            df[term] += 1

    vecs: List[Dict[str, float]] = []
    for toks in tokenized:
        tf = Counter(toks)
        total = max(1, len(toks))
        vec = {term: (cnt / total) * (math.log((1 + n_docs) / (1 + df[term])) + 1.0) for term, cnt in tf.items()}
        norm = math.sqrt(sum(v * v for v in vec.values())) or 1.0
        vecs.append({k: v / norm for k, v in vec.items()})

    dups = 0
    for i in range(n_docs):
        for j in range(i + 1, n_docs):
            sim = sum(val * vecs[j].get(term, 0.0) for term, val in vecs[i].items())
            if sim > threshold:
                dups += 1
    return dups


def mean(vals: Sequence[float]) -> float:
    return sum(vals) / len(vals) if vals else 0.0


def std(vals: Sequence[float]) -> float:
    if not vals:
        return 0.0
    m = mean(vals)
    return math.sqrt(sum((x - m) ** 2 for x in vals) / len(vals))


def fit_ridge_2d(X: List[List[float]], y: List[float], alpha: float = 10.0) -> tuple[float, List[float]]:
    """Closed-form Ridge regression with intercept for 2 features."""
    n = len(X)
    if n == 0:
        return 0.0, [0.0, 0.0]
    mx0 = mean([row[0] for row in X])
    mx1 = mean([row[1] for row in X])
    my = mean(y)

    s00 = alpha + sum((row[0] - mx0) ** 2 for row in X)
    s11 = alpha + sum((row[1] - mx1) ** 2 for row in X)
    s01 = sum((row[0] - mx0) * (row[1] - mx1) for row in X)
    sy0 = sum((row[0] - mx0) * (yi - my) for row, yi in zip(X, y))
    sy1 = sum((row[1] - mx1) * (yi - my) for row, yi in zip(X, y))

    det = s00 * s11 - s01 * s01
    if abs(det) < 1e-12:
        return my, [0.0, 0.0]
    w0 = (s11 * sy0 - s01 * sy1) / det
    w1 = (-s01 * sy0 + s00 * sy1) / det
    intercept = my - w0 * mx0 - w1 * mx1
    return intercept, [w0, w1]
