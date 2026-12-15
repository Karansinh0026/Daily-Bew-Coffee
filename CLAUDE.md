# CLAUDE.md

Instructions and context for AI coding tools working in this repo.

## What this is

A take-home assignment for a made-up D2C coffee brand, "Daily Brew".

- **Part B (mandatory):** make the "Brew Buddy" support assistant cheaper without making
  answers worse, and prove it with measured numbers against the given baseline.
- **Part C:** a "Where is my order?" internal tool for the support team.
- **Part A is out of scope. Do not build it.**

**Source of truth:** `assignment.pdf` at the repo root. It is gitignored and stays local.
If this file and the PDF disagree, the PDF wins. Ask the user about anything else.

## Way of working (follow strictly)

1. Work one phase at a time. Before building anything, give a short plan and **wait for the
   user's OK**.
2. After each phase, show how to run it and how to check it works, then **stop**.
3. If the spec is ambiguous, **ask**. Don't assume.
4. **Never make up** results, token counts, latencies, prices or scores. Every number in the
   README must come from a real run or a cited price page. If a value is unknown, leave it
   blank and say so.
5. The user must defend every line in a live code review. Keep code simple and explainable:
   plain functions, standard library first, no clever abstractions.

## Stack

- Python 3.13 (3.10+ should work) and SQLite (Python's built-in `sqlite3`).
- **Part B:** plain Python scripts, no web framework.
- **Part C:** one Streamlit app.
- **LLM provider:** Groq. The API key, model names and per-token prices are read from `.env`
  at the repo root. Never hard-code them.
- **Add no other frameworks or libraries without asking the user first.**

## Structure

```
.
├── CLAUDE.md          # this file
├── README.md          # setup in under 5 minutes, results table, choices, next steps
├── AI_NOTES.md        # written by the user (AI mistakes caught, decisions against the AI)
├── .env.example       # template for .env (no secrets; prices + FX rate with sources)
├── requirements.txt
├── .gitignore
├── ai-logs/           # exported AI session transcripts
├── part_b/
│   ├── kb/            # one entry per file: kb-001.yaml ... (id / topic / text lines)
│   ├── eval/          # questions.txt, expected.md, scores.md (good/bad + reasons)
│   ├── baseline.py    # starter code; we implement call_llm (+ 3 marked one-line changes)
│   ├── improved.py    # cheaper version (order-status handover + BM25 top-3 retrieval)
│   ├── chat_app.py    # customer-facing Streamlit chat over improved.answer() (user-approved)
│   └── results_*.json # raw outputs written by the scripts (committed)
└── part_c/
    ├── data/          # orders.csv (1,000 rows), tickets.csv (generated, committed)
    ├── grow_data.py   # fixed-seed generator for data/*.csv (keeps the given rows)
    ├── app.py         # logic (SQLite, search, flags, reply templates) + Streamlit UI in main()
    └── test_app.py    # unittest: search, flags, replies, generated data
```

**No shared code between part_b and part_c.** Each part is self-contained and runs from inside
its own folder, so relative paths like `kb/` and `data/` are relative to that folder. Load
`.env` from the repo root (one level up).

## How to run

```bash
# one-time setup (repo root)
python -m venv .venv
.venv\Scripts\activate          # Windows; macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env          # then fill in GROQ_API_KEY, the 3 prices, USD_TO_INR

# Part B
cd part_b
python -c "import baseline; print(baseline.answer('How do I make cold brew at home?'))"  # smoke test
python baseline.py              # needs eval/questions.txt -> results_baseline.json
python improved.py              # -> results_improved.json
streamlit run chat_app.py       # chat page (each message = 1 Groq call, except order-status)

# Part C
cd part_c
python grow_data.py             # optional: regenerates data/*.csv (same output every run, seed 42)
streamlit run app.py            # opens http://localhost:8501
python -m unittest -v           # 17 tests
```

## Conventions

- Read and write files as UTF-8 (`encoding="utf-8"`). Questions include Hinglish.
- Fixed random seeds for any generated data, so reruns give the same output.
- Use the token counts from the provider's response, never estimate them.
- Latency excludes time spent waiting on rate-limit retries.
- Keep comments short and useful: explain *why*, not *what*.
- Raw model outputs are saved to files and committed, so results can be checked.

## Decisions so far (agreed with the user)

- **Model:** `openai/gpt-oss-120b` on Groq for both baseline and improved. It is a reasoning
  model: the reasoning comes back in `message.reasoning`, not in `content`. Don't set
  `temperature=0` (Groq recommends 0.5–0.7 for reasoning models). Use Groq's defaults for
  temperature and reasoning effort in both scripts.
- **Groq SDK** with `max_retries=0`. `call_llm` retries 429s itself, using the `retry-after`
  header, at most 5 times, and gives up if the wait is over 120 s.
- **Only three lines of the starter changed outside `call_llm`**, all marked `# changed:`:
  1. `answer()` subtracts `last_wait_s`, so latency is only the successful request.
  2. `answer()` adds a `cached_input_tokens` field, set by `call_llm`.
  3. The `json.dump` call opens its file with `encoding="utf-8"`, because Windows cp1252 can't
     write ₹.
- **Prompt caching:** Groq caches repeated prompt prefixes automatically for gpt-oss-120b and
  bills them at about 50% less. Cached tokens are a subset of `input_tokens`. Cost formula:
  `((input − cached) × P_in + cached × P_cached + output × P_out) / 1M`.
- **Prices** are in USD per 1M tokens (input, cached input, output), with a separate
  `USD_TO_INR`. They were looked up online on 2026-12-14 and are recorded with their sources in
  `.env.example`: $0.33 / $0.17 / $0.71 from Groq's gpt-oss-120b model page, and ₹92.19 per USD
  from Frankfurter (ECB). Never type a price without a source.
- **improved.py retrieval uses BM25 keyword search in plain Python.** No embeddings, no model
  downloads and no new packages (the user's decision). Hinglish works through a small,
  hand-written word map (`din` → `days`, and so on). It imports `call_llm` and the starter
  `SYSTEM_PROMPT` from baseline.py and adds one thing: a short **persona rule** inserted just
  before the KB section (greet, introduce itself as Brew Buddy, say what it helps with, reply to
  thanks, no greeting in every reply). The user asked for this after "who are you" got "I'm not
  sure". Facts still come only from the KB, and the starter's safety and "not sure" rules are
  unchanged. The baseline prompt is untouched.
- **Only the files the assignment asks for.** No extra helper scripts in the repo. Checks and
  table calculations are run as one-off scripts, and the formula is documented in the README.
- **The KB deliberately does not cover** bulk or corporate orders, physical stores,
  international shipping, or packaging recyclability. These gaps are for the
  "KB can't answer" eval question, so don't add entries on them.

- **Part B scores:** scored by Claude at the user's request, applying `expected.md` strictly,
  with a reason per answer in `eval/scores.md`. Say so wherever the scores are reported. The user
  reviews them. Result: baseline 12/15, improved 12/15 (improved's second run, after the persona
  rule; its first run scored 11/15).
- **Part C data:** `grow_data.py` uses seed 42 and keeps the 4 given orders and 2 given tickets.
  996 new orders cover 2026-08-01 to 2026-11-26. Order IDs follow time (before the given rows
  they count down from DB10230, after them they count up from DB10235). Prices are the same as
  Part B's KB. The data snapshot is about 2026-11-26 18:00.
- **Part C flags:** "shipped >7 days" uses `created_at`, because there's no `shipped_at`. That
  can flag a day or two early but never misses an order. The "as of" date defaults to the data
  snapshot day (end of day) and can be changed in the sidebar. "Repeat customer" means more than
  1 open ticket.
- **Part C code:** `app.py` keeps the logic as plain functions and the UI in `main()`, which runs
  only under `streamlit run`, so `test_app.py` (stdlib unittest) imports the logic directly. Data
  goes from CSV into in-memory SQLite at startup. `order_id` is the PRIMARY KEY (unique index),
  with indexes on `awb` and on `(customer_phone, created_at)`. Replies are templates, never an
  LLM, and never promise refunds or dates (a test checks this).

- **Part B chat page:** the user approved one exception to "Part B is plain scripts".
  `part_b/chat_app.py` is a Streamlit chat over `improved.answer(question, history)`.
  - **Chat memory:** the last 3 exchanges go into the user message, with earlier replies trimmed
    to 300 characters. The previous question is added to the retrieval query.
  - **The eval calls `answer(question)` with no history,** so measured results are single-question.
  - **It is customer-facing:** show only the answers, never tokens,
  costs, KB ids or raw errors (the user asked for this). Errors are printed to the terminal, and
  the customer sees a polite retry message. `baseline.py` and `improved.py` stay plain scripts.
  Streamlit was already installed for Part C.
- **README numbers** come only from `part_b/results_*.json`, `part_b/eval/scores.md`, the run
  logs and the 1-lakh benchmark (two runs, reported as ranges). After rerunning Part B, recompute
  with the snippet in the README and update the table, the text and the per-question notes
  together. `AI_NOTES.md` is written by the user. Don't fill it in.

## Don'ts

- Don't build Part A.
- Don't edit the 5 KB entries given in the PDF (kb-001 to kb-005) or the given sample
  orders and tickets. Only add to them.
- Don't throw away or restructure the starter `baseline.py`. Only implement `call_llm`.
- Don't put labels, numbers or comments in `eval/questions.txt`. Every line is sent to the model
  as a question. Labels and types go in `eval/expected.md`.
- Don't commit `.env`, API keys or `assignment.pdf`.
- Don't use an LLM in Part C. Suggested replies come from templates.
- Suggested replies must never promise refunds or specific delivery dates.
- Don't add frameworks or libraries without asking.
- Don't make up numbers (see "Way of working" item 4).
