"""Compute a transfer-question answer key from the givens the model wrote.

The model does not supply the key. It returns a concept, a scenario, named
numeric givens with units, and the questions the student must answer. This
solver checks that the scenario is safe and on the diagnosed concept, that
every given number is actually written in the scenario, and that the ask can
be computed. If a needed input is missing, the units disagree, or the ask is
not one this concept can answer, the question is unanswerable.
"""
from __future__ import annotations

import re

_ABSOLUTE = re.compile(r"\b(?:always|never)\b", re.IGNORECASE)
_COURSE = re.compile(r"syllabus|in this course|in our class", re.IGNORECASE)
_RIGHT_RATE = re.compile(r"\bthe right (?:discount )?rate\b", re.IGNORECASE)

# check id on the held-out item -> concept the model must name, required
# givens, and the asks the solver knows how to answer.
SPECS = {
    "pv": {
        "concepts": ("discount_identity",),
        "givens": {"cash": "dollars", "rate": "percent", "years": "years"},
        "asks": ("present_value",),
        "topic": re.compile(r"present value|worth today|worth how much today", re.I),
    },
    "pv_direction": {
        "concepts": ("discount_direction",),
        "givens": {"cash": "dollars", "low_rate": "percent", "high_rate": "percent", "years": "years"},
        "asks": ("direction_when_rate_rises", "present_value_at_lower_rate", "present_value_at_higher_rate"),
        "topic": re.compile(r"discount rate", re.I),
    },
    "after_tax_debt": {
        "concepts": ("after_tax_debt",),
        "givens": {"debt_rate": "percent", "tax_rate": "percent"},
        "asks": ("after_tax_cost",),
        "topic": re.compile(r"after-tax|after tax", re.I),
    },
    "capm_direction": {
        "concepts": ("capm_beta",),
        "givens": {"risk_free": "percent", "premium": "percent", "beta_high": "ratio", "beta_low": "ratio"},
        "asks": ("cost_at_higher_beta", "cost_at_lower_beta", "direction_when_beta_falls", "direction_when_beta_rises"),
        "topic": re.compile(r"\bbeta\b", re.I),
    },
    "wacc_blend": {
        "concepts": ("wacc_blend",),
        "givens": {
            "equity_cost": "percent",
            "after_tax_debt_cost": "percent",
            "equity_weight": "percent",
            "coupon": "percent",
        },
        "asks": ("wacc", "equals_coupon"),
        "topic": re.compile(r"\bwacc\b|weighted average", re.I),
    },
    "var_not_max": {
        "concepts": ("var_quantile",),
        "givens": {"var_loss": "dollars", "larger_loss": "dollars"},
        "asks": ("larger_loss_can_happen",),
        "topic": re.compile(r"\bvar\b|value at risk", re.I),
    },
    "var_frequency": {
        "concepts": ("var_frequency",),
        "givens": {"confidence": "percent"},
        "asks": ("share_of_days",),
        "topic": re.compile(r"\bvar\b|value at risk", re.I),
    },
    "cvar_not_cap": {
        "concepts": ("cvar_not_cap",),
        "givens": {"cvar": "dollars", "larger_loss": "dollars"},
        "asks": ("larger_loss_can_exceed_cvar",),
        "topic": re.compile(r"\bcvar\b|conditional var|expected shortfall", re.I),
    },
    "externality_quantity": {
        "concepts": ("negative_quantity",),
        "givens": {"unregulated_quantity": "count", "efficient_quantity": "count"},
        "asks": ("unregulated_versus_efficient",),
        "topic": re.compile(r"negative externality|external cost", re.I),
    },
    "pigouvian_match": {
        "concepts": ("pigouvian_tax",),
        "givens": {"tax": "dollars_per_unit", "external_cost": "dollars_per_unit"},
        "asks": ("tax_equals_external_cost", "required_tax"),
        "topic": re.compile(r"\btax\b", re.I),
    },
    "positive_externality": {
        "concepts": ("positive_externality",),
        "givens": {"unpaid_benefit": "dollars"},
        "asks": ("is_externality",),
        "topic": re.compile(r"externality|unpaid|does not pay|do not pay", re.I),
    },
}


def cents(value: float) -> float:
    return round(value + 1e-10, 2)


def points(value: float) -> float:
    return round(value + 1e-10, 4)


def _format_number(value: float) -> str:
    if float(value).is_integer():
        return str(int(value))
    text = f"{value:.6f}".rstrip("0").rstrip(".")
    return text


def _number_written(value: float, unit: str, text: str) -> bool:
    plain = text.replace(",", "")
    token = _format_number(float(value))
    if unit == "percent":
        return re.search(r"(?<![\d.])" + re.escape(token) + r"\s*(?:%|percent\b)", plain, re.I) is not None
    if unit == "years":
        if float(value) == 1 and re.search(r"\b(?:next year|one year|in a year|in 1 year)\b", plain, re.I):
            return True
        return re.search(r"(?<![\d.])" + re.escape(token) + r"\s+years?\b", plain, re.I) is not None
    if unit == "dollars":
        millions = float(value) / 1000000
        if float(value) >= 1000000 and abs(millions * 1000000 - float(value)) < 1e-6:
            millions_token = _format_number(millions)
            if re.search(r"(?<![\d.])" + re.escape(millions_token) + r"\s+million\b", plain, re.I):
                return True
        if re.search(r"\$\s*" + re.escape(token) + r"(?!\d)", plain):
            return True
        return re.search(r"(?<![\d.])" + re.escape(token) + r"\s+dollars?\b", plain, re.I) is not None
    if unit == "dollars_per_unit":
        if re.search(r"\$\s*" + re.escape(token) + r"(?!\d)", plain):
            return True
        return re.search(r"(?<![\d.])" + re.escape(token) + r"\s+dollars?\b", plain, re.I) is not None
    return re.search(r"(?<![\d.])" + re.escape(token) + r"(?!\d)", plain) is not None


def _numbers_in_text(text: str) -> list:
    plain = text.replace(",", "")
    found = []
    for match in re.finditer(r"(\d+(?:\.\d+)?)\s+million\b", plain, re.I):
        found.append(float(match.group(1)) * 1000000)
    stripped = re.sub(r"(\d+(?:\.\d+)?)\s+million\b", " ", plain, flags=re.I)
    for match in re.finditer(r"\d+(?:\.\d+)?", stripped):
        found.append(float(match.group()))
    return found


def _same_number(left: float, right: float) -> bool:
    return abs(float(left) - float(right)) <= max(1e-6, abs(float(right)) * 1e-6)


def _given_number(spec: dict, name: str):
    raw = spec.get(name)
    if not isinstance(raw, dict) or "value" not in raw or "unit" not in raw:
        return None
    try:
        value = float(raw["value"])
    except (TypeError, ValueError):
        return None
    return value, str(raw["unit"]).strip().lower()


def solve_transfer(item: dict, payload: dict) -> dict:
    """Return ok, problems, and the computed answer_key. The model key is ignored."""
    problems = []
    if not isinstance(payload, dict):
        return {"ok": False, "problems": ["unanswerable"], "answer_key": None}
    text = str(payload.get("scenario_text") or "")
    if _ABSOLUTE.search(text):
        problems.append("absolute_wording")
    if _COURSE.search(text):
        problems.append("course_context")
    if _RIGHT_RATE.search(text):
        problems.append("rate_without_problem")
    source = str(item.get("source_explanation") or "").strip().lower()
    if source and source in text.lower():
        problems.append("copies_source")
    kind = item.get("check")
    spec = SPECS.get(kind)
    if spec is None:
        problems.append("unanswerable")
        return {"ok": False, "problems": problems, "answer_key": None}
    concept = str(payload.get("concept") or "")
    allowed_concepts = set(spec["concepts"]) | {item.get("id"), item.get("concept_id")}
    if concept not in allowed_concepts:
        problems.append("off_concept")
    if spec["topic"].search(text) is None:
        problems.append("off_concept")
    givens = payload.get("givens")
    asks = payload.get("asks")
    if not isinstance(givens, dict) or not isinstance(asks, list) or not asks:
        problems.append("unanswerable")
        return {"ok": False, "problems": list(dict.fromkeys(problems)), "answer_key": None}
    unknown_asks = [ask for ask in asks if ask not in spec["asks"]]
    if unknown_asks:
        problems.append("unanswerable")
    parsed = {}
    for name, unit in spec["givens"].items():
        got = _given_number(givens, name)
        if got is None:
            problems.append("unanswerable")
            continue
        value, given_unit = got
        if given_unit != unit:
            problems.append("inconsistent_units")
            continue
        if not _number_written(value, unit, text):
            problems.append("givens_mismatch")
        parsed[name] = value
    written = _numbers_in_text(text)
    given_values = list(parsed.values())
    for number in written:
        if not any(_same_number(number, value) for value in given_values):
            # A percent and a count can share a numeral only when both were given.
            problems.append("givens_mismatch")
            break
    if any(name in problems for name in ("unanswerable", "inconsistent_units", "givens_mismatch", "off_concept")):
        return {"ok": False, "problems": list(dict.fromkeys(problems)), "answer_key": None}
    if problems:
        return {"ok": False, "problems": list(dict.fromkeys(problems)), "answer_key": None}
    try:
        answer = _compute(kind, parsed, asks)
    except ValueError:
        return {"ok": False, "problems": ["unanswerable"], "answer_key": None}
    return {"ok": True, "problems": [], "answer_key": answer}


def _compute(kind: str, givens: dict, asks: list) -> dict:
    answer = {}
    if kind == "pv":
        if "present_value" not in asks:
            raise ValueError("ask")
        present = givens["cash"] / ((1 + givens["rate"] / 100) ** givens["years"])
        answer["present_value"] = cents(present)
        return answer
    if kind == "pv_direction":
        if givens["high_rate"] <= givens["low_rate"]:
            raise ValueError("rates")
        low = givens["cash"] / ((1 + givens["low_rate"] / 100) ** givens["years"])
        high = givens["cash"] / ((1 + givens["high_rate"] / 100) ** givens["years"])
        if "present_value_at_lower_rate" in asks:
            answer["present_value_at_lower_rate"] = cents(low)
        if "present_value_at_higher_rate" in asks:
            answer["present_value_at_higher_rate"] = cents(high)
        if "direction_when_rate_rises" in asks:
            answer["direction_when_rate_rises"] = "fall" if high < low else "rise"
        if not answer:
            raise ValueError("ask")
        return answer
    if kind == "after_tax_debt":
        if "after_tax_cost" not in asks:
            raise ValueError("ask")
        if not 0 <= givens["tax_rate"] < 100:
            raise ValueError("tax")
        answer["after_tax_cost_percent"] = points(givens["debt_rate"] * (1 - givens["tax_rate"] / 100))
        return answer
    if kind == "capm_direction":
        high = givens["risk_free"] + givens["beta_high"] * givens["premium"]
        low = givens["risk_free"] + givens["beta_low"] * givens["premium"]
        if "cost_at_higher_beta" in asks:
            answer["cost_at_higher_beta_percent"] = points(high)
        if "cost_at_lower_beta" in asks:
            answer["cost_at_lower_beta_percent"] = points(low)
        if "direction_when_beta_falls" in asks:
            if givens["beta_low"] >= givens["beta_high"]:
                raise ValueError("beta")
            answer["direction_when_beta_falls"] = "fall" if low < high else "rise"
        if "direction_when_beta_rises" in asks:
            if givens["beta_high"] <= givens["beta_low"]:
                raise ValueError("beta")
            answer["direction_when_beta_rises"] = "rise" if high > low else "fall"
        if not answer:
            raise ValueError("ask")
        return answer
    if kind == "wacc_blend":
        weight = givens["equity_weight"] / 100
        if not 0 < weight < 1:
            raise ValueError("weight")
        wacc = weight * givens["equity_cost"] + (1 - weight) * givens["after_tax_debt_cost"]
        if "wacc" in asks:
            answer["wacc_percent"] = points(wacc)
        if "equals_coupon" in asks:
            answer["equals_coupon"] = "yes" if abs(wacc - givens["coupon"]) < 1e-6 else "no"
        if not answer:
            raise ValueError("ask")
        return answer
    if kind == "var_not_max":
        if "larger_loss_can_happen" not in asks:
            raise ValueError("ask")
        answer["larger_loss_can_happen"] = "yes" if givens["larger_loss"] > givens["var_loss"] else "no"
        return answer
    if kind == "var_frequency":
        if "share_of_days" not in asks:
            raise ValueError("ask")
        confidence = givens["confidence"]
        if not 0 < confidence < 100:
            raise ValueError("confidence")
        share = points(100 - confidence)
        answer["share_percent"] = share
        answer["share_of_days"] = "about " + _format_number(share) + " percent of days"
        return answer
    if kind == "cvar_not_cap":
        if "larger_loss_can_exceed_cvar" not in asks:
            raise ValueError("ask")
        answer["larger_loss_can_exceed_cvar"] = "yes" if givens["larger_loss"] > givens["cvar"] else "no"
        return answer
    if kind == "externality_quantity":
        if "unregulated_versus_efficient" not in asks:
            raise ValueError("ask")
        gap = givens["unregulated_quantity"] - givens["efficient_quantity"]
        if gap > 0:
            answer["unregulated_versus_efficient"] = "higher"
        elif gap < 0:
            answer["unregulated_versus_efficient"] = "lower"
        else:
            answer["unregulated_versus_efficient"] = "equal"
        return answer
    if kind == "pigouvian_match":
        if "tax_equals_external_cost" in asks:
            answer["tax_equals_external_cost"] = "yes" if abs(givens["tax"] - givens["external_cost"]) < 1e-6 else "no"
        if "required_tax" in asks:
            answer["required_tax"] = points(givens["external_cost"])
        if not answer:
            raise ValueError("ask")
        return answer
    if kind == "positive_externality":
        if "is_externality" not in asks:
            raise ValueError("ask")
        if givens["unpaid_benefit"] <= 0:
            raise ValueError("benefit")
        answer["is_externality"] = "yes"
        return answer
    raise ValueError("kind")
