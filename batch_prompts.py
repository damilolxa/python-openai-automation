"""Send a list of inputs to an OpenAI model and save every response.

Reads one input per line from a text file, wraps each one in a prompt
template, calls the model, and writes the results to a CSV. The API key is
read from the OPENAI_API_KEY environment variable, never from the code.

Example:
    export OPENAI_API_KEY=sk-...
    python batch_prompts.py inputs/tickets.txt --template prompts/summarize_ticket.txt
"""
import argparse
import csv
import os
import sys
import time
from datetime import datetime
from pathlib import Path

DEFAULT_MODEL = "gpt-4o-mini"


def load_inputs(path):
    """Return non-empty, non-comment lines from a text file."""
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    return [ln.strip() for ln in lines if ln.strip() and not ln.strip().startswith("#")]


def build_prompt(template, text):
    """Insert the input into the template wherever {input} appears."""
    return template.replace("{input}", text)


def ask(client, model, system, prompt, retries=3):
    """Call the model, retrying with a growing wait if a request fails."""
    for attempt in range(1, retries + 1):
        try:
            resp = client.chat.completions.create(
                model=model,
                temperature=0.2,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": prompt},
                ],
            )
            return resp.choices[0].message.content.strip()
        except Exception as err:  # network errors, rate limits, etc.
            if attempt == retries:
                return f"ERROR: {err}"
            wait = 2 ** attempt
            print(f"  request failed ({err}); retrying in {wait}s", file=sys.stderr)
            time.sleep(wait)


def run(inputs, template, system, model, client, out_path):
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["#", "input", "response"])
        for i, text in enumerate(inputs, start=1):
            print(f"[{i}/{len(inputs)}] {text[:60]}")
            answer = ask(client, model, system, build_prompt(template, text))
            writer.writerow([i, text, answer])
    return out_path


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("input_file", help="text file with one input per line")
    parser.add_argument("--template", default="prompts/summarize_ticket.txt",
                        help="prompt template containing {input}")
    parser.add_argument("--system", default="You are a helpful IT support assistant. Be brief and accurate.")
    parser.add_argument("--model", default=os.environ.get("OPENAI_MODEL", DEFAULT_MODEL))
    parser.add_argument("--out", default=None, help="output CSV (default: outputs/<timestamp>.csv)")
    args = parser.parse_args(argv)

    if not os.environ.get("OPENAI_API_KEY"):
        sys.exit("Set the OPENAI_API_KEY environment variable first.")

    from openai import OpenAI  # imported here so tests don't need the package
    client = OpenAI()

    inputs = load_inputs(args.input_file)
    template = Path(args.template).read_text(encoding="utf-8")
    out = Path(args.out or f"outputs/results_{datetime.now():%Y%m%d_%H%M%S}.csv")

    run(inputs, template, args.system, args.model, client, out)
    print(f"Saved {len(inputs)} responses to {out}")


if __name__ == "__main__":
    main()
