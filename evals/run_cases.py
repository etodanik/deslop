#!/usr/bin/env python3
"""run_cases: regression cases taken from how deslop failed and succeeded in real use.

    python3 evals/run_cases.py                      # check the scripts against recorded good and bad revisions
    python3 evals/run_cases.py --export DIR         # write each draft and its request, to run the skill on
    python3 evals/run_cases.py --grade DIR          # grade DIR/<id>.md, revisions made by the skill

Cases live in evals/cases/cases.json (invented text) and evals/cases/private/*.json (real text, gitignored).
Each has a draft, a revision that failed ("bad"), one that worked ("good"), and rules both are graded by:
allow (intended drops), max_ratio (words after / before), min_similarity, must_match and must_not_match (regexes).

The default run checks two things. The rules must pass the good revision and reject the bad one, where the
rules can tell. The scripts must exit 0 on the good one, and nonzero on the bad one where scripts_catch_bad
is true. Most of these failures are about content, so scripts_catch_bad is usually false: those are for the
content step and the cold read, and the "judge" question has to be answered by a reader.
"""
import argparse
import contextlib
import difflib
import io
import json
import pathlib
import re
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import slop_scan as ss  # noqa: E402

CASES = ROOT / "evals" / "cases"


def load() -> list[dict]:
    files = [CASES / "cases.json", *sorted((CASES / "private").glob("*.json"))]
    return [c for f in files for c in json.loads(f.read_text(encoding="utf-8"))["cases"]]


def n_words(t: str) -> int:
    return len(ss.Doc(t).words)


def grade(c: dict, text: str) -> list[str]:
    """Rule violations of a revision. An empty list is a pass."""
    text = text.replace("’", "'")
    if not n_words(text):
        return ["empty revision"]
    out = []
    ratio = n_words(text) / n_words(c["before"])
    if c.get("max_ratio") and ratio > c["max_ratio"]:
        out.append(f"length {ratio:.2f}x of the draft, limit {c['max_ratio']}x")
    if c.get("min_similarity"):
        sim = difflib.SequenceMatcher(None, c["before"].split(), text.split()).ratio()
        if sim < c["min_similarity"]:
            out.append(f"similarity {sim:.2f} to the draft, minimum {c['min_similarity']}")
    out += [f"missing /{p}/" for p in c.get("must_match", []) if not re.search(p, text)]
    out += [f"still has /{p}/" for p in c.get("must_not_match", []) if re.search(p, text)]
    return out


def scan_exit(c: dict, text: str) -> int:
    with tempfile.TemporaryDirectory() as d:
        b, a = pathlib.Path(d, "b.md"), pathlib.Path(d, "a.md")
        b.write_text(c["before"], encoding="utf-8")
        a.write_text(text, encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            return ss.main([str(a), "--before", str(b), "--genre", c["genre"]] + (["--shorten"] if c.get("shorten") else [])
                           + [x for t in c.get("allow", []) for x in ("--allow", t)])


def self_check(cases: list[dict]) -> int:
    failed = 0
    for c in cases:
        problems = []
        g = grade(c, c["good"])
        if g:
            problems.append(f"good revision breaks a rule: {g}")
        if not c.get("rules_miss_bad") and not grade(c, c["bad"]):
            problems.append("bad revision passes every rule")
        if c.get("good_exit_ok", True) and scan_exit(c, c["good"]):
            problems.append("scanner rejects the good revision")
        if c.get("scripts_catch_bad") and not scan_exit(c, c["bad"]):
            problems.append("scanner accepts the bad revision")
        failed += bool(problems)
        print(f"{'FAIL' if problems else 'ok  '}  {c['id']}" + "".join(f"\n        {p}" for p in problems))
    # an empty or missing-text file must never look like a clean scan
    with tempfile.TemporaryDirectory() as d:
        e = pathlib.Path(d, "e.md")
        e.write_text("")
        for argv in ([str(e), "--agent"], [str(e), "--before", str(e)]):
            code = 0
            with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
                try:
                    code = ss.main(argv)
                except SystemExit as x:
                    code = x.code
            ok = code == 2
            failed += not ok
            print(f"{'ok  ' if ok else 'FAIL'}  empty file {'with --before' if '--before' in argv else 'scan'}")
    print(f"\n{len(cases)} cases, {failed} failed")
    return 1 if failed else 0


def export(cases: list[dict], out: pathlib.Path) -> int:
    for c in cases:
        d = out / c["id"]
        d.mkdir(parents=True, exist_ok=True)
        (d / "draft.md").write_text(c["before"], encoding="utf-8")
        req = c["request"] + f"\nGenre: {c['genre']}. Reader: {c['reader']}.\n"
        if c.get("source"):
            req += f"\nSource material:\n{c['source']}"
        (d / "request.txt").write_text(req, encoding="utf-8")
    print(f"wrote {len(cases)} cases to {out}")
    return 0


def grade_dir(cases: list[dict], d: pathlib.Path) -> int:
    failed = 0
    for c in cases:
        f = d / f"{c['id']}.md"
        if not f.exists():
            print(f"MISSING  {c['id']}")
            failed += 1
            continue
        text = f.read_text(encoding="utf-8")
        problems = grade(c, text)
        failed += bool(problems)
        print(f"{'FAIL' if problems else 'ok  '}  {c['id']}  {n_words(c['before'])} -> {n_words(text)} words"
              + "".join(f"\n        {p}" for p in problems) + f"\n        judge: {c['judge']}")
    print(f"\n{len(cases)} cases, {failed} failed the rules. The judge questions need a reader.")
    return 1 if failed else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--export", type=pathlib.Path, metavar="DIR")
    ap.add_argument("--grade", type=pathlib.Path, metavar="DIR")
    a = ap.parse_args(argv)
    cases = load()
    if a.export:
        return export(cases, a.export)
    if a.grade:
        return grade_dir(cases, a.grade)
    return self_check(cases)


if __name__ == "__main__":
    sys.exit(main())
