"""Write an instructor audit of rejected feedback and failed quotes.

The files stay in the run directory. publish_docs.py does not copy them.
"""
from __future__ import annotations

import csv
from pathlib import Path


COLUMNS = (
    "job", "condition", "model", "item_id", "reason", "quote_match",
    "message_quote_match", "novel_words", "missing_phrase", "evidence_quote",
    "model_quote", "message", "delivered_text", "quote_inserted", "student_text",
    "gold", "level", "criterion_id",
)


def audit_rows(records: list) -> list[dict]:
    rows = []
    for record in records:
        if record.get("model") == "baseline":
            continue
        job = record.get("job")
        if job == "feedback" or (job == "loop" and record.get("step") == "feedback"):
            if record.get("ok") and not record.get("quote_inserted"):
                continue
            rows.append(_feedback_row(record))
        if job == "scoring" or (job == "loop" and record.get("step") == "score"):
            for criterion in record.get("criteria") or []:
                if criterion.get("quote_match") in {"exact", "absent"}:
                    continue
                rows.append(_quote_row(record, criterion))
    return rows


def _common(record) -> dict:
    return {
        "job": record.get("job") or "",
        "condition": record.get("condition") or "",
        "model": record.get("model") or "",
        "item_id": record.get("item_id") or "",
        "student_text": record.get("student_text") or "",
        "gold": record.get("gold") or "",
    }


def _feedback_row(record) -> dict:
    row = _common(record)
    row.update({
        "reason": record.get("reason") or ("quote_inserted" if record.get("quote_inserted") else ""),
        "quote_match": record.get("quote_match") or "",
        "message_quote_match": record.get("message_quote_match") or "",
        "novel_words": ", ".join(record.get("novel_words") or []),
        "missing_phrase": record.get("missing_phrase") or "",
        "evidence_quote": record.get("evidence_quote") or "",
        "model_quote": record.get("model_quote") or "",
        "message": record.get("message") or "",
        "delivered_text": record.get("delivered_text") or "",
        "quote_inserted": record.get("quote_inserted"),
        "level": "",
        "criterion_id": record.get("criterion_id") or "",
    })
    return row


def _quote_row(record, criterion) -> dict:
    row = _common(record)
    row.update({
        "reason": "quote_" + str(criterion.get("quote_match") or "missing"),
        "quote_match": criterion.get("quote_match") or "",
        "message_quote_match": "",
        "novel_words": "",
        "missing_phrase": "",
        "evidence_quote": criterion.get("evidence_quote") or "",
        "model_quote": criterion.get("model_quote") or "",
        "message": criterion.get("missing_element") or "",
        "delivered_text": "",
        "quote_inserted": "",
        "level": criterion.get("level") or "",
        "criterion_id": criterion.get("criterion_id") or "",
        "gold": criterion.get("gold") or row["gold"],
    })
    return row


def write_audit(directory: Path, records: list) -> None:
    rows = audit_rows(records)
    directory.mkdir(parents=True, exist_ok=True)
    csv_path = directory / "audit.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(COLUMNS), extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({key: "" if row.get(key) is None else row.get(key) for key in COLUMNS})
    (directory / "audit.md").write_text(_markdown(rows), encoding="utf-8")


def _markdown(rows: list[dict]) -> str:
    lines = [
        "# Validator audit",
        "",
        "These rows are model outputs the checker rejected, quotes that were not an exact student span, and feedback where the harness inserted the verified quote because the message paraphrased.",
        "",
        "An empty level-0 quote is the absent-evidence convention and is not listed. A normalized quote was aligned to a real student span; the span is in evidence_quote. A missing quote was not in the student text.",
        "",
        "Rejection reasons are the checker's decision. They are not a second human label. Read the student text beside the message before treating a rejection as a model failure.",
        "",
        "Rows: " + str(len(rows)),
        "",
    ]
    if not rows:
        lines.append("No rejected feedback and no failed quotes.")
        lines.append("")
        return "\n".join(lines)
    for row in rows:
        title = " ".join(part for part in (row["condition"], row["model"], row["item_id"], row["criterion_id"]) if part)
        lines.append("## " + title)
        lines.append("")
        lines.append("- Job: " + str(row["job"]))
        lines.append("- Reason: " + str(row["reason"]))
        if row["quote_match"]:
            lines.append("- Quote match: " + str(row["quote_match"]))
        if row["message_quote_match"]:
            lines.append("- Message contains quote: " + str(row["message_quote_match"]))
        if row["novel_words"]:
            lines.append("- Novel words: " + str(row["novel_words"]))
        if row["missing_phrase"]:
            lines.append("- Concept phrase missing from the student: " + str(row["missing_phrase"]))
        if row["level"]:
            lines.append("- Level: " + str(row["level"]) + " (gold " + str(row["gold"]) + ")")
        lines.append("")
        lines.append("Student text:")
        lines.append("")
        lines.append("```")
        lines.append(str(row["student_text"]))
        lines.append("```")
        lines.append("")
        if row["model_quote"]:
            lines.append("Model quote: `" + str(row["model_quote"]).replace("`", "'") + "`")
            lines.append("")
        if row["evidence_quote"]:
            lines.append("Verified span: `" + str(row["evidence_quote"]).replace("`", "'") + "`")
            lines.append("")
        if row["message"]:
            lines.append("Message:")
            lines.append("")
            lines.append("```")
            lines.append(str(row["message"]))
            lines.append("```")
            lines.append("")
        if row["delivered_text"]:
            lines.append("Delivered:")
            lines.append("")
            lines.append("```")
            lines.append(str(row["delivered_text"]))
            lines.append("```")
            lines.append("")
    return "\n".join(lines)
