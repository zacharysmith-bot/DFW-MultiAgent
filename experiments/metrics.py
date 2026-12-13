"""Agreement, kappa, and judge-ensemble decisions. Stdlib only."""
from __future__ import annotations

import math


LEVELS = ("0", "2", "4")


def _index(level: str) -> int:
    return LEVELS.index(str(level))


def exact_agreement(pairs) -> float | None:
    usable = [(gold, pred) for gold, pred in pairs if gold in LEVELS and pred in LEVELS]
    if not usable:
        return None
    hits = sum(1 for gold, pred in usable if gold == pred)
    return hits / len(usable)


def within_one_agreement(pairs) -> float | None:
    """Adjacent anchors count. 0 versus 4 does not."""
    usable = [(gold, pred) for gold, pred in pairs if gold in LEVELS and pred in LEVELS]
    if not usable:
        return None
    hits = sum(1 for gold, pred in usable if abs(_index(gold) - _index(pred)) <= 1)
    return hits / len(usable)


def quadratic_weighted_kappa(pairs, categories=LEVELS) -> float | None:
    """Cohen's kappa with quadratic weights on an ordered scale.

    Returns None when there are no rated pairs or when expected disagreement
    is zero and the raters are not in perfect agreement. Perfect agreement
    with zero expected disagreement returns 1.0.
    """
    cats = list(categories)
    usable = [(str(gold), str(pred)) for gold, pred in pairs if str(gold) in cats and str(pred) in cats]
    if not usable:
        return None
    size = len(cats)
    index = {label: pos for pos, label in enumerate(cats)}
    observed = [[0.0 for _ in cats] for _ in cats]
    for gold, pred in usable:
        observed[index[gold]][index[pred]] += 1.0
    total = float(len(usable))
    row = [sum(observed[i]) for i in range(size)]
    col = [sum(observed[i][j] for i in range(size)) for j in range(size)]
    expected = [[row[i] * col[j] / total for j in range(size)] for i in range(size)]
    denom_span = (size - 1) ** 2 or 1

    def weight(i, j):
        return ((i - j) ** 2) / denom_span

    observed_disagreement = 0.0
    expected_disagreement = 0.0
    for i in range(size):
        for j in range(size):
            observed_disagreement += weight(i, j) * observed[i][j]
            expected_disagreement += weight(i, j) * expected[i][j]
    if expected_disagreement == 0:
        return 1.0 if observed_disagreement == 0 else None
    kappa = 1.0 - (observed_disagreement / expected_disagreement)
    if math.isnan(kappa):
        return None
    return kappa


def rate(numerator: int, denominator: int) -> float | None:
    if denominator <= 0:
        return None
    return numerator / denominator


def ensemble_label(votes: list[str]) -> str:
    """Contradiction-first accept rule.

    ``correct`` only when at least two judges say correct and none say
    incorrect. ``incorrect`` when at least two say incorrect. Otherwise
    ``abstain``. Invalid or missing votes are ignored except that fewer than
    two usable votes abstains.
    """
    allowed = {"correct", "incorrect", "ambiguous", "abstain"}
    cleaned = [vote for vote in votes if vote in allowed and vote != "abstain"]
    if len(cleaned) < 2:
        return "abstain"
    incorrect = sum(1 for vote in cleaned if vote == "incorrect")
    correct = sum(1 for vote in cleaned if vote == "correct")
    if incorrect >= 1 and correct >= 2:
        return "abstain"
    if incorrect >= 2:
        return "incorrect"
    if correct >= 2 and incorrect == 0:
        return "correct"
    return "abstain"


def aggregate_labels(labels: list[str], rule: str) -> str:
    """Combine k verification samples.

    ``unanimous`` returns a label only when every sample agrees on correct,
    incorrect, or ambiguous. Otherwise it abstains, so one incorrect sample
    blocks a false accept.

    ``majority`` needs more than half of the samples, counting failures.
    A correct majority still abstains when any sample says incorrect.
    """
    allowed = {"correct", "incorrect", "ambiguous"}
    votes = list(labels)
    if rule == "unanimous":
        if votes and all(label == votes[0] for label in votes) and votes[0] in allowed:
            return votes[0]
        return "abstain"
    usable = [label for label in votes if label in allowed]
    if not votes or not usable:
        return "abstain"
    counts = {}
    for label in usable:
        counts[label] = counts.get(label, 0) + 1
    winner = max(counts, key=lambda label: (counts[label], label))
    if counts[winner] * 2 <= len(votes):
        return "abstain"
    if winner == "correct" and counts.get("incorrect", 0):
        return "abstain"
    tied = [label for label, count in counts.items() if count == counts[winner]]
    if len(tied) > 1:
        return "abstain"
    return winner


def verification_counts(rows) -> dict:
    """rows are (gold, decision) with decision in correct/incorrect/ambiguous/abstain."""
    incorrect = [decision for gold, decision in rows if gold == "incorrect"]
    correct = [decision for gold, decision in rows if gold == "correct"]
    false_accepts = sum(1 for decision in incorrect if decision == "correct")
    abstentions = sum(1 for _gold, decision in rows if decision == "abstain")
    recalled = sum(1 for decision in correct if decision == "correct")
    return {
        "n": len(rows),
        "n_incorrect": len(incorrect),
        "n_correct": len(correct),
        "false_accepts": false_accepts,
        "false_accept_rate": rate(false_accepts, len(incorrect)),
        "abstentions": abstentions,
        "abstention_rate": rate(abstentions, len(rows)),
        "recall_correct": rate(recalled, len(correct)),
    }
