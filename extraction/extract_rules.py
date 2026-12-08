"""Extract business rules from legacy RPG IV source with Amazon Bedrock.

Usage:
    python extraction/extract_rules.py \
        --rpg legacy/QRPGLESRC/ORDPRCR.rpgle \
        --dds legacy/QDDSSRC/CUSMAS.pf \
        --out spec/rules.ai-draft.yaml

Requires AWS credentials with Bedrock access. The model output is a DRAFT:
a domain expert reviews it and the approved version lives in spec/rules.yaml.
"""
import argparse
import os
import pathlib

import boto3

# Set BEDROCK_MODEL_ID (or pass --model) to a model ID or inference profile
# enabled in your AWS account, as listed in the Bedrock console.
DEFAULT_MODEL = os.environ.get("BEDROCK_MODEL_ID")
PROMPT = pathlib.Path(__file__).parent / "prompts" / "extract_rules.md"


def numbered(path: pathlib.Path) -> str:
    """Prefix each line with its number so the model can cite source lines."""
    lines = path.read_text().splitlines()
    return "\n".join(f"{i:4d}  {line}" for i, line in enumerate(lines, start=1))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rpg", required=True, type=pathlib.Path)
    ap.add_argument("--dds", nargs="*", default=[], type=pathlib.Path)
    ap.add_argument("--out", required=True, type=pathlib.Path)
    ap.add_argument("--model", default=DEFAULT_MODEL)
    args = ap.parse_args()
    if not args.model:
        ap.error("set BEDROCK_MODEL_ID or pass --model")

    parts = [f"=== RPG: {args.rpg.name} ===\n{numbered(args.rpg)}"]
    parts += [f"=== DDS: {d.name} ===\n{d.read_text()}" for d in args.dds]

    client = boto3.client("bedrock-runtime")
    resp = client.converse(
        modelId=args.model,
        system=[{"text": PROMPT.read_text()}],
        messages=[{"role": "user", "content": [{"text": "\n\n".join(parts)}]}],
        inferenceConfig={"maxTokens": 4000, "temperature": 0},
    )
    text = resp["output"]["message"]["content"][0]["text"]
    args.out.write_text(text)
    print(f"Draft rules written to {args.out}. Review before approving.")


if __name__ == "__main__":
    main()
