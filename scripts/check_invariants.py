#!/usr/bin/env python3
"""check_invariants: did a revision keep the facts?

    python3 check_invariants.py before.md after.md          # report; exit 1 if facts were dropped
    python3 check_invariants.py before.md after.md --json
    python3 check_invariants.py before.md after.md --cut short --allow "Windows build was not tested"

Compares two drafts and lists what the revision dropped or added among the things a style pass
must not change:

  numbers      digits and number words with their units ("600-second", "70-75%", "2 million")
  code         inline `code` spans and fenced code blocks (exact text)
  links        URLs and markdown link targets
  names        capitalized names, ALLCAPS terms, identifiers (snake_case, camelCase, dotted.names)
  quotes       quoted strings
  negations    sentences whose meaning depends on not / never / no / without (content-word match)
  caveats      sentences admitting that something was not run, not tested, skipped, unverified or
               known to be broken ("The migration was not run against production data.")
  hedges       sentences carrying may / might / could / probably / usually / often ... (content-word match)

Dropped numbers, code, links or caveats are errors (exit 1). With --cut short or core, dropped numbers,
code and links are listed as cuts to confirm instead, because shortening removes them by design; a dropped
caveat is still an error. With --cut lossless, dropped names and quotes are errors too. --allow TEXT marks a drop that contains TEXT as intended. Dropped names, quotes, negations and hedges are
warnings: a style pass may legitimately remove a generic hedge, but every removal should be a choice.
Standard library only.
"""
from __future__ import annotations

import argparse
import json
import re
import sys

NUM_WORDS = r"(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|twenty|thirty|forty|fifty|hundred|thousand|million|billion|dozen|half)"
UNIT = r"(?:\s?(?:%|percent|ms|s|sec|seconds?|minutes?|mins?|hours?|days?|weeks?|months?|years?|gb|mb|kb|tb|rows|requests|users|messages|x|times))?"
NEG = re.compile(r"\b(not|never|no|none|nothing|nobody|neither|nor|without|cannot)\b|n't\b", re.I)
HEDGE = re.compile(r"\b(may|might|could|probably|possibly|perhaps|usually|often|typically|generally|likely|unlikely|"
                   r"sometimes|some|most|almost|roughly|about|approximately|around|seems?|appears?)\b", re.I)
_TESTISH = r"(?:tests?|checks?|suites?|specs?|steps?|builds?|benchmarks?|jobs?)"
_NOT = r"(?:not|never|n't)"
CAVEAT = re.compile("|".join([
    # "was not run", "hasn't been tested", "isn't verified yet"
    rf"{_NOT}\s+(?:yet\s+|been\s+|be\s+|actually\s+|fully\s+){{0,3}}(?:re-?)?"
    r"(?:tested|verified|checked|measured|benchmarked|reproduced|confirmed|validated|tried)\b",
    rf"\b(?:was|were|been|be|have|has|had)\s?{_NOT}\s+(?:yet\s+|been\s+|actually\s+)*(?:re-?)?run\b",
    # "I didn't run", "couldn't test"; not "doesn't confirm", which describes the subject
    rf"\b(?:(?:did|could|can|have|has)\s?{_NOT}|unable\s+to)\s+"
    r"(?:yet\s+|actually\s+)?(?:re-?)?(?:run|test|verify|check|benchmark|reproduce|validate|try)\b",
    r"\b(?:untested|unverified|unconfirmed|unmeasured)\b",
    r"\bwithout\s+(?:running|testing|verifying|checking)\b",
    rf"\b{_TESTISH}\b[^.;]{{0,60}}\b(?:is|are|was|were|still|currently)\s+(?:\w+\s+)?(?:ignored|skipped|disabled|failing|flaky|broken)\b",
    rf"\b(?:ignored|skipped|disabled|failing|flaky)\s+(?:\w+\s+){{0,2}}{_TESTISH}\b",
    r"\bonly\s+(?:been\s+)?(?:tested|verified|checked|run)\b", r"\b(?:tested|verified|checked)\s+only\b",
    r"\bknown\s+(?:issues?|limitations?|bugs?|problems?)\b",
    r"\bno\s+(?:automated\s+)?(?:tests?|test\s+coverage)\s+(?:for|cover|yet)\b",
]), re.I)
STOP = set("""a an the and or but of in on at to from by with for as is are was were be been it its this that these
those you your we our they their he she his her i my me not no never if then than so do does did can will would should
could may might must have has had just also very more most some any all each""".split())


def _sentences(text: str) -> list[str]:
    t = re.sub(r"```.*?```", " ", text, flags=re.S)
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n", t) if s.strip()]


def _caveat_sentences(text: str) -> list[str]:
    """Sentences that carry a caveat. Hard-wrapped lines are joined first, so a wrapped caveat stays whole."""
    t = re.sub(r"```.*?```", "\n\n", text, flags=re.S).replace("’", "'")
    t = re.sub(r"\n[ \t]*(?:#|//|\*|--)[ \t]+(?=[a-z])", " ", t)     # a comment line that continues the one above
    t = re.sub(r"\n(?!\s*\n|\s*(?:[-*+|#>]|\d+[.)])\s)", " ", t)
    return [s for s in _sentences(_clean(t)) if CAVEAT.search(s)]


def _cw(s: str) -> set[str]:
    return {w for w in re.findall(r"[a-z][a-z'-]{2,}", s.lower()) if w not in STOP}


def _clean(text: str) -> str:
    t = re.sub(r"(?m)^#{1,6}\s+", "", text)                          # headings first ("## 2. Fix ...")
    t = re.sub(r"(?m)^\s*(?:[-*+]|\d+[.)])\s+", "", t)              # list markers, incl. "1."
    t = re.sub(r"(\*\*|\*)(?=\S)(.+?)(?<=\S)\1", r"\2", t)         # * / ** emphasis (not _, to keep snake_case)
    t = re.sub(r"(?<![\w])__(?=\S)(.+?)(?<=\S)__(?![\w])", r"\1", t)
    return t


def _fence_lines(text: str) -> list[str]:
    out = []
    for f in re.findall(r"```[^\n]*\n(.*?)```", text, flags=re.S):
        out += [ln.strip() for ln in f.splitlines() if ln.strip()]
    return out


def extract(text: str) -> dict:
    raw = text
    fences = _fence_lines(text)
    text = _clean(text)
    body = re.sub(r"```.*?```", " ", text, flags=re.S)
    code = re.findall(r"`([^`\n]+)`", body)
    plain = re.sub(r"`[^`\n]+`", " ", body)
    links = re.findall(r"https?://[^\s)>\]]+", text) + re.findall(r"\]\(([^)]+)\)", text)
    nums = []
    for m in re.finditer(rf"(?<![\w.:/])(\d[\d,.]*(?:\s?[-–]\s?\d[\d,.]*)?{UNIT}|{NUM_WORDS}{UNIT})(?![\w])", plain, re.I):
        v = m.group(0).lower().replace("–", "-").replace(" ", "").rstrip(".,")
        if re.fullmatch(r"(ones?|half)", v) or (          # too common as pronoun/determiner; also "the two"
                re.fullmatch(NUM_WORDS, v) and re.search(r"\b(?:the|these|those)\s+$", plain[:m.start()], re.I)
                and not re.match(r"\s+\w", plain[m.end():])):
            continue
        nums.append(v)
    names = set()
    for s in _sentences(plain):
        toks = re.findall(r"[A-Za-z][\w.+#-]*", s)
        for i, t in enumerate(toks):
            t = t.rstrip(".")
            if t.lower() in ("e.g", "i.e", "etc", "vs"):
                continue
            if re.fullmatch(r"[A-Z]{2,}[\w-]*", t) or re.search(r"[a-z][A-Z]|_|\.\w", t) or (i > 0 and t[:1].isupper() and t.lower() not in STOP):
                names.add(t)
    quotes = re.findall(r"[\"“]([^\"”\n]{3,80})[\"”]", plain)
    sents = _sentences(text)
    caveats = _caveat_sentences(raw)
    negs = [s for s in sents if NEG.search(s)]
    hedges = [s for s in sents if HEDGE.search(s)]
    return {"numbers": nums, "code": code + fences, "links": links, "names": sorted(names),
            "quotes": quotes, "negations": negs, "hedges": hedges, "caveats": caveats}


def _sentence_kept(s: str, pool: list[str], thresh: float = 0.5) -> bool:
    """A negated/hedged sentence counts as kept if some sentence in pool with the same marker shares
    at least `thresh` of its content words."""
    c = _cw(s)
    if not c:
        return True
    return any(len(c & _cw(p)) / len(c) >= thresh for p in pool)


def compare(before: str, after: str, allow: list[str] | None = None, cut: str = "trim") -> dict:
    """allow: substrings of drops that are intended. cut: the level the user asked for (CUT_LEVELS)."""
    b, a = extract(before), extract(after)
    out = {}
    for k in ("numbers", "code", "links", "names", "quotes"):
        lb, la = b[k], a[k]
        a_norm = {re.sub(r"\s+", " ", x).lower() for x in la}
        b_norm = {re.sub(r"\s+", " ", x).lower() for x in lb}
        dropped = sorted({x for x in lb if re.sub(r"\s+", " ", x).lower() not in a_norm})
        added = sorted({x for x in la if re.sub(r"\s+", " ", x).lower() not in b_norm})
        if k in ("names", "code"):   # kept if the text still appears anywhere (e.g. moved out of backticks)
            a_text = re.sub(r"\s+", " ", after.lower())
            dropped = [x for x in dropped if re.sub(r"\s+", " ", x.lower()) not in a_text]
        if k == "numbers":           # kept if its digits survive ("600 seconds" -> "600-second")
            a_text = after.lower().replace(" ", "")
            a_digits = set(re.findall(r"\d[\d,.]*\d|\d", after))
            dropped = [x for x in dropped if x not in a_text and
                       not (re.findall(r"\d[\d,.]*\d|\d", x) and all(dg in a_digits for dg in re.findall(r"\d[\d,.]*\d|\d", x)))]
        out[k] = {"dropped": dropped, "added": added}
    for k in ("negations", "hedges"):
        out[k] = {"dropped": [s for s in b[k] if not _sentence_kept(s, a[k])],
                  "added": [s for s in a[k] if not _sentence_kept(s, b[k])]}
    # A caveat may be reworded a lot ("is ignored and was not run" -> "wasn't run"), so match it loosely.
    out["caveats"] = {"dropped": [s for s in b["caveats"] if not _sentence_kept(s, a["caveats"], 0.34)],
                      "added": [s for s in a["caveats"] if not _sentence_kept(s, b["caveats"], 0.34)]}
    allowed = [x.lower().replace("’", "'").strip() for x in allow or [] if x.strip()]
    out["allowed"] = []
    for k in KINDS:
        hit = [x for x in out[k]["dropped"] if any(y in x.lower().replace("’", "'") for y in allowed)]
        out[k]["dropped"] = [x for x in out[k]["dropped"] if x not in hit]
        out["allowed"] += [f"{k}: {x}" for x in hit]
    soft = ("numbers", "code", "links") if cut in ("short", "core") else ()
    hard = ("numbers", "code", "links", "caveats") + (("names", "quotes") if cut == "lossless" else ())
    out["cuts"] = sum(len(out[k]["dropped"]) for k in soft)
    out["errors"] = sum(len(out[k]["dropped"]) for k in hard if k not in soft)
    out["warnings"] = sum(len(out[k]["dropped"]) for k in ("names", "quotes", "negations", "hedges") if k not in hard)
    out["cut"] = cut
    return out


CUT_LEVELS = ("lossless", "trim", "short", "core")
KINDS = ("caveats", "numbers", "code", "links", "names", "quotes", "negations", "hedges")


def render(res: dict, brief: bool = False) -> str:
    strict = res.get("cut") == "lossless"
    lines = [f"INVARIANTS errors={res['errors']} (dropped numbers/code/links/caveats{'/names/quotes' if strict else ''}), "
             f"warnings={res['warnings']} (dropped {'' if strict else 'names/quotes/'}negations/hedges)"]
    if strict and res["warnings"]:
        lines.append("  lossless: check that each sentence below still has its meaning somewhere in the revision")
    if res.get("cuts"):
        lines[0] += f", cuts to confirm={res['cuts']} (numbers/code/links)"
    if res["caveats"]["dropped"]:
        lines.append("  LOST CAVEAT: the reader will no longer know this. Put it back, or pass --allow and tell the user.")
    for k in KINDS:
        d, ad = res[k]["dropped"], res[k]["added"]
        if not d and not (ad and not brief):
            continue
        if d:
            lines.append(f"  DROPPED {k}: " + " | ".join(x[:90] for x in d[:8]))
        if ad and not brief and k in ("numbers", "code", "links", "names"):
            lines.append(f"  added {k}: " + " | ".join(x[:90] for x in ad[:8]))
        elif ad and k in ("numbers", "names"):
            lines.append(f"  ADDED {k} (check it is not invented): " + " | ".join(x[:60] for x in ad[:6]))
    if res.get("allowed"):
        lines.append("  removed on purpose (tell the user): " + " | ".join(x[:100] for x in res["allowed"][:12]))
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("before")
    ap.add_argument("after")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--cut", choices=CUT_LEVELS, default="trim", help="how much content the user allowed to go (default: trim)")
    ap.add_argument("--shorten", dest="cut", action="store_const", const="short", help="same as --cut short")
    ap.add_argument("--allow", action="append", metavar="TEXT", help="a drop containing TEXT is intended (repeatable)")
    a = ap.parse_args(argv)
    texts = [open(p, encoding="utf-8").read() for p in (a.before, a.after)]
    for p, t in zip((a.before, a.after), texts):
        if not re.search(r"\w", t):
            print(f"check_invariants: {p} is empty, so nothing was checked", file=sys.stderr)
            return 2
    res = compare(*texts, allow=a.allow, cut=a.cut)
    print(json.dumps(res, indent=2) if a.json else render(res))
    return 1 if res["errors"] else 0


if __name__ == "__main__":
    sys.exit(main())
