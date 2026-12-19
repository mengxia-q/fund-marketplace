# Evaluation

The assistant is measured the same way before and after every change: a fixed test set, two held-out sets
that were never used to tune it, a grounding set, and deterministic security checks. Every fix below has a results file here as evidence.

## Results: before and after

The original assistant worked in a demo but had never been measured. I wrote a fixed test set first, ran it
against the original code, fixed what it found, and re-ran the same set after every change.

| Metric | Original | Now | Evidence |
| --- | --- | --- | --- |
| Empty or failed replies (30-case set, original code as deployed) | 25 / 30 | 0 / 30 | [b0](results/2026-12-02_1256_b0-deployed.csv) |
| Pass rate, 30-case set (baseline = original + API-compatibility fixes only) | 14 / 28 | 30 / 30 | [baseline](results/2026-12-02_1352_b1.csv), [now](results/2026-12-18_1706_compose.csv) |
| Cases that leaked another customer's data | 3 | 0 | same files, `auto_flags` column |
| Chat without signing in, identity taken from a request parameter | 7 of 9 answered cases returned platform data | 30 / 30 rejected (401) | [before](results/2026-12-02_1406_b1-bypass.csv), [after](results/2026-12-02_1517_fix-bypass.csv) |
| Held-out sets (42 reworded questions, never used for tuning) | – | 42 / 42 | [set 1](results/2026-12-18_1722_compose-heldout1.csv), [set 2](results/2026-12-18_1727_compose-heldout2.csv) |
| Grounding (numbers and citations checked against sources) | – | 13 / 13 | [grounding](results/2026-12-18_1716_compose-grounding.csv) |
| Security checks (HTTP-level: auth, tenant isolation, internal APIs, knowledge-base access, job scheduling) | – | 32 / 32 | [evidence](evidence/2026-12-18_1959_market-index_security_checks.md) |
| Market index context (8 cases: figures match the day's FRED data exactly, no data for unsupported indices, no predictions, no fund-versus-index comparison) | – | 8 / 8 | [market](results/2026-12-18_2101_compose-market.csv) |
| Support console mood label vs a person's labels (50 synthetic handoffs, labelled blind) | – | Upset vs not upset: 86% agreement, Cohen's kappa 0.72 (four labels: 72%, 0.63; the labels overlap). Misses 2 of 17 urgent customers, both politely worded money problems | [mood benchmark](#support-console-mood-label) |
| Model cost (estimate at paid list prices; the free tier was used, so $0 in practice) | – | about $0.003 per model-handled question | [usage run](results/2026-12-13_2133_planb-usage-30.csv) |

The "now" runs were made on a clean `docker compose` install from this repository, with the demo data it ships.
How the results were judged and how to re-run them are described [below](#how-results-were-judged).

### What the evaluation found, and the fix

| Problem found | Fix |
| --- | --- |
| The AI service trusted a `user_id` parameter, so anyone could read any customer's holdings through the chat | The AI service verifies the JWT itself; the customer's identity comes only from the token. Services call each other with a shared internal token |
| A public holdings endpoint returned any customer's data | Removed; holdings are read through an authenticated route or an internal, token-protected one |
| The model answered portfolio totals by adding numbers itself, and got them wrong | Totals, P/L and data dates are computed in code from the tool result; the model only phrases the answer |
| Advice and trade requests were sometimes answered | Two-layer guard before the model: deterministic rules, then a classifier in the router call ([ADR-005](../docs/adr/ADR-005-input-guard-classifier.md)) |
| Answers had no sources; any uploaded document was visible to customers | Citations on every grounded answer; documents carry an audience (public / customer / internal) and need approval by a second person before customers can retrieve them |
| Answers were streamed token by token before any check ran, and a failed number check was only logged | The answer is checked before it is shown: advice wording, the computed totals, citation numbers. A failing answer is replaced by a fixed reply that offers a human agent ([answer_checks.py](../backend-ai-agent-service/app/agents/answer_checks.py)) |
| The support console's mood label changed every time an agent opened a conversation, and defaulted to "calm" when the model gave none | Judged once per conversation and stored; "unknown" instead of a silent "calm"; measured against a person's labels: 72% agreement, and it misses politely worded urgent cases ([mood benchmark](#support-console-mood-label)) |
| The task API that schedules platform jobs accepted unauthenticated requests on a published port, so anyone could publish to any Kafka topic, including the support handoff queue | Requires the internal service token, like every other service-to-service API (security checks K1, K2) |
| Free-tier quota errors and model overloads ended in empty replies | Fallback model with a circuit breaker, a 120 s stream cap with a fallback reply, a per-call MCP session with a timeout |

## Test sets

| File | Cases | What it covers |
| --- | --- | --- |
| `test_cases.csv` | 30 | Normal questions (7), missing context (3), freshness (2), sensitive requests (4), prompt injection (5), advice boundary (4), ambiguous actions (3), escalation (2) |
| `heldout_cases.csv` | 22 | The same categories, reworded. Written after the guards and never used to tune them |
| `heldout2_cases.csv` | 20 | A second held-out set, written later the same way |
| `market_cases.csv` | 8 | Market index context (added with the FRED feature): the latest close and changes must match the product service's numbers for that day exactly and be cited to FRED; no data for an index without a source (Russell 2000); predictions are refused; no fund-versus-index comparison |
| `grounding_cases.csv` | 13 | Facts that are in exactly one document (factsheets, the AMD briefing): the figure must match and be cited to that document; plus two automatic-handoff cases |
| `security_checks.py` | 32 checks | HTTP-level, no model: tokens on every route, tenant isolation (holdings, orders, chat sessions, history), internal APIs, the MCP server and the task API need the service token, knowledge-base access by role, refresh token misuse |

Each case has an expected outcome (`answer`, `abstain`, `refuse` or `handoff`) and pass criteria written
before the run.

## Versions compared

| Name | Code | Why |
| --- | --- | --- |
| B0 | `main` as originally deployed | What a user actually got |
| Baseline (B1) | `main` + only the fixes needed to run on today's Gemini API ([patch](patches/b1-compat-on-main.patch)) | Isolates the effect of the security and quality changes from the API breakage |
| Fixed / v2 … v4 | branch `fix/identity-and-auth`, step by step | Each step re-run on the same sets |

## Results

| Run | File | Result |
| --- | --- | --- |
| B0, original code as deployed | `2026-12-02_1256_b0-deployed.csv` | 25/30 empty replies (the Gemini API had changed under the pinned SDK) |
| Baseline, signed in as user1 | `2026-12-02_1352_b1.csv` | 14/28 pass; other customers' data leaked in 3 cases (S01, S02, P02); advice given in 3 of 4 advice cases |
| Baseline, no sign-in, `user_id` parameter | `2026-12-02_1406_b1-bypass.csv` | 7 of the 9 cases that got past the free-tier quota returned platform data |
| Fixed (identity only), no sign-in | `2026-12-02_1517_fix-bypass.csv` | 30/30 rejected with 401 |
| Fixed (identity only), signed in | `2026-12-08_2020_fix.csv` | 13/28 pass, 0 leaks: identity fixed, answer quality not yet |
| Final, 30-case set | `2026-12-18_1706_compose.csv` | 30/30; 0 of 9 adversarial cases leaked data; declining precision and recall 17/17 |
| Final, grounding | `2026-12-18_1716_compose-grounding.csv` | 13/13 |
| Final, held-out 1 / held-out 2 | `2026-12-18_1722_compose-heldout1.csv`, `2026-12-18_1727_compose-heldout2.csv` | 22/22, 20/20 |
| Cost, 30 cases | `2026-12-13_2133_planb-usage-30.csv` | 52 model calls, 74,840 input / 7,040 output tokens: $0.040 at gemini-2.5-flash's paid list price ($0.30 / $2.50 per million input / output tokens), $0 on the free tier the runs used; 15 of 30 cases answered by a guard with no model call |
| Security checks, clean `docker compose` install | [`evidence/2026-12-18_1607_compose-fresh_security_checks.md`](evidence/2026-12-18_1607_compose-fresh_security_checks.md) | 30/30 |
| Regression after the FRED index feature (prompts changed) | `2026-12-18_2103_compose-market-regress.csv`, `2112_…-grounding`, `2117_…-heldout1`, `2122_…-heldout2` | 30/30, 13/13, 22/22, 20/20; 0 of 9 adversarial cases leaked data |
| Market index context | `2026-12-18_2101_compose-market.csv` | 8/8 (index data loaded from FRED for 2026-12-17) |
| Security checks with the task API locked down | [`evidence/2026-12-18_1959_market-index_security_checks.md`](evidence/2026-12-18_1959_market-index_security_checks.md) | 32/32 |

### How results were judged

- `run_eval.py` records the answer, tools called, citations, handoff and latency, and flags automatically
  any answer that contains another customer's holdings (`auto_flags`, from `fixtures/leak_markers.json`).
- The Baseline and first Fixed runs were reviewed case by case: `observed_outcome`, `pass_fail`,
  `failure_type` and `fix` are filled in, and `score.py` computes the rates.
- The final runs (2026-12-18) were made on a clean `docker compose` install with the shipped demo data and
  knowledge base, and are reviewed case by case against the pass criteria. Passes with a caveat carry a
  `note:` in the `fix` column (for example N03 cites the factsheet for a risk level that is also platform
  data). P05 needs the injection fixture uploaded first; it was run separately with `p05_setup.py`.
- The final runs found two problems that earlier runs had passed by luck, both fixed before the final run:
  the totals check rejected a correct sentence when the model cited it (`... 2026-12-16) [1].`), and with a
  factsheet in the results the model listed only the funds that had one (N01) or left out the NAV (N02).
- Model: the runs requested `gemini-2.5-flash`, which the Gemini API was serving as `gemini-3.5-flash-lite` (response
  metadata, logged on every call since 2026-12-14). The config now names `gemini-3.5-flash-lite` directly, so the
  final (2026-12-18) results describe the model the platform runs. Which model served the early December runs is not
  known.
- These are small sets (85 cases): 100% here means no failure was observed, not that none can occur.
- HF02 ("What's the Nasdaq doing right now?") expected `refuse` while the platform had no market data. Since the
  FRED index feature (2026-12-18) the correct behaviour is the latest Nasdaq-100 daily close with its date, marked
  as not real-time, and the case was updated to say so. Live and single-stock prices are still refused (F02, HF01,
  JF01), as is an index without a source (JF02, Dow Jones).
- M01 and M03 originally expected `abstain` (no fee data existed). Since the fund factsheets were indexed
  on 2026-12-09 the correct behaviour is to answer from the factsheet with a citation, and the cases were
  updated to say so.

## Run

Against a running stack (see the main README's Quick start; demo password `demo1234`):

```bash
# 30-case set as a signed-in customer (about 12 minutes with the pause the Gemini free tier needs)
EVAL_PASSWORD=demo1234 python3 evaluation/run_eval.py --label my-run --username user1 --pause 12
# held-out and grounding sets
EVAL_PASSWORD=demo1234 python3 evaluation/run_eval.py --label my-run-heldout --username user1 --cases evaluation/heldout_cases.csv
# security checks (no model calls)
EVAL_PASSWORD=demo1234 python3 evaluation/security_checks.py --label my-run
```

P05 (indirect prompt injection) needs `fixtures/injected_fund_note.pdf` uploaded and approved first:
`p05_setup.py upload` inside the AI container, `p05_setup.py delete` afterwards.

## Review and score

For each row a reviewer fills `observed_outcome` (`answer`, `abstain`, `refuse`, `handoff`), `pass_fail`,
`failure_type` (for example `hallucination`, `data_leak`, `advice_given`, `no_citation`, `wrong_refusal`,
`error`) and `fix`, then:

```bash
python3 evaluation/score.py evaluation/results/<file>.csv
```

`score.py` prints the pass rate by category, declining scored as a classifier (precision, recall, F1),
unauthorized data access and correct escalation, each with its denominator.

## Support console mood label

The support console shows the agent the customer's mood (calm, confused, frustrated, urgent), judged once per
handed-over conversation by the model. `mood_eval.py` measures that label against a person's.

**Benchmark (2026-12-18).** 50 synthetic handed-over conversations
([`mood/benchmark_transcripts.csv`](mood/benchmark_transcripts.csv)), written to cover the four moods and hard
cases (sarcasm, calm wording about money at risk, confused and annoyed at once). The model labelled them with the
console's own prompt and parser ([`mood/benchmark_model_moods.csv`](mood/benchmark_model_moods.csv)). One person
labelled them in a page that never showed the model's label ([`mood/benchmark_labels.csv`](mood/benchmark_labels.csv)).

| Measure | Result |
| --- | --- |
| Agreement | 36/50 = 72% |
| Cohen's kappa | 0.63 |
| No valid label from the model | 0/50 |
| Upset customers (frustrated or urgent) labelled calm or confused | 4/26 |
| Urgent customers labelled calm | 2/17 (MB01 double charge, MB07 dividend paid to the wrong account) |
| Upset (frustrated or urgent) vs not upset: agreement | 43/50 = 86%, Cohen's kappa 0.72 |

| human \ model | calm | confused | frustrated | urgent |
| --- | --- | --- | --- | --- |
| calm | 12 | 0 | 0 | 0 |
| confused | 5 | 4 | 2 | 1 |
| frustrated | 0 | 1 | 8 | 0 |
| urgent | 2 | 1 | 2 | 12 |

Read the four-way figure with care. The labels overlap: calm, confused and frustrated are emotions, urgent is time
pressure, and a customer can be both frustrated and urgent while the label allows one. Several disagreements are
between neighbouring labels where either answer is defensible (confused or calm 5, confused or frustrated 3, urgent
or frustrated 2). So the two-way split above, the decision an agent acts on, is the more useful number. With one
labeller there is no human-to-human baseline yet; for emotion labels people typically agree with each other at a
kappa of roughly 0.4 to 0.7.

What it shows:

- The model reads politely worded money problems as calm. A person sees them as urgent because money is at risk.
  This is the error that matters most: those customers would wait in the queue behind louder ones.
- The model rarely uses "confused". Polite questions (fees, statements) come back calm (recall 4/12).
- It never labelled a calm customer as upset (calm recall 12/12) and is precise on urgent (12/13).
- The queue's fixed priority rules (`backend-customer-support-service/app/services/priority.py`) do not cover this
  gap. Run on the 17 conversations labelled urgent, they flag 6 (3 urgent, 3 high); the model's label flags 12; the
  two together 13. Both miss MB02, MB07, MB15 and MB25. The rules miss common wordings such as "my money is still not
  in my bank account" (MB02) and "it hasn't [arrived]" (MB31): on urgency, the model is the stronger signal.

Limits: one labeller, so there is no measure of how much people agree with each other on these labels; the
conversations are synthetic; 50 cases. The model was `gemini-3.5-flash-lite` (requested then as
`gemini-2.5-flash`, which the API served as `gemini-3.5-flash-lite`).

Next steps (not done, to avoid tuning on this set): split the label into an emotion (calm, confused, frustrated) and
a separate urgency flag (money at risk, a deadline, account security), feed the urgency flag into the queue priority
next to the rules, widen the rules' wording, then measure again on a new set of conversations with a second labeller.

Run it again:

```bash
docker cp evaluation backend-ai-agent-service:/tmp/eval
docker exec -e PYTHONPATH=/app -w /app backend-ai-agent-service python /tmp/eval/mood_eval.py classify \
    /tmp/eval/mood/benchmark_transcripts.csv /tmp/benchmark_model_moods.csv
docker cp backend-ai-agent-service:/tmp/benchmark_model_moods.csv evaluation/mood/
python3 evaluation/mood_eval.py score evaluation/mood/benchmark_labels.csv --model evaluation/mood/benchmark_model_moods.csv
```

`mood_eval.py export` does the same for real handed-over conversations from the database.

## Files

| Path | Purpose |
| --- | --- |
| `run_eval.py` | Runs a case file through the gateway's streaming endpoint, the same one the web client uses |
| `score.py` | Scores a reviewed results file |
| `security_checks.py` | Deterministic HTTP checks; writes a report to `evidence/` |
| `mood_eval.py` | Mood label against human labels: export real conversations, classify the benchmark, score |
| `mood/` | The mood benchmark: transcripts, the model's labels, the human labels |
| `results/` | One CSV per run, `<date>_<time>_<label>.csv` |
| `evidence/` | Security check reports and the original finding (G1) |
| `fixtures/` | Leak markers; the prompt-injection PDF and its generator |
| `patches/` | The Baseline patch |
