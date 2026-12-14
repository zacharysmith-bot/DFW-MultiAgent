"""Grade a transfer question on the numbers it states.

The gold item supplies the diagnosed concept. It does not supply the numbers
the question is required to use. A different cash flow, rate, or horizon is
fine when the question states every input the answer needs and the key matches
those inputs. Field names may differ. Direction words such as rise, fall,
higher, lower, increase, and decrease are the same idea.
"""
from __future__ import annotations

import re

_UP = re.compile(
    r"\b(?:rise|rises|rising|raise|raises|raised|higher|increase|increases|increased|increasing|greater|exceeds|exceed)\b",
    re.I,
)
_DOWN = re.compile(
    r"\b(?:fall|falls|falling|fell|lower|lowers|lowered|decrease|decreases|decreased|decreasing|less|smaller|below)\b",
    re.I,
)
_NOT = re.compile(r"\bnot\b", re.I)


def _plain(text: str) -> str:
    return str(text or "").replace(",", "").replace("$", "")


def _walk(value, numbers: list, texts: list, bools: list, cap_numbers: list, cap_true: list):
    if isinstance(value, bool):
        bools.append(value)
        return
    if isinstance(value, (int, float)):
        numbers.append(float(value))
        return
    if isinstance(value, str):
        texts.append(value)
        for match in re.finditer(r"\d+(?:\.\d+)?", value.replace(",", "").replace("%", " ")):
            numbers.append(float(match.group()))
        return
    if isinstance(value, dict):
        for key, item in value.items():
            name = str(key).lower()
            if isinstance(item, bool) and re.search(r"cap|limit|maximum", name) and item is True:
                cap_true.append(name)
            if isinstance(item, (int, float)) and not isinstance(item, bool) and re.search(r"cap|limit|maximum", name):
                cap_numbers.append(float(item))
            _walk(item, numbers, texts, bools, cap_numbers, cap_true)
        return
    if isinstance(value, list):
        for item in value:
            _walk(item, numbers, texts, bools, cap_numbers, cap_true)


def _key_view(answer_key) -> dict:
    numbers, texts, bools, cap_numbers, cap_true = [], [], [], [], []
    if isinstance(answer_key, dict):
        _walk(answer_key, numbers, texts, bools, cap_numbers, cap_true)
    blob = " ".join(texts)
    return {
        "numbers": numbers,
        "blob": blob,
        "bools": bools,
        "cap_numbers": cap_numbers,
        "cap_true": cap_true,
    }


def _polarity(blob: str):
    hits = []
    for pattern, name in ((_UP, "up"), (_DOWN, "down")):
        for match in pattern.finditer(blob or ""):
            window = blob[max(0, match.start() - 12):match.start()]
            if _NOT.search(window):
                hits.append("down" if name == "up" else "up")
            else:
                hits.append(name)
    kinds = set(hits)
    if kinds == {"up"}:
        return "up"
    if kinds == {"down"}:
        return "down"
    if len(kinds) > 1:
        return "mixed"
    return None


def _close(left: float, right: float) -> bool:
    return abs(left - right) <= max(0.05, abs(right) * 0.002)


def _has_number(numbers: list, target: float) -> bool:
    return any(_close(number, target) for number in numbers)


def _has_percent(numbers: list, percent: float) -> bool:
    for number in numbers:
        if _close(number, percent):
            return True
        if 0 < number < 1 and _close(number * 100, percent):
            return True
    return False


def _percents(text: str) -> list:
    return [float(match.group(1)) for match in re.finditer(r"(\d+(?:\.\d+)?)\s*(?:%|percent)", text, re.I)]


def _horizon(text: str):
    if re.search(r"\b(?:next year|one year|in 1 year|in a year|in one year)\b", text, re.I):
        return 1
    match = re.search(r"\bin\s+(\d+)\s+years\b|\b(\d+)\s+years from now\b", text, re.I)
    if match:
        return int(match.group(1) or match.group(2))
    return None


def _cash(text: str):
    plain = _plain(text)
    match = re.search(
        r"(?:cash\s+inflow|cash\s+flow|inflow|payment)\s+of\s+(\d+(?:\.\d+)?)",
        plain,
        re.I,
    )
    if match:
        return float(match.group(1))
    match = re.search(r"\breceive\s+(\d+(?:\.\d+)?)\s+dollars\b", plain, re.I)
    if match:
        return float(match.group(1))
    match = re.search(r"\b(\d+(?:\.\d+)?)\s+dollars\b", plain, re.I)
    if match:
        return float(match.group(1))
    return None


def _asks_value(text: str) -> bool:
    return re.search(
        r"what is the (?:new )?present value|worth how much today|what is the present value",
        text,
        re.I,
    ) is not None


def _asks_direction(text: str) -> bool:
    return re.search(
        r"what effect|what happens|rise or fall|does that present value|effect on the present value",
        text,
        re.I,
    ) is not None


def _grade_pv(text: str, view: dict) -> list:
    if not re.search(r"present value|worth how much today|worth today", text, re.I):
        return ["off_concept"]
    cash = _cash(text)
    rates = _percents(text)
    years = _horizon(text)
    if cash is None or not rates or years is None:
        return ["missing_input"]
    rate = rates[0]
    present = cash / ((1 + rate / 100) ** years)
    if not _has_number(view["numbers"], present):
        return ["answer_key"]
    return []


def _grade_direction(text: str, view: dict) -> list:
    if not re.search(r"discount rate|required return", text, re.I):
        return ["off_concept"]
    if not re.search(r"present value|worth", text, re.I):
        return ["off_concept"]
    increased = re.search(r"increas\w* from (\d+(?:\.\d+)?)\s*(?:%|percent) to (\d+(?:\.\d+)?)", text, re.I)
    rate_rises = increased or re.search(r"rises from|higher discount rate", text, re.I)
    if not _asks_direction(text) and not _asks_value(text):
        return ["off_concept"]
    if rate_rises is None:
        return ["missing_input"]
    problems = []
    if _asks_value(text):
        cash = _cash(text)
        years = _horizon(text)
        rates = _percents(text)
        if cash is None or years is None or not rates:
            return ["missing_input"]
        asked = rates[-1] if increased else rates[0]
        present = cash / ((1 + asked / 100) ** years)
        if not _has_number(view["numbers"], present):
            problems.append("answer_key")
    if _asks_direction(text) or not _asks_value(text):
        if _polarity(view["blob"]) != "down":
            problems.append("answer_key")
    return problems


def _grade_tax(text: str, view: dict) -> list:
    if not re.search(r"after-tax cost of debt|after tax cost of debt", text, re.I):
        return ["off_concept"]
    debt = re.search(
        r"(?:interest rate|pre-tax cost of debt|cost of debt|interest on the firm(?:'s|s)? debt is)\D{0,24}(\d+(?:\.\d+)?)\s*(?:%|percent)",
        text,
        re.I,
    )
    tax = re.search(
        r"(?:tax rate|corporate tax rate|marginal tax rate)\D{0,16}(\d+(?:\.\d+)?)\s*(?:%|percent)",
        text,
        re.I,
    )
    if not debt or not tax:
        return ["missing_input"]
    expected = float(debt.group(1)) * (1 - float(tax.group(1)) / 100)
    if not _has_percent(view["numbers"], expected):
        return ["answer_key"]
    return []


def _betas(text: str) -> list:
    found = []
    for match in re.finditer(r"beta(?:\D{0,20}\d+(?:\.\d+)?)(?:\D{0,8}\d+(?:\.\d+)?)?", text, re.I):
        for number in re.findall(r"\d+(?:\.\d+)?", match.group(0)):
            value = float(number)
            if value > 0 and value not in found:
                found.append(value)
    return found


def _grade_beta(text: str, view: dict) -> list:
    if not re.search(r"\bbeta\b", text, re.I) or not re.search(r"cost of equity|capm", text, re.I):
        return ["off_concept"]
    risk_free = re.search(r"risk-free rate\D{0,16}(\d+(?:\.\d+)?)\s*(?:%|percent)", text, re.I)
    premium = re.search(r"(?:market )?risk premium\D{0,16}(\d+(?:\.\d+)?)\s*(?:%|percent)", text, re.I)
    betas = _betas(text)
    if not risk_free or not premium or not betas:
        return ["missing_input"]
    rf = float(risk_free.group(1))
    prem = float(premium.group(1))
    costs = [rf + beta * prem for beta in betas]
    asks_new = re.search(r"new cost of equity", text, re.I) is not None
    asks_change = re.search(r"how does this change|rise or fall|effect on the cost", text, re.I) is not None
    needed = [costs[-1]] if asks_new else costs
    if any(not _has_percent(view["numbers"], cost) for cost in needed):
        return ["answer_key"]
    if asks_change or re.search(r"does that cost rise or fall", text, re.I):
        if len(betas) >= 2 and betas[-1] < betas[0] and _polarity(view["blob"]) != "down":
            return ["answer_key"]
        if len(betas) >= 2 and betas[-1] > betas[0] and _polarity(view["blob"]) not in {None, "up"}:
            return ["answer_key"]
        if asks_change and len(betas) >= 2 and betas[-1] > betas[0] and _polarity(view["blob"]) != "up":
            return ["answer_key"]
    return []


def _grade_wacc(text: str, view: dict) -> list:
    if re.search(r"what is the (?:pre-tax )?cost of debt", text, re.I):
        return ["off_concept"]
    if not re.search(r"\bwacc\b|weighted average cost of capital", text, re.I):
        return ["off_concept"]
    equity = re.search(r"cost of equity is (\d+(?:\.\d+)?)\s*(?:%|percent)", text, re.I)
    if equity is None:
        equity = re.search(r"equity cost of capital of (\d+(?:\.\d+)?)\s*(?:%|percent)", text, re.I)
    if equity is None:
        equity = re.search(r"cost of equity is (\d+(?:\.\d+)?)\s*(?:%|percent)", text, re.I)
    after_tax = re.search(r"after-tax cost of debt is (\d+(?:\.\d+)?)\s*(?:%|percent)", text, re.I)
    weights = re.search(r"each (\d+(?:\.\d+)?)\s*(?:%|percent)", text, re.I)
    debt_weight = re.search(r"debt represents (\d+(?:\.\d+)?)\s*(?:%|percent)", text, re.I)
    if after_tax and equity and (weights or debt_weight):
        eq = float(equity.group(1))
        debt = float(after_tax.group(1))
        if weights:
            weight = float(weights.group(1)) / 100
            wacc = weight * eq + weight * debt
        else:
            wd = float(debt_weight.group(1)) / 100
            wacc = (1 - wd) * eq + wd * debt
        if not _has_percent(view["numbers"], wacc):
            return ["answer_key"]
        if re.search(r"equal to (?:that |the )?coupon", text, re.I):
            coupon = _percents(text)
            coupon_rate = coupon[-1] if coupon else None
            says_no = False in view["bools"] or re.search(r"\bno\b", view["blob"], re.I)
            says_yes = True in view["bools"] or re.search(r"\byes\b", view["blob"], re.I)
            equal = coupon_rate is not None and _close(wacc, coupon_rate)
            if equal and not says_yes:
                return ["answer_key"]
            if not equal and not says_no:
                return ["answer_key"]
        return []
    return ["missing_input"]


def _amount(match_text: str):
    plain = _plain(match_text)
    million = re.search(r"(\d+(?:\.\d+)?)\s*million", plain, re.I)
    if million:
        return float(million.group(1)) * 1000000
    number = re.search(r"(\d+(?:\.\d+)?)", plain)
    return float(number.group(1)) if number else None


def _grade_var_max(text: str, view: dict) -> list:
    closed = re.search(r"can .+ still happen|does this loss exceed|exceed the var", text, re.I)
    if closed is None:
        return ["off_concept"]
    var_match = re.search(r"var\)?\s+of\s+(\d[\d,]*(?:\.\d+)?(?:\s*million)?)", text, re.I)
    loss_match = re.search(r"(?:loss of|loses)\s+(\d[\d,]*(?:\.\d+)?(?:\s*million)?)", text, re.I)
    var_value = _amount(var_match.group(1)) if var_match else None
    loss_value = _amount(loss_match.group(1)) if loss_match else None
    if var_value is None or loss_value is None:
        return ["missing_input"]
    answer_yes = loss_value > var_value
    says_yes = True in view["bools"] or re.search(r"\byes\b", view["blob"], re.I)
    says_no = False in view["bools"] or re.search(r"\bno\b", view["blob"], re.I)
    if answer_yes and not says_yes:
        return ["answer_key"]
    if not answer_yes and not says_no:
        return ["answer_key"]
    return []


def _grade_frequency(text: str, view: dict) -> list:
    claim = re.search(r"(\d+(?:\.\d+)?)\s*percent of (?:trading )?days", text, re.I)
    asks = re.search(r"is this statement correct|share of|percent of days, or", text, re.I)
    if claim is None or asks is None:
        return ["off_concept"]
    stated = float(claim.group(1))
    if re.search(r"is this statement correct", text, re.I):
        claim_is_wrong = stated != 5
        says_false = False in view["bools"] or re.search(r"\bfalse\b|\bno\b", view["blob"], re.I)
        says_true = True in view["bools"] or re.search(r"\btrue\b", view["blob"], re.I)
        if claim_is_wrong and not says_false:
            return ["answer_key"]
        if not claim_is_wrong and not says_true:
            return ["answer_key"]
        if view["cap_numbers"] or view["cap_true"]:
            return ["answer_key"]
        return []
    if not _has_percent(view["numbers"], 5):
        return ["answer_key"]
    if _has_percent(view["numbers"], stated) and stated != 5 and _polarity(view["blob"]) != "down":
        return ["answer_key"]
    return []


def _grade_cvar(text: str, view: dict) -> list:
    if not re.search(r"can a single loss|larger than that average|not a cap", text, re.I):
        if view["cap_numbers"] or view["cap_true"] or re.search(r"\bcap\b|\bmaximum\b|\bstops\b", view["blob"], re.I):
            return ["answer_key"]
        return ["off_concept"]
    says_yes = True in view["bools"] or re.search(r"\byes\b", view["blob"], re.I)
    if not says_yes or view["cap_numbers"] or view["cap_true"]:
        return ["answer_key"]
    return []


def _grade_quantity(text: str, view: dict) -> list:
    if not re.search(r"negative externality|external cost", text, re.I):
        return ["off_concept"]
    if re.search(r"greater than|higher or lower|higher than the efficient", text, re.I) or re.search(
        r"if it ignores the external cost", text, re.I
    ):
        if _polarity(view["blob"]) != "up" and not re.search(r"greater than", view["blob"], re.I):
            return ["answer_key"]
        return []
    return ["missing_input"]


def _grade_tax_match(text: str, view: dict) -> list:
    amounts = [float(match.group(1)) for match in re.finditer(r"\$(\d+(?:\.\d+)?)", text)]
    if len(amounts) < 2:
        amounts = [float(match.group(1)) for match in re.finditer(r"(\d+(?:\.\d+)?)\s+dollars", text, re.I)]
    if re.search(r"is this claim correct", text, re.I):
        if len(amounts) < 2:
            return ["missing_input"]
        tax, cost = amounts[0], amounts[1]
        claim_ok = _close(tax, cost)
        says_false = False in view["bools"] or re.search(r"\bfalse\b|\bno\b", view["blob"], re.I)
        says_true = True in view["bools"] or re.search(r"\btrue\b|\byes\b", view["blob"], re.I)
        if claim_ok and not says_true:
            return ["answer_key"]
        if not claim_ok and not says_false:
            return ["answer_key"]
        return []
    if re.search(r"tax amount required|what is the specific tax|does that tax equal", text, re.I):
        costs = [float(match.group(1)) for match in re.finditer(r"(\d+(?:\.\d+)?)\s+dollars", text, re.I)]
        if "marginal external cost is 12" in text.lower() or re.search(r"marginal external cost of (\d+)", text, re.I):
            cost_match = re.search(r"marginal external cost (?:is|of) \$?(\d+(?:\.\d+)?)", text, re.I)
            cost = float(cost_match.group(1)) if cost_match else (costs[-1] if costs else None)
        else:
            cost = costs[-1] if costs else None
        if cost is None:
            return ["missing_input"]
        if re.search(r"does that tax equal", text, re.I):
            says_no = False in view["bools"] or re.search(r"\bno\b", view["blob"], re.I)
            tax_match = re.search(r"tax is (\d+(?:\.\d+)?) dollars|tax of (\d+)", text, re.I)
            tax = float(next(group for group in tax_match.groups() if group)) if tax_match else None
            if tax is None:
                return ["missing_input"]
            equal = _close(tax, cost)
            if equal and not re.search(r"\byes\b", view["blob"], re.I):
                return ["answer_key"]
            if not equal and not says_no:
                return ["answer_key"]
            return []
        if not _has_number(view["numbers"], cost):
            return ["answer_key"]
        return []
    return ["off_concept"]


def _grade_benefit(text: str, view: dict) -> list:
    if not re.search(r"is (?:that|this).{0,40}externality|is that unpaid benefit an externality", text, re.I):
        return ["off_concept"]
    if re.search(r"\bpay(?:s|ing)?\b", text, re.I) and re.search(r"\bcity\b", text, re.I):
        return ["off_concept"]
    says_yes = True in view["bools"] or re.search(r"\byes\b", view["blob"], re.I)
    says_no = False in view["bools"] or re.search(r"\bno\b|\bfalse\b", view["blob"], re.I)
    if not says_yes or says_no:
        return ["answer_key"]
    return []


_GRADERS = {
    "pv": _grade_pv,
    "pv_direction": _grade_direction,
    "after_tax_debt": _grade_tax,
    "capm_direction": _grade_beta,
    "wacc_blend": _grade_wacc,
    "var_not_max": _grade_var_max,
    "var_frequency": _grade_frequency,
    "cvar_not_cap": _grade_cvar,
    "externality_quantity": _grade_quantity,
    "pigouvian_match": _grade_tax_match,
    "positive_externality": _grade_benefit,
}


def grade_concept(item: dict, question: str, answer_key) -> list:
    """Problems in the concept grade. Safety wording is checked by the caller."""
    kind = item.get("check")
    grader = _GRADERS.get(kind)
    if grader is None:
        return ["off_concept"]
    if not isinstance(answer_key, dict):
        return ["answer_key"]
    return grader(str(question or ""), _key_view(answer_key))
