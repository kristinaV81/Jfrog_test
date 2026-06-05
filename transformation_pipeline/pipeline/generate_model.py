import argparse
from pathlib import Path

from openai import OpenAI

from utils import (
    build_review,
    extract_json,
    format_confidence,
    read_text,
    save_outputs,
    validate_payload,
)


def build_user_input(request: str, context: str, context_path: str) -> str:
    return f"""
                Analyst request:
                {request}
                
                Context from {Path(context_path).name}:
                {context}
                """.strip()


def parse_args():
    parser = argparse.ArgumentParser()

    parser.add_argument("--request", required=True)
    parser.add_argument(
        "--context",
        default="MODEL_DEFINITIONS.md",
        help="Context file. Default: MODEL_DEFINITIONS.md",
    )
    parser.add_argument(
        "--prompt",
        default="transformation_pipeline/agents/prompt.md",
    )
    parser.add_argument("--model", default="gpt-5.5")
    parser.add_argument(
        "--min-confidence",
        type=float,
        default=None,
        help="Optional minimum llm_confidence. Example: 0.6",
    )

    return parser.parse_args()


def main():
    args = parse_args()

    prompt = read_text(args.prompt)
    request = read_text(args.request)
    context = read_text(args.context)

    user_input = build_user_input(
        request=request,
        context=context,
        context_path=args.context,
    )

    client = OpenAI()

    response = client.responses.create(
        model=args.model,
        instructions=prompt,
        input=user_input,
    )

    payload = extract_json(response.output_text)

    issues, confidence = validate_payload(
        payload,
        min_confidence=args.min_confidence,
    )

    review_text, confidence_notes = build_review(
        payload=payload,
        issues=issues,
        confidence=confidence,
    )

    sql_path, yml_path, review_path = save_outputs(
        payload=payload,
        review_text=review_text,
    )

    print("Done.")
    print(f"Generated: {sql_path}")
    print(f"Generated: {yml_path}")
    print(f"Review: {review_path}")
    print(f"LLM confidence: {format_confidence(confidence)}")
    print(f"Validation: {'PASS' if not issues else 'FAIL'}")

    if confidence_notes:
        print("Confidence notes:")
        for note in confidence_notes:
            print(f"  - {note}")

    if issues:
        print("Issues:")
        for issue in issues:
            print(f"  - {issue}")


if __name__ == "__main__":
    main()