import json
import re
from pathlib import Path


REQUIRED_FIELDS = [
    "model_name",
    "sql_queries",
    "yml",
    "assumptions",
    "review_notes",
    "llm_confidence",
]


def read_text(path: str) -> str:
    return Path(path).read_text(encoding="utf-8")


def extract_json(text: str) -> dict:
    text = text.strip()
    text = re.sub(r"^```json|^```|```$", "", text, flags=re.MULTILINE).strip()

    start = text.find("{")
    end = text.rfind("}")

    if start == -1 or end == -1:
        raise ValueError("No JSON object found in model response.")

    return json.loads(text[start : end + 1])


def normalize_list(value):
    if value is None:
        return []

    if isinstance(value, list):
        return value

    return [str(value)]


def get_confidence(payload: dict):
    value = payload.get("llm_confidence")

    try:
        confidence = float(value)
    except (TypeError, ValueError):
        return None

    if not 0.0 <= confidence <= 1.0:
        return None

    return confidence


def validate_payload(payload: dict, min_confidence=None):
    issues = []

    for field in REQUIRED_FIELDS:
        if field not in payload:
            issues.append(f"Missing required JSON field: {field}.")

    model_name = payload.get("model_name", "")
    if model_name and not model_name.startswith(("fct_", "dim_")):
        issues.append("Model name should start with fct_ or dim_.")

    sql = payload.get("sql_queries", "")
    if sql:
        lower_sql = sql.lower()

        if "select *" in lower_sql:
            issues.append("SQL should not use select *.")

        if "grain" not in lower_sql:
            issues.append("SQL should include grain comment.")

    yml = payload.get("yml", "")
    if yml and "version: 2" not in yml:
        issues.append("YAML should include version: 2.")

    confidence = get_confidence(payload)

    if confidence is None:
        issues.append("llm_confidence must be a number between 0.0 and 1.0.")
    elif min_confidence is not None and confidence < min_confidence:
        issues.append(
            f"LLM confidence {confidence:.2f} is below minimum threshold {min_confidence:.2f}."
        )

    return issues, confidence


def format_confidence(confidence):
    if confidence is None:
        return "unknown"

    if confidence >= 0.85:
        level = "HIGH"
    elif confidence >= 0.60:
        level = "MEDIUM"
    else:
        level = "LOW"

    return f"{confidence:.2f} ({level})"


def build_review(payload: dict, issues: list, confidence):
    confidence_notes = normalize_list(payload.get("confidence_notes"))
    assumptions = normalize_list(payload.get("assumptions"))
    review_notes = normalize_list(payload.get("review_notes"))

    review = [
        "# Review",
        "",
        "PASS" if not issues else "FAIL",
        "",
        "## LLM confidence",
        f"- Score: {format_confidence(confidence)}",
    ]

    if confidence_notes:
        review += ["", "## Confidence notes"]
        review += [f"- {note}" for note in confidence_notes]

    review += ["", "## Issues"]
    review += [f"- {issue}" for issue in issues] if issues else ["- None"]

    review += ["", "## Assumptions"]
    review += [f"- {item}" for item in assumptions] if assumptions else ["- None"]

    review += ["", "## Review notes"]
    review += [f"- {item}" for item in review_notes] if review_notes else ["- None"]

    return "\n".join(review), confidence_notes


def save_outputs(payload: dict, review_text: str):
    model_name = payload.get("model_name", "unknown_model")

    generated_dir = Path("generated")
    review_dir = Path("review")

    generated_dir.mkdir(exist_ok=True)
    review_dir.mkdir(exist_ok=True)

    sql_path = generated_dir / f"{model_name}.sql_queries"
    yml_path = generated_dir / f"{model_name}.yml"
    review_path = review_dir / f"{model_name}_review.md"

    sql_path.write_text(payload.get("sql_queries", ""), encoding="utf-8")
    yml_path.write_text(payload.get("yml", ""), encoding="utf-8")
    review_path.write_text(review_text, encoding="utf-8")

    return sql_path, yml_path, review_path
