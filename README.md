# deslop

deslop is a Claude skill that revises a draft to remove the fingerprints of LLM-generated prose. Its rules come from corpus-linguistics and psycholinguistics research comparing human and model text, and they were checked against three public corpora in which humans and models answered the same prompts.

The research behind it is in [`references/research.md`](references/research.md).

## Example

A client email in Claude's default style (228 words, 3 Claude tells) opens like this:

> I wanted to reach out with an important update on your website launch. We're now targeting **March 17** instead of the original March 3 date, a delay of two weeks.
>
> The reason for the delay is that the payment provider's API review is taking longer than we anticipated. Because secure payment processing is a critical part of the site, we can't go live until the review is complete.

After one pass (132 words, 0 Claude tells, no facts dropped):

> Your website launch will slip two weeks, from March 3 to March 17. The payment provider's API review is taking longer than we planned, and we can't go live with payments until it's done.

## Install

Copy this folder into your skills directory:

```bash
cp -r deslop ~/.claude/skills/deslop
```

Then ask Claude to "deslop this", "make this sound less like AI", or "run a slop pass" on a draft.

## How much it cuts

Say how much content may go, for example "deslop this, lossless" or "deslop to the core":

| Level | What goes |
|---|---|
| `lossless` | nothing; only the wording changes |
| `trim` (default) | repetition, padding and lines that tell the reader nothing |
| `short` | also whole points this reader can do without |
| `core` | everything but the main point and what it needs to make sense |

Lines like "this was not tested" stay at every level.

For example, here is an office email (120 words):

> Our office library now has a booking page. You can use the booking page to book any book in the library. Before this, people wrote their name on a paper list by the door, and the list was often lost.
>
> To book a book, open the page, find the title and press Book. You have two days to pick it up from the shelf by the kitchen. After two days the booking ends and the next person gets it. For example, a book booked on Monday is held until Wednesday.
>
> You can have three books at a time. Marta in Facilities can raise that limit if you need more for a project. The page has not been tested on phones.

At `trim` (107 words), the repetition goes and every fact stays:

> You can now book any book in the office library on its new booking page. Before this, people wrote their name on a paper list by the door, and the list was often lost.
>
> To book, open the page, find the title and press Book. You have two days to pick the book up from the shelf by the kitchen before it goes to the next person, so a book booked on Monday is held until Wednesday.
>
> You can have three books at a time. If you need more for a project, Marta in Facilities can raise that limit. The page has not been tested on phones.

At `core` (39 words), only what people need to borrow a book is left:

> You can now book office library books on the new booking page. Pick them up from the shelf by the kitchen within two days, or they go to the next person. The page has not been tested on phones.

## Compared with other approaches

Most de-slop skills hand the model a list of things to avoid and ask for a rewrite. Without a check, the rewrite often swaps one tell for another: in this repo's tests, a Claude reviser left every Claude tell in place (6.2 per answer before and after) until a check listed them sentence by sentence. deslop scans each pass before and after, and it makes its tell lists from data you can regenerate as models change. In Graphite's data, 55–72% of a model family's tells turn over between releases.

Plain-language standards such as Simple English and ISO 24495 fit text to one format. That's right for documents that must meet a standard, but uniform prose is a model signal too: human sentence lengths have a long tail that current models lack. deslop aims for the range a good human writer shows in the genre instead.

## The pass

1. Pick the genre and reader (chat, email, docs, pull request, code comment, interface copy, essay, academic, fiction, marketing).
2. Scan the draft. The scanner lists each problem with the sentence it's in, the reviser's own model-family tells, and the reply's length against the question.
3. Settle the content: find the main point, cut what this reader doesn't need, put the rest in order, explain unfamiliar terms, and check that each claim means something and has a source.
4. Revise from the outside in: padding, structure, sentence grammar, sentence length, word choice, punctuation.
5. Re-scan against the original. This lists new flags, tells the revision added, and dropped facts. Losing a line like "this was not tested" fails the check, and so does a longer text when you asked for a shorter one.
6. For longer explanations, have a fresh agent read the result cold and say what it couldn't follow.
7. Stop once the text is in the human range. A second tells-only pass made answers worse in a blind test (5–0).

`SKILL.md` has the full workflow.

## Tools

The core tools need only Python 3:

```bash
python3 scripts/slop_scan.py draft.md --agent --self claude --genre chat --prompt question.txt
python3 scripts/slop_scan.py revised.md --before draft.md --self claude --genre chat
python3 scripts/slop_scan.py revised.md --before draft.md --cut short --genre pr
python3 scripts/check_invariants.py draft.md revised.md
python3 scripts/slop_scan.py --list
```

The optional extras need a Python 3.12 venv with spaCy, torch, transformers and sentence-transformers in `.venv`. They are `deep_scan.py` (Biber Dimension 1, semantic redundancy, GPT-2 surprisal), `--spacy` parser metrics, and `judge_prompt.py` (sycophancy rubrics for a judge subagent).

`references/tools.md` lists every flag and metric with the evidence for it.

## Files

| Path | Contents |
|---|---|
| `SKILL.md` | the workflow Claude follows |
| `references/` | pattern catalog, genre targets, tool reference, research notes, judge rubrics, derived data |
| `scripts/` | scanner, facts checker, model-based tools, tell miner |
| `evals/` | validation scripts, A/B tests, before/after samples, regression cases from real use (`python3 evals/run_cases.py`), the bench viewer |
| `examples/` | hand-written before/after caricatures |
| `sources/` | papers and raw datasets (local only; see `sources/MANIFEST.md`) |

## Evidence

The rules come from Reinhart et al. (2025), Terčon & Dobrovoljc (2025), Clark, Martin & Mahowald (2026), Graphite's "AI Tells" (2026), HC3 (Guo et al. 2023) and ELEPHANT (Cheng et al. 2026). `references/research.md` lists every source with its numbers, including which checks held across every model generation and which ones flipped.

## Licensing

The skill's code and docs are released under the MIT License (see [`LICENSE.md`](LICENSE.md)). `references/data/` includes Graphite measurements under CC BY 4.0, with credit. `evals/` includes short excerpts from HC3 (Guo et al. 2023, CC BY-SA 4.0) and ELEPHANT (Cheng et al. 2026, CC0) for the bench and the judge check. `sources/raw/` and `sources/papers/` hold third-party text for local analysis only. Don't redistribute them.
