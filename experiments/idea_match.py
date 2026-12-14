"""Deterministic idea matcher for held-out v2 simulated students.

This is not one of the three scored conditions, and it does not call a model.
The same patterns run for every condition. A comment is on-target when it
states the corrected idea, including a paraphrase. Exact glossary words are
not required.

Remaining bias: a correct idea in a sentence shape that is not listed counts
as a miss. A "not" within a few words before the corrected claim can hide a
good comment. The validation accuracy is coverage of the authored comment
list, not a separate instructor sample.
"""
from __future__ import annotations

import re

_NOT = re.compile(r"\bnot\b")


def normalize(text: str) -> str:
    folded = str(text or "").lower().replace("'", "").replace("'", "")
    folded = folded.replace("%", " percent ")
    folded = re.sub(r"[^a-z0-9.]+", " ", folded)
    return " " + re.sub(r"\s+", " ", folded).strip() + " "


def _unnegated(text: str, pattern: str, lookback: int = 14) -> bool:
    for match in re.finditer(pattern, text):
        prefix = text[max(0, match.start() - lookback):match.start()]
        if _NOT.search(prefix):
            continue
        return True
    return False


def _denied(text: str) -> bool:
    return _unnegated(text, r"\bnot true\b") or _unnegated(text, r"\bit is not the case\b")


def _both(text: str, cause: str, effect: str) -> bool:
    if _denied(text):
        return False
    return _unnegated(text, cause) and _unnegated(text, effect)


def _dcf_direction(text: str) -> bool:
    rate_up = r"\b(?:higher|rais\w*|increas\w*|bigger|larger|goes up|go up)\b"
    value_down = r"\b(?:lower\w*|fall\w*|drop\w*|decreas\w*|shrink\w*|smaller|less|cuts|cut)\b"
    value = r"\b(?:present value|today s value|value today|worth|inflow|cash flow|receipt)\b"
    divide = r"\bdivid\w*\b"
    if _both(text, rate_up, value_down) and (_unnegated(text, value) or _unnegated(text, r"\brate\b|\breturn\b")):
        return True
    return _both(text, divide, r"\b(?:bigger|larger|higher)\b") and _unnegated(text, value_down)


def _dcf_compound(text: str) -> bool:
    divide = r"\bdivid\w*\b|\bdenominator\b|\bbackward\b"
    figure = r"\b181(?:\.82)?\b|\bless than 200\b|\bnot multiply\w*\b|\binstead of multiply\w*\b"
    if _denied(text):
        return False
    if _unnegated(text, divide) and (_unnegated(text, figure) or _unnegated(text, r"\bworth less\b|\bless than the future\b")):
        return True
    return _unnegated(text, r"\bdivid\w*\b") and _unnegated(text, r"\b(?:1\.10|one plus)\b")


def _dcf_subtract(text: str) -> bool:
    if _denied(text):
        return False
    divide = _unnegated(text, r"\bdivis\w*\b|\bdivid\w*\b|\b1\.10\b|\bone plus\b")
    figure = _unnegated(text, r"\b90\.91\b|\babove 90\b|\bnot 90\b|\bis not 90\b")
    return divide and figure


def _wacc_tax(text: str) -> bool:
    if _denied(text):
        return False
    cheaper = r"\b(?:cheaper|cuts|cut|lower\w*|less|reduc\w*)\b"
    cost = r"\b(?:after tax|cost of debt|debt cost|stated 6|6 percent)\b"
    if _both(text, cheaper, cost):
        return True
    return _unnegated(text, r"\b4\.5\b") and _unnegated(text, r"\b(?:debt|after tax|tax)\b")


def _wacc_beta(text: str) -> bool:
    up = r"\b(?:higher|larger|bigger|more|rais\w*|increas\w*)\b"
    cost = r"\b(?:cost|return|premium)\b"
    beta = r"\bbeta\b|\bsystematic risk\b"
    if _denied(text):
        return False
    if _unnegated(text, beta) and _unnegated(text, up) and _unnegated(text, cost):
        # "higher beta lowers the cost" is the mistake: an unnegated "lower" next to cost.
        if _unnegated(text, r"\blower\w*\b") and not _unnegated(text, r"\b(?:rais\w*|increas\w*|more)\b"):
            return False
        if re.search(r"\bhigher beta lowers\b|\blarger beta lowers\b|\bbeta lowers\b", text):
            return False
        return True
    return False


def _wacc_coupon(text: str) -> bool:
    if _denied(text):
        return False
    blend = _unnegated(text, r"\b(?:blend\w*|weighted|half of 10|7 percent|equity cost)\b")
    not_coupon = _unnegated(text, r"\bnot the (?:5 percent )?coupon\b|\bcoupon (?:by itself )?is not\b|\bnot the (?:bond s )?coupon\b|\bis not the 5\b")
    return blend and (not_coupon or _unnegated(text, r"\b7 percent\b"))


def _var_max(text: str) -> bool:
    if _denied(text):
        return False
    if re.search(r"\bimpossible\b", text) and not re.search(r"\bnot impossible\b", text):
        return False
    not_max = _unnegated(text, r"\bnot (?:a |the )?(?:maximum|worst|most|cap)\b|\bquantile\b|\bcutoff\b|\bnot rule out\b")
    can = _unnegated(text, r"\b(?:can still|still occur|can happen|bigger loss|larger loss)\b")
    return not_max or (can and _unnegated(text, r"\bvar\b|\bquantile\b|\btail\b"))


def _var_frequency(text: str) -> bool:
    if _denied(text):
        return False
    five = _unnegated(text, r"\b(?:5 percent|five percent|one day in twenty|rare)\b")
    tail = _unnegated(text, r"\b(?:tail|var|beyond|at least)\b")
    wrong = re.search(r"\b95 percent of days\b", text) and not re.search(r"\bnot 95\b", text)
    if wrong and not five:
        return False
    return five and tail


def _var_cvar(text: str) -> bool:
    if _denied(text):
        return False
    average = _unnegated(text, r"\b(?:average|mean|expected shortfall)\b")
    not_cap = _unnegated(text, r"\bnot a (?:lid|cap|maximum)\b|\blarger than\b|\bcan be larger\b|\b4 million\b|\bfour million\b")
    return average and not_cap


def _ext_quantity(text: str) -> bool:
    if _denied(text):
        return False
    higher = _unnegated(text, r"\b(?:higher|above|too much|past the efficient|more than)\b")
    qty = _unnegated(text, r"\b(?:quantity|output|amount|100)\b")
    lower_claim = re.search(r"\b(?:less than the efficient|below the efficient|100 is below)\b", text)
    if lower_claim and not higher:
        return False
    return higher and qty


def _ext_tax(text: str) -> bool:
    if _denied(text):
        return False
    has_12 = re.search(r"\b12\b|\btwelve\b", text) is not None
    says_gap = re.search(r"\bis not\b|\bdoes not equal\b|\bnot equal\b|\bleaves\b", text) is not None
    says_set_to_12 = re.search(r"\bequal\w* to 12\b|\bequal\w* to twelve\b", text) is not None
    if re.search(r"\bfix\w*\b", text) and not says_gap:
        return False
    return has_12 and (says_gap or says_set_to_12)


def _ext_benefit(text: str) -> bool:
    if _denied(text):
        return False
    benefit = _unnegated(text, r"\b(?:benefit\w*|gain\w*|unpaid)\b")
    external = _unnegated(text, r"\bexternal\w*\b")
    positive = _unnegated(text, r"\b(?:positive|include benefit\w*|not only harm\w*|still an external)\b")
    denied_ext = re.search(r"\bnot an external\w*\b", text) and not positive
    if denied_ext:
        return False
    return benefit and external and positive


_JUDGES = {
    "dcf-direction": _dcf_direction,
    "dcf-compound": _dcf_compound,
    "dcf-subtract": _dcf_subtract,
    "wacc-tax": _wacc_tax,
    "wacc-beta": _wacc_beta,
    "wacc-coupon": _wacc_coupon,
    "var-max": _var_max,
    "var-frequency": _var_frequency,
    "var-cvar": _var_cvar,
    "ext-quantity": _ext_quantity,
    "ext-tax": _ext_tax,
    "ext-benefit": _ext_benefit,
}


def idea_addressed(message: str, item: dict) -> bool:
    """True when the comment states this item's corrected idea, in any listed wording."""
    misconception_id = str(item.get("misconception_id") or item.get("id") or "")
    judge = _JUDGES.get(misconception_id)
    if judge is None or not str(message or "").strip():
        return False
    return bool(judge(normalize(message)))


def match_accuracy(rows: list[dict]) -> dict:
    hits = 0
    misses = []
    for row in rows:
        predicted = idea_addressed(row["comment"], row)
        if predicted == bool(row["on_target"]):
            hits += 1
        else:
            misses.append(row["id"])
    total = len(rows)
    return {"hits": hits, "total": total, "accuracy": (hits / total) if total else 0.0, "misses": misses}
