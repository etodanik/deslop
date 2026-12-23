---
name: deslop
description: Run a revision pass that takes the fingerprints of LLM-generated prose ("slop") from a draft, using findings from corpus linguistics and psycholinguistics on how AI text differs from human text. Use when the user asks to de-slopify, de-AI, humanize, "make this sound less like ChatGPT", tighten or shorten a draft that reads as machine-written, or run a slop pass on text (their own draft, something you just wrote, a PR description, a code comment, interface copy). Not for detecting authorship or judging whether someone used AI.
---

# De-slop pass

Instruction-tuned LLMs write in one register no matter what they are asked for: noun-heavy, dense, impersonal, evenly paced, positive and neutral, with a small set of favored words and sentence shapes. Humans vary their writing with genre, audience and mood. Readers pick up on that missing variation. Banned words are a small part of it.

This pass brings the text closer to what a skilled human would write **in this genre for this reader**. It does not swap synonyms. A synonym swap just gives you a new kind of slop.

Decide what the text should say before you polish how it says it. In five weeks of real use, the passes that failed had mostly good sentences: the page was still too long, out of order, or built on terms its reader had never met. The scanner can't see any of that.

Evidence for every rule below is in `references/research.md`. The full pattern catalog with rewrite moves is in `references/patterns.md`. Per-genre targets are in `references/register.md`. Every tool and flag, with the evidence for each, is in `references/tools.md`.

## When the user asks for a pass

### 1. Fix the target before touching the text

Settle these first. Ask only if you can't infer them.

- **Genre and medium**: Slack message, README, essay, fiction, academic abstract, cover letter, docs, PR description, interface copy, code comment. Read the matching section of `references/register.md`. Register drives everything else. Some "slop" features are correct in some genres: nominalizations belong in an abstract, and "palpable" can be fine in a novel.
- **Voice anchor**: if the user has supplied their own writing, or the surrounding document has human-written parts, run the scanner on that and treat its profile as the target. Text written to match a real human sample ends up much closer to human style than text generated from a topic alone.
- **Reader**: who opens this, what they already know, and what they need to do or understand afterwards. Write it down in one sentence, because the content step and the cold read both use it.
- **Intensity**: `light` (lexicon, clichés, formatting), `standard` (default: the content step, then sentence grammar and rhythm), `deep` (may also rebuild the whole text in a new order). Default to `standard`.
- **Cut level**: how much of the content may go. It's separate from intensity, and you pass it to the re-scan as `--cut`.

  | Level | What goes | Use it when they say |
  |---|---|---|
  | `lossless` | Nothing. Only the wording changes, and every fact, example and qualification stays. | "lossless", "don't cut anything", "keep everything"; always with `light` |
  | `trim` (default) | Repetition, padding, and lines that tell this reader nothing. Every real point stays. | nothing about length, or "cut the fluff" |
  | `short` | Also whole points this reader can do without: edge cases, mechanics, history, extra examples. Aim to lose at least a quarter. | "shorter", "simplify", "tighten", "concise" |
  | `core` | Everything except the main point and what it can't be understood or acted on without. Usually half or less is left. | "core", "bare minimum", "minimalistic", "dramatically shorter" |

  A level the user names wins over these cues, and so does a target like "100 words". The level overrides every other cutting instruction in this file, including the padding and aside rules, so never go past it. At `trim`, name the points you would cut at `short` in the report and leave them in. At `short`, keep an exception the reader is likely to need, such as who can lift a limit. At `core`, drop a limit unless most readers will hit it. Status caveats (step 3) survive at every level.
- **Whose text it is**: in a draft you or another model wrote, cut and reorder freely. In the user's own writing, keep their wording and their points, and at `trim` cut only plain repetition and padding. If you can't tell who wrote it, treat it as the user's.
- **Invariants**: facts, numbers, names, claims, code, quotes and links stay unchanged. Never invent anecdotes, opinions, data or first-person experience to make text "sound human". If a passage needs a concrete example the source lacks, mark it `[example needed]`. Don't fabricate one.

### 2. Scan

Save the original to a file first. Every later check compares against it.

```bash
python3 scripts/slop_scan.py draft.md --agent --self claude --genre chat --prompt question.txt
```

`--agent` prints only the flagged metrics, durable checks first. It quotes the offending sentences by number and names the `references/patterns.md` section with the fix. `--self` names your own model family (`claude`, `gpt` or `gemini`) and lists the tells of that family found in the text. In an A/B test, revisers with `--self` cut their own family's tells from 6.2 to 1.5 per answer, and a blind judge rated the revisions more human-sounding (3–1). Without it the tells stayed (6.2 → 6.2). `--prompt` adds `request_fit`: whether the reply restates or recaps the question, and its length against human answers to similar questions. Omit `--prompt` when there's no request.

`--genre` takes `chat`, `code` (agent output, status updates), `pr`, `comment`, `ui`, `docs`, `email`, `essay`, `academic`, `fiction` or `marketing`. If the scanner exits with "no words to scan", the path is wrong. It isn't a clean result.

Under about 100 words the metrics are noisy. `sentence_length`, `sentence_openers`, `specificity`, `pronouns`, `noun_stacks` and a single own-family tell fire on almost anything that short, so go by your own reading. Don't swap out ordinary words ("when a", "while") only because they are listed.

Then **read the text yourself** for what the scanner can't see: empty claims, summary paragraphs, fake balance, unearned profundity. For advice or emotional replies, check sycophancy with `scripts/judge_prompt.py --rubric validation` (and `indirectness`) in a fresh subagent. Both rubrics agree with ELEPHANT's labels at κ ≥ 0.80.

Optional, with `deslop/.venv`: `.venv/bin/python scripts/deep_scan.py draft.md` gives Biber Dimension 1 (a durable register score), semantic redundancy (restatement, in chat and advice) and the least surprising sentences (cut candidates). Every flag, metric, reference value and the evidence for each tool is in `references/tools.md`. Treat the numbers as prompts to look closer, not as a grade.

### 3. Settle the content

Skip this at `light`. Otherwise go through the draft with your one-sentence reader in mind, before changing any wording:

1. **Say the main point in one sentence.** If you can't, the draft has no center yet. Find it in the source, or ask.
2. **Cut to the level.** At `lossless`, cut nothing. At `trim`, cut what is said twice or says nothing. At `short`, also cut what this reader doesn't need: edge cases, internal mechanics, history, a second example of the same thing, facts that are true but don't serve the main point. At `core`, start from the main point alone and add back only what the reader would misunderstand or be unable to act without. Cut whole points, not a few words from each.
3. **Put the rest in an order the reader can follow.** Start with the situation they recognize, then what happens, then the rule or exception. A process reads best as its own sequence ("it opens, the run waits, someone answers"). A list of true statements with nothing connecting them is the usual failure.
4. **Explain every term this reader hasn't met**, at first use, or drop it. If the source never defines a term, don't guess: leave it and list it in the report. Compressed text sometimes has to get longer here. That's fine at `lossless` and `trim`. At `short` and `core`, drop the term instead if you can.
5. **Test every claim and every line.** Cut leftovers from the working conversation, descriptions of what the reader can already see, and clever asides (`references/patterns.md` 1.8–1.12). If a plain sentence still makes the reader ask why, how or which, answer it there. For each claim, ask what it says in plain words and where it comes from. Rewrite it if you can't restate it. If the source is available and doesn't support it, cut it or mark it `[source?]`. The facts check only compares two drafts, so a claim that was invented in the first one passes.

If the draft already does all this, leave the content alone and say so. Good text needs few edits, and returning it unchanged is a valid result.

**Never cut silently**: anything saying that something was not run, not tested, skipped, unverified, or known to be broken. Shorten the sentence but keep the fact. If it really has to go, tell the user.

### 4. Revise, outermost layer first

Work top-down. Fixing the paragraph structure often clears up the sentence-level problems too.

1. **Padding**. Cut preambles ("Great question", "In today's fast-paced world"), recap paragraphs ("In summary..."), throat-clearing, restated questions, and closing offers ("Let me know if..."). Replace abstract claims with the specific fact, number, name or example the text already contains, or flag one as missing. Cut generic "balanced" caveats, but never the status caveats in step 3.
2. **Structure**. Break up uniform paragraphs. Don't make every list three items long. Don't bullet what should be prose, and don't bold every other phrase. Use headings only where the genre uses them. Don't end every section with a takeaway line.
3. **Sentence grammar.** This is the strongest evidence-backed layer:
   - Turn **present participial tails** (", highlighting...", ", ensuring...", ", leaving...") into finite clauses or separate sentences, or delete them. They run at 2–5× the human rate.
   - Turn **nominalizations** back into verbs with real agents: rewrite "the implementation of caching led to a reduction in latency" as "caching cut latency". They run at 1.5–2× the human rate.
   - Rewrite **"that"-clauses as subject** and **"It is X that..."** frames.
   - Break up **phrasal coordination stacks** ("X, Y, and Z" noun lists in every sentence).
   - Write **clausal links** a human would use: *because*, *but*, *so*, *if*, *when*, *although*. Avoid stacking *Additionally / Moreover / Furthermore*. LLM text uses fewer causal and contrastive conjunctions, and uses the ones it has more repetitively.
   - Vary **word order**: front an adverbial now and then, ask a question, write a fragment where the genre allows it. Don't put every sentence in canonical subject-verb-object order.
4. **Rhythm**. Human prose has more length variation than LLM prose. The main difference is a long right tail: occasional long, well-built sentences (skew 1.1 vs 0.2–0.45). Get variation by letting some sentences run long, not by inserting short ones. **A short sentence has to add new content**: an event, a fact, a number, a name ("The deploy failed at 3am."). Never write a short sentence that only echoes or judges the previous one:
   - stranded-auxiliary ellipsis: "Most POSTs aren't." "A rising one isn't."
   - gnomic maxims: "A new key protects nothing." "None of this fixes itself." "Tools matter less than people think."
   - bare-deictic verdicts: "Check your script for this." "That matters."

   These imitate variation without adding information, and in this repo's evals the pass itself wrote every one of them. Fold the content into the neighboring sentence instead ("…which isn't true of most POST endpoints"). `metric: echo_fragments`
5. **Lexicon**. Prefer the short word ("use" for "utilize"), but keep the field's standard term and explain it if needed ("idempotent", not "can be sent again"). Simplifying isn't dumbing down. Current models average 5.2–5.6 letters per word against 4.9 for humans. Call each thing by one name throughout. Cut intensifiers such as "incredibly" and "absolutely". Replace flagged words (see the list in `references/patterns.md`) with the **plainest accurate word**, or delete them. Write "look at" for "delve into", "use" for "leverage" and "shows" for "a testament to". Restore the involved-register words LLMs under-use where they fit: *I/we/you*, sensory and mental verbs (*see, hear, think, feel, guess*), modals of possibility (*might, could, would*), stance markers (*probably, I think, frankly*), contractions in informal genres.
6. **Punctuation and formatting**. Fix uniform comma-and-period punctuation. Use the parenthesis, semicolon, colon or question mark where it fits naturally. Keep em dashes rare (one per several paragraphs at most). Pick straight or curly quotes and use only that style. Don't put emoji in headings.

### 5. Guard against overcorrection

A de-slopped text that is uniformly casual, uniformly short, or littered with forced "I" and contractions is just slop in another register. Check that:

- Formal genres stay formal: remove the *generic* density there, not *all* density.
- Edits are uneven across the text. Humans aren't consistent, so don't apply every rule to every sentence.
- Long reference answers keep their navigation. In the A/B, the blind judge preferred the version that kept scannable lists and labeled sections for long answers (4–2), even though the other version sounded more human. Dissolve lists in short chat replies, not in an overview someone will scan.
- Length matches the ask. Current Claude answers run about 2× a human's for the same question, and in the A/B neither reviser shortened them. If `request_fit` shows the reply far above the human median for its kind of question, cut whole points instead of trimming words, or suggest doing so if the level doesn't allow it.
- Turning bullets into prose hasn't produced "X, Y, and Z" lists in every sentence. That was the most common regression in the evals (`evals/`). Keep a bullet list when the items really are separate, or rank and relate the items instead of listing them.
- You haven't stripped every question mark and parenthesis. Humans use more of both than current models do (Graphite: parentheses 7.7 vs ≤0.9 per 1k). In this repo's evals, the pass removed all questions from all eight replies.
- You haven't fixed repetition by cycling synonyms. Current models already vary wording *more* than humans (MTLD 127–154 vs 85.6). Call one thing by one name.
- Rhythm hasn't gone flat, and it hasn't been faked. Cutting words often leaves uniform 12–18-word sentences, and the obvious fix (adding punchy short ones) yields echo fragments. Re-check `sentence_shape` and `echo_fragments`: the target is `echo_fragments = 0` and some long sentences, not a high CV.
- You haven't added new pet words, like "honestly", "here's the thing" or "look,", which are already second-generation slop.
- Meaning is preserved. `--before` runs the facts check; read its warnings too, since a dropped negation can flip a claim.

### 6. Re-scan and check facts

```bash
python3 scripts/slop_scan.py revised.md --before draft.md --self claude --genre chat --cut trim
```

It exits 1 if the revision lost a caveat, number, code span or link, or if the text isn't shorter at `short` or `core`. At those two levels, dropped numbers, code and links are listed as cuts to confirm instead of errors. At `lossless`, dropped names and quotes are errors too, and you have to account for every warning. Confirm a deliberate removal with `--allow "text from the dropped item"`.

**Check first, publish second.** Read the result before you post, push, send or edit anything live, and never put the scan and the publishing step in one command.

The re-scan lists what you fixed, what's still flagged, what's **newly** flagged, which tells of your family the revision *added*, and a facts check: dropped caveats, numbers, code and links are errors, and dropped names, negations and hedges are warnings (`scripts/check_invariants.py draft.md revised.md` runs the facts check alone). Fix the new problems and run it again, at most twice. Watch for substitution: when the A/B revisers removed their own tells, participial tails rose (3.6 → 5.4 per 100 sentences), so check `--durable` after fixing `--self` hits. Stop fixing your own tells once the model fingerprint is in the human range (Opus 5 likeness about 0.3 or lower; `-m model_fingerprint`). Don't run a separate tells-only pass after that point: on 8 held-out answers one already took likeness below human (−0.24), and a second pass cut the remaining tells (1.5 → 0.1) but lost precision ("votes of importance" → "votes", "one of the most common" → "a common"). A blind judge preferred the single-pass version 5–0.

### 7. Cold read

You know what the text means, so you can't tell whether it says it. If the revision explains something to a reader who is new to it (docs, specs, articles, long PRs, a dense comment or caption), hand it to a fresh subagent that has seen neither the draft nor the source:

```bash
python3 scripts/judge_prompt.py --rubric cold-read --response revised.md --reader "an engineer new to this project"
```

Pass the output on as the whole prompt. The reader says what the text taught it and quotes what it couldn't follow. Compare its summary with your main point from step 3, fix what matters for that point, and re-scan. Weigh TAUGHT and ORDER most. A cold reader lists undefined terms even in good text, so explain the ones your real reader wouldn't know and leave the rest, or the text will swell. Captions, comments and interface copy have the least room: fix what misleads, then stop. Skip this for chat replies, routine PRs, and text you barely changed. One round is normally enough. If the reader still misses the main point, go back to step 3, because better sentences won't fix it. If you can't start a subagent, reread the text sentence by sentence against the same questions, and tell the user nobody read it cold.

### 8. Report

Always start with one line saying what was run and the length, for example "Cut level `short`, scanned before and after, cold read done, 603 → 410 words." Say "no cold read" when you skipped it. If you edited after the cold read, say that too. If you edited by hand without the scanner, say that instead. Never call a text deslopped when the pass didn't run. Then, briefly:

- which points you cut or moved, so the user can object, and any caveat you removed,
- what changed by layer (e.g. "cut 2 recap paragraphs; 9 participial tails → finite clauses; 6 own-family tells removed"),
- anything flagged but left alone on purpose (genre-appropriate),
- any `[example needed]` markers the author should fill in, and any fact the check flagged that you removed on purpose.

Return the revised text in full unless the user asked for a diff or suggestions only.

## When you are the author

If you are drafting something the user will ship under their name, apply steps 3 and 4 while drafting: write the specific claim first, use verbs over nouns, vary length, and don't recap. It's cheaper than cleaning up afterward.

## Principles

- **Prefer checks that age well.** `--durable` runs only checks whose direction held for every model in both Graphite (web articles, 9 models) and ELEPHANT (advice replies, 9 models from 7 vendors): word length, participial tails, importance flags, tradeoff dodges, triads, the model fingerprint and length relative to the request (`--prompt`). Lexical diversity holds for frontier closed models only. Word lists, punctuation, formatting and sentence-shape tells depend on the model or the genre. Genre devices (questions, recaps, enumeration, ellipsis in conversation) aren't slop by frequency, so judge them against the request.
- **Trust the validated metrics most.** The full evidence, by corpus and by model, is in `references/research.md`. Some tells belong to one model family: intensifiers to Gemini, echo fragments to Claude, tradeoff dodges to GPT. Classic phrases like "it's important to note" now mostly catch older models and human SEO prose.

- **Register over vocabulary.** Word lists change between models and between releases ("delve" has already dropped as models were retuned). The grammatical and rhetorical profile is more stable, and it's what experts notice.
- **Variation is the target.** No single feature value is "human". Human text varies widely, while LLM text stays in a narrow band. Aim for the range the genre allows.
- **Specificity beats style.** The fastest way to make text read as human is to make it say something particular, so name the thing. Cut any sentence that could appear in a thousand other documents.
- **Don't fabricate humanity.** Adding fake experience, fake opinions or fake typos is deception, not editing.
