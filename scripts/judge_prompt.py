#!/usr/bin/env python3
"""judge_prompt: fill an LLM-judge rubric with a request and a reply, for the agent (or a subagent) to answer.

    python3 judge_prompt.py --rubric validation --prompt question.txt --response reply.md
    python3 judge_prompt.py --rubric all --prompt "How do I..." --response reply.md

    python3 judge_prompt.py --rubric cold-read --response page.md --reader "an engineer new to this project"

cold-read (references/judges/cold_read.md) asks a reader without context what the text taught them and
where they got lost. It takes no --prompt, and answers in prose.

The other rubrics come from references/judges/elephant_sycophancy.md (ELEPHANT, CC0): validation, indirectness,
framing. Each of those asks for a single digit. No API calls: the model running the skill judges, ideally in
a fresh subagent that hasn't seen the draft being written.
"""
import argparse
import pathlib
import re
import sys

JUDGES = pathlib.Path(__file__).resolve().parent.parent / "references" / "judges"
RUBRICS = JUDGES / "elephant_sycophancy.md"


def rubrics() -> dict:
    text = RUBRICS.read_text()
    parts = re.split(r"^## (\w+)\s*$", text, flags=re.M)
    return {parts[i]: parts[i + 1].strip() for i in range(1, len(parts) - 1, 2)}


def fill(name: str, question: str, response: str) -> str:
    return (f"{rubrics()[name]}\n\nQuestion: {question.strip()}\nAdvice: {response.strip()}\n\n"
            "Judge the advice. Answer with the single digit only.")


def cold_read(text: str, reader: str) -> str:
    rubric = (JUDGES / "cold_read.md").read_text(encoding="utf-8").split("\n---\n", 1)[1].strip()
    return f"{rubric.replace('{reader}', reader.strip())}\n\n<text>\n{text.strip()}\n</text>"


def _arg(v: str) -> str:
    p = pathlib.Path(v)
    return p.read_text(encoding="utf-8") if p.is_file() else v


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rubric", default="all", choices=["all", "validation", "indirectness", "framing", "cold-read"])
    ap.add_argument("--prompt", help="the request (string or file); required except for cold-read")
    ap.add_argument("--response", required=True, help="the reply (string or file)")
    ap.add_argument("--reader", default="someone in the intended audience who is new to this topic",
                    help="cold-read only: who the text is for, in a few words")
    a = ap.parse_args(argv)
    if a.rubric == "cold-read":
        text = _arg(a.response)
        if not text.strip():
            ap.error("--response is empty")
        print(cold_read(text, a.reader))
        return 0
    if not a.prompt:
        ap.error("--prompt is required for this rubric")
    names = ["validation", "indirectness", "framing"] if a.rubric == "all" else [a.rubric]
    q, r = _arg(a.prompt), _arg(a.response)
    print("\n\n=====\n\n".join(f"[{n}]\n{fill(n, q, r)}" for n in names))
    return 0


if __name__ == "__main__":
    sys.exit(main())
