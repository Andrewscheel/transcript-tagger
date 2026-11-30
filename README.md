# Transcript tagger

A small Python tool that reads customer service transcripts (voice and chat sessions with a virtual agent) and tags each one with a summary, an intent, an optional second intent, a disposition and a sentiment. It calls the Claude API, checks every reply against a strict schema, retries a bad reply, and scores the tags against an answer key I wrote.

I built it to get hands-on with the Claude API and structured output, and to practice and build on my Python experience. My background is conversational AI tuning (NLU, IVA and chatbot work), so the labels, the transcript patterns and the definitions come from that work.

This is a learning project on synthetic data. Please read the Limits section before drawing any conclusions from the scores.

## What it produces

For each transcript, one JSON object:

| Field | Values |
|---|---|
| summary | one short sentence |
| intent | order_status, billing_dispute, account_access, service_outage, cancel_service, plan_change, product_question, no_match, agent |
| secondary_intent | one of the intents above (not no_match or agent), or null |
| disposition | resolved, escalated, exited_bot, queue_transfer, exited_queue |
| sentiment | positive, neutral, negative |
| sentiment_reason | one short sentence |

Results are written to `results.json` (used by the scorer) and `results.csv` (one row per call, for reading in a spreadsheet).

## How it works

```
generate_transcripts.py -> data/T101..T120.json + data/labels.csv
tagger.py               -> results.json + results.csv
score.py                -> match rates against labels.csv
compare_runs.py         -> how much sentiment changes between runs
```

- `generate_transcripts.py` builds 20 synthetic transcripts from a plan (intent, disposition, channel, difficulty, style, twist for each call) and writes the answer key, `data/labels.csv`, from the same plan.
- `tagger.py` loads each transcript, formats it as plain text, sends it to Claude Haiku with a prompt that defines every label, and parses the reply.
- The reply is validated with a pydantic model. Intent, disposition and sentiment must be in their allowed lists, the secondary intent cannot be no_match or agent, and an unexpected extra key is an error. The allowed values are built from the same lists the prompt uses, so the prompt and the validator cannot drift apart.
- An invalid reply is retried up to 3 times with the same prompt. I did not add the error text to the prompt on a retry, because that would change the prompt and make results harder to compare.
- `score.py` compares intent, secondary intent and disposition with the answer key and prints every mismatch. A call missing from the results counts as a miss.
- `compare_runs.py` takes any number of saved results files and reports the calls whose sentiment changed between runs, with how many runs agreed.

## Architecture

[Architecture diagram (PDF)](docs/architecture.pdf). Claude drew the diagram at my request. I made multiple edits.
- adding arrows going back and forth from the Python processes and the Claude API
- organizing and grouping the functions within the Python scripts
- organizing the layout
- Colouring each part

## Running it

Built and run with Python 3.12. Set up a virtual environment and install the requirements.

Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

macOS or Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Create a `.env` file in the repo root (it is git-ignored):

```
ANTHROPIC_API_KEY=your-key-here
```

Then (use `python3` on macOS or Linux if `python` is not available):

```
python tagger.py                      # tags every transcript in data/
python score.py                       # scores results.json against data/labels.csv
python score.py --labels data/labels_fail_test.csv --results runs/results_r5.json
python score.py --help
python compare_runs.py runs/results_r1.json runs/results_r2.json runs/results_r3.json
```

Only the Windows commands have been tested. The macOS and Linux lines are the standard equivalents.

`LIMIT` at the top of `tagger.py` sets how many transcripts to tag (use a small number while testing, `None` for all).

## Results

On the final prompt, the scored fields match the answer key on all 20 transcripts: intent 20/20, secondary intent 20/20, disposition 20/20.

Sentiment has no answer key, so it is not scored. I ran the tagger 5 times on the same 20 transcripts. Intent, secondary intent and disposition were identical on every call in every run, and each run scored 20/20. Sentiment changed on 4 of 20 calls (T103, T106, T107, T116), all calls with mixed signals, such as a calm but firm complaint or a customer who is frustrated mid-call and thanks the agent at the end. This measures stability, not accuracy.

The scorer is tested against `data/labels_fail_test.csv`, an answer key with deliberate errors, and against `data/results_missing_test.json`, a results file with a missing call. It also reproduces the two real errors from the first tagger run (T108 and T111) when pointed at `archive/results_v1.json`.

## Design decisions

- Closed lists for intent, disposition and sentiment, defined in the prompt and enforced by the schema.
- A second intent is only for a separate request. Details that complete the main request (an account ID, an order number, confirming a change) are not a second intent. A separate question, such as asking the price, is.
- `agent` is the intent only when asking for a person is the customer's only request. `no_match` covers silence and input that matches nothing.
- Disposition separates `escalated` (handed to a live agent, no team named) from `queue_transfer` (routed to a specific named team, department or queue). A colleague counts as a live agent.
- Channel (voice or chat) is metadata on the transcript, not something the tagger guesses.
- Transcripts are mostly written in the style of a scripted IVA (16 of 20), with re-prompts, canned phrases and fixed flows. The other 4 are in a more natural LLM style, as a control. The first batch came out too smooth and LLM-like, so I supplied real IVA patterns and the generator was changed to follow them.
- Retries use the same prompt, up to 3 attempts.
- Extra keys in a reply are an error, so a drifting output format is noticed.

Relabels made while building (all in `generate_transcripts.py`): T111 and T112 became plan_change with a product_question secondary, because a price question is its own intent; T119 and T120 use no_match and agent instead of a placeholder.

## Limits

- The data is synthetic: 20 transcripts generated with Claude from a plan covering the intents, dispositions and scenarios I specified. Real logs are messier and carry metadata that these transcripts lack.
- The prompt was tuned on the same 20 calls it is scored on. The 100% is a development score. It shows the pipeline works, not that the tagger is 100% accurate on new data.
- Sentiment is unscored and unstable on boundary cases. The sentiment definitions are short and have no rule for mixed sessions.
- T119 was edited by hand (its final customer turn contradicted the silent-caller scenario it was meant to test).
- T112 contains a likely virtual agent bug (the bot did not give the cost). I kept it as a minor case.
- The retry path has only been tested with simulated failures. No real invalid reply has been seen. The 5 stability runs (100 replies) were made before validation and retries existed, so I checked them against the schema afterwards and all 100 passed. The one full run made after validation and retries were added (20 replies) needed no retry.
- Summaries are not scored, and numbers in them are repeated as written in the transcript.
- One model (Claude Haiku) and one prompt. I did not compare models or prompts.

## AI-assisted coding

I used Claude as a tutor and reviewer.

- I wrote `tagger.py`, `score.py`, `compare_runs.py`, `stats.py`, `hello_llm.py` and `pandas_example.py` myself. For the main scripts I started from skeletons with TODO comments, and Claude reviewed my code, explained errors and answered Python questions. Claude also explained concepts such as pydantic and argparse with small examples that I then adapted.
- Claude wrote `generate_transcripts.py` to get the first transcripts for the tagger to parse. I specified the intents, dispositions, channels and difficulty cases, reviewed the output, and changed the generator rules when the transcripts were not realistic (see below).
- The prompt and the label definitions are mine. The answer key comes from the plan I specified and approved, and the relabels are my decisions. Each change came from reading the results, and each is described below.

## Some of the decisions I made during the build

These are some of the points where I questioned the first version, changed direction or fixed a design problem. The list is not complete. I include it because it shows the critical thinking behind the project, not only the code.

- Rejected the first batch of transcripts as too smooth and LLM-like, and supplied real IVA patterns: no-match re-prompts, personalized greetings, scripted retention and troubleshooting flows, `[no_input]` callers and callers who only say "agent".
- Added the `agent` intent and redefined `no_match` to cover silence.
- Asked for channel to be metadata and for shorter transcripts.
- Diagnosed T119 as a bad transcript and proposed removing its last customer turn.
- Proposed splitting escalated from queue_transfer, and added that a colleague is a live agent.
- Proposed the rule that entering an order or account number is not a second intent.
- Decided a price question is its own intent and relabelled T111 and T112.
- Judged T112 a bot bug and triaged it as minor.
- Renamed the labels column to `disposition`.
- Added a stability test for sentiment and a scorer with failure cases.
