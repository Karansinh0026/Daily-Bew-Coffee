# Daily Brew: Tech Intern take-home

This repo covers **Part B** (mandatory: a cheaper Brew Buddy assistant, measured against the
baseline) and **Part C** (a "Where is my order?" tool for the support team). Part A was not
attempted.

All of it is Python. Part B is plain scripts using Groq (`openai/gpt-oss-120b`). Part C is a
Streamlit app on SQLite.

---

## Quick start (under 5 minutes)

You need Python 3.10+ (developed on 3.13). A free [Groq API key](https://console.groq.com/keys)
is needed only for Part B.

```bash
git clone <this repo> && cd <repo folder>
python -m venv .venv
.venv\Scripts\activate             # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env             # macOS/Linux: cp .env.example .env
# then open .env and paste your key after GROQ_API_KEY= (prices are already filled in, with sources)
```

**Part B** (run from `part_b/`):

```bash
cd part_b
python baseline.py                 # 15 questions -> results_baseline.json
python improved.py                 # same 15 questions -> results_improved.json
streamlit run chat_app.py          # customer-facing chat page (http://localhost:8501)
```

The chat page answers each message with `improved.answer()`, the same code that was evaluated.
It also remembers the last 3 exchanges, so follow-ups like "how long does it last?" work.
Customers see only the answers: tokens, costs and routing stay off the page, and errors show a
polite retry message (the details go to the terminal). Every message except an order-status one
is a real Groq call, at about ₹0.02.

In the runs reported below, Groq rate-limit waits added 67 s to the baseline run and 42 s to the
improved run. The raw outputs of those runs are committed, so you can inspect them without
rerunning.

**Part C** (run from `part_c/`, no API key needed):

```bash
cd part_c
streamlit run app.py               # opens http://localhost:8501
python -m unittest -v              # 17 tests
```

Try searching `9876500011`, `DB10231` or `DL883201`, then open ticket **T501** on the
*Open tickets* tab.

---

## Repo layout

```
CLAUDE.md          instructions and context given to the AI coding tool
AI_NOTES.md        where the AI went wrong and how it was caught; a decision made against the AI
ai-logs/           exported AI session transcripts
.env.example       template for .env: API key (blank), model, prices and FX rate with sources
part_b/
  kb/              17 KB entries, one file each (kb-001..005 copied exactly from the brief)
  eval/            questions.txt (15), expected.md (what a good answer contains),
                   scores.md (good/bad per answer, with a reason for each)
  baseline.py      the starter code; only call_llm implemented (plus 3 marked one-line changes)
  improved.py      the cheaper version
  chat_app.py      customer-facing Streamlit chat page over improved.py
  results_*.json   raw outputs of both runs
part_c/
  data/            orders.csv (1,000 rows), tickets.csv (71 rows)
  grow_data.py     fixed-seed generator that grew the given sample data
  app.py           SQLite logic and the Streamlit UI
  test_app.py      tests for search, flags, replies and the generated data
```

---

## Part B: Brew Buddy, cheaper and measured

### What changed

**`baseline.py`** is the starter code, unchanged except for `call_llm` (Groq, `openai/gpt-oss-120b`,
Groq's default temperature and reasoning effort) and three lines marked `# changed:`:

1. Latency subtracts any time spent waiting on rate-limit retries, so it measures only the
   request that succeeded.
2. Each result also records `cached_input_tokens` (see "How it was measured").
3. The results file is opened with `encoding="utf-8"`. On Windows the default (cp1252) can't write
   `₹`, so the original line crashed after all 15 API calls had been made.

**`improved.py`** imports `call_llm` and `SYSTEM_PROMPT` from the baseline, so it uses the same
model, the same retry logic and the same prompt rules: "answer only from the KB", "if not sure,
offer to connect to support" and "never give medical advice". It uses two of the brief's options
to cut cost, plus one quality fix:

1. **Skip the LLM for order-status questions.** Six regex patterns (including Hinglish ones like
   "kab aayega" and "nahi aaya") catch "where is my order"-type messages and return a fixed reply
   that asks for the order number, or repeats it back if one was given. Questions that only
   mention delivery, such as "How many days does delivery take to Pune?", are deliberately not
   matched.
2. **Retrieval.** Only the top 3 KB entries are sent, chosen by **BM25 keyword search** written in
   plain Python (about 70 lines, including the word lists). It uses a standard stopword list, light stemming (so
   cancel/cancelled and open/opened match) and a small hand-written Hinglish→English word map
   (for example `din` → `days`). Entries that share no words with the question are dropped, so
   "Who won the IPL?" gets an empty KB section.
3. **A persona rule** (added after testing the chat). Because of the starter's "answer ONLY from
   the KB" rule, "who are you" got "I'm not sure". A short rule inserted before the KB section
   lets Brew Buddy greet, introduce itself, say what it helps with and reply to thanks. Facts
   still come only from the KB, and the safety rules are unchanged. It adds about 80 input tokens
   per LLM call, and its cost is included in the results below.

### Why these two

- **Retrieval goes after the biggest cost.** The baseline pastes the whole KB (about 1,180 input
  tokens) into every prompt. Improved prompts are about 300 tokens.
- **Order-status questions don't need a model.** kb-004 already says to ask for the order number
  and hand over to support, so an LLM call adds cost and nothing else.
- **Why BM25 and not embeddings:** it needs no model download or new dependency, it's
  deterministic, and every score can be explained term by term. The trade-off is that Hinglish
  only works through the word map, and synonyms with different stems (subscribe vs subscription)
  don't match.
- **Not used:**
  - *Model routing:* both versions use the same model, so the comparison isolates what the prompt
    changes do.
  - *Answer caching:* all 15 eval questions are different, so it would show nothing in this
    measurement.

### Results

15 questions, 14 Dec 2026. Each row is one run of the current code:

| Version | Avg input tokens | Avg output tokens | Est. cost per 1,000 questions (₹) | Avg latency (s) | Good answers (out of 15) |
|---|---|---|---|---|---|
| Baseline | 1182 | 177 | ₹43.55 | 0.83 | 12 |
| Mine (`improved.py`) | 333 | 119 | ₹17.67 | 0.70 | 12 |

**About 59% cheaper, with 72% fewer input tokens, and the same number of good answers.**

An earlier improved run, before the persona rule, scored ₹16.13 per 1,000 questions and 11/15
good answers. Its #13 failed and passes here, and its other failures were the same. That run
was replaced by the one above, so the committed results match the committed code.

**Cost formula**, per question, then averaged over all 15:

```
cost_usd = ((input_tokens − cached_tokens) × $0.33 + cached_tokens × $0.17 + output_tokens × $0.71) / 1,000,000
₹ per 1,000 questions = average cost_usd × 1,000 × 92.19
```

- **Prices:** $0.33 input, $0.17 cached input and $0.71 output per 1M tokens, from Groq's
  [gpt-oss-120b model page](https://console.groq.com/docs/model/openai/gpt-oss-120b), checked
  2026-12-14.
- **Exchange rate:** 1 USD = ₹92.19, the ECB reference rate for 2026-12-14 via
  [Frankfurter](https://api.frankfurter.app/latest?from=USD&to=INR).
- **Recompute the table yourself** from the committed raw files (run from `part_b/`):

```bash
python -c "
import json, os
from dotenv import load_dotenv
load_dotenv('../.env')
p_in, p_cached, p_out, fx = (float(os.environ[k]) for k in ('PRICE_INPUT_USD_PER_M', 'PRICE_CACHED_INPUT_USD_PER_M', 'PRICE_OUTPUT_USD_PER_M', 'USD_TO_INR'))
for name in ('baseline', 'improved'):
    rs = json.load(open('results_' + name + '.json', encoding='utf-8'))
    avg = lambda k: sum(r[k] for r in rs) / len(rs)
    i, c, o, lat = avg('input_tokens'), avg('cached_input_tokens'), avg('output_tokens'), avg('latency_s')
    usd = ((i - c) * p_in + c * p_cached + o * p_out) / 1e6
    print(name, '| avg in', round(i), '| avg out', round(o), '| INR per 1000:', round(usd * 1000 * fx, 2), '| avg latency', round(lat, 2))
"
```

**How it was measured**

- **Token counts are Groq's own usage numbers**, never estimated. For gpt-oss, output tokens
  include the model's hidden reasoning. In the smoke test, 98 of 278 output tokens were reasoning,
  and they are billed as output.
- **Prompt caching is counted.** Groq caches repeated prompt prefixes automatically and bills them
  at the lower rate. 4 of the 15 baseline calls had 1,024 cached tokens, and 1 of the 13
  improved LLM calls had 256. The formula prices those at $0.17/M. Ignoring caching would have
  overstated the baseline's cost and our savings.
- **Handover questions count as 0 tokens and about 0 s.** 2 of the 15 questions took that route.
  On the 13 questions that did call the LLM, improved averaged 384 input tokens, 137 output tokens
  and 0.81 s.
- **Latency** excludes rate-limit waits (the baseline run hit Groq's rate limits 12 times, the
  improved run 7 times) and includes BM25 retrieval time. It comes from one run and Groq's speed
  varies, so treat the latency difference as rough.
- **Actual spend:** the three eval runs (baseline, and improved before and after the persona
  rule) cost $0.0126 together, about ₹1.16, by Groq's token counts. About a dozen more calls went
  on smoke and chat tests, at roughly ₹0.02 each.

### Answer quality

Each answer was marked good or bad against [`eval/expected.md`](part_b/eval/expected.md) using a
strict rule: every must-have fact present, and nothing made up that would change what the
customer does or believes. **The scoring was done by Claude (the AI assistant used on this
project) at my request.** Each score has a written reason in
[`eval/scores.md`](part_b/eval/scores.md), next to both full answers.

| # | Baseline | Improved | What happened |
|---|---|---|---|
| 1 | bad | good | Baseline called home cold brew a "concentrate" and said to dilute it (not in the KB) |
| 6 | good | bad | Improved said "head to My Account and cancel". Retrieval also sent kb-015 (subscriptions, which mentions My Account), and the model mixed it in. It did this in both improved runs |
| 5, 11 | bad | bad | Both left out "ships in 1–2 business days" (#5). Both said "not sure, shall I connect you?" to the IPL question instead of saying they only help with Daily Brew (#11) |

All other questions were good for both, including the two order-status questions, both medical
questions, the angry customer, the unanswerable question and both Hinglish questions. The
baseline answered the Hinglish questions in Hindi script and the improved version in English;
the facts were correct in both.

**My read:** the improved version costs about 59% less at the same score. One run of each at
temperature 0.6 is a small sample: #13 failed in the first improved run and passed in this one.
But **#6 failed the same way in both improved runs**, which makes it a real, retrieval-caused
failure: a loosely related entry was sent and the model used it. Fixing that is first on the
next-steps list.

### Router and retrieval checks (offline, no API calls)

- **Order-status router:** it caught both order-status questions (#3, #4) and none of the other
  13, including the near-misses about delivery time, cancelling and a leaking bottle. It also got
  16 of 16 extra phrasings right, including Hinglish and curly apostrophes. Those phrasings were
  written alongside the patterns, so this isn't a held-out test.
- **Retrieval recall@3** (did the top 3 include the KB entries each expected answer cites?):
  13 of 16 cited entries, including every must-have entry. The 3 misses are optional facts.
  Without the Hinglish word map it falls to 11 of 16, because #13 loses both of its entries.
  **Caveat:** the stopword list was extended after seeing misses on these same questions, so this
  number is optimistic.

### Bonus: launching in Dubai

The approach would be to split what varies by country from what doesn't, instead of copying the
whole setup:

- **Knowledge base:** `kb/common/` holds brewing, storage, caffeine and health entries that
  apply everywhere. `kb/in/` and `kb/ae/` hold delivery times, prices, offers and payment methods.
- **Country config:** a small file per country (`countries/ae.yaml`) holds the currency (AED),
  languages (`en`, `ar`), the support handover text, the order-ID pattern and the KB folders to
  load.
- **Code:** the same `improved.py` runs with `COUNTRY=ae`. Retrieval searches only common plus
  that country's entries, the order-status patterns get Arabic phrasings, and the prompt adds
  "reply in the customer's language".
- **Prices** come from one product catalogue with a price per country, so no KB text is
  duplicated just to change ₹ to AED.
- **Evaluation:** each country gets its own eval set (with Arabic questions), and a change ships
  only if both countries' scores hold.

---

## Part C: "Where is my order?" tool

`streamlit run app.py` opens a page with three tabs:

1. **Search:** one box takes a phone number (with or without +91, spaces or dashes), an order ID
   or an AWB. It finds the customer and lists **all their orders, newest first**. Overdue orders
   are marked, and there's an alert if the customer has more than one open ticket.
2. **Open tickets** (oldest first): each shows the message, the customer's **latest order** and a
   **suggested reply** based on its status (packed, shipped, delivered, returned, or no order
   found).
   - The reply sits in an editable text box.
   - Replies are fixed templates, not an LLM, and never promise refunds or delivery dates. A test
     enforces that.
   - "Send" is a demo and says that nothing was sent.
3. **Flags:**
   - Orders **shipped more than 7 days ago and still not delivered.**
   - Customers with **more than 1 open ticket.**

**Data.** `grow_data.py` (seed 42, same output every run) keeps the 4 given orders and 2 given
tickets exactly and adds:
- **Orders:** 996 more, dated 1 Aug to 26 Nov 2026, from 298 customers at real metro pin codes.
  - Order IDs follow time.
  - Products and prices match Part B's KB.
  - Status follows order age: 909 delivered, 47 shipped, 35 returned, 9 packed. A few orders are
    stuck in "shipped" so the flag has something to catch.
  - Each AWB is unique.
- **Tickets:** 69 more (47 of all 71 are open), with realistic messages including Hinglish.
  - Follow-ups give 11 customers more than one open ticket, including the given customer Asha R.
  - One ticket comes from a number with no orders.

**Assumption: there is no `shipped_at` column.** "Shipped more than 7 days ago" is measured from
`created_at`. An order ships after it is created, so this can flag an order a day or two early,
but it never misses one. The **"as of" date** defaults to the data's snapshot day (26 Nov 2026,
end of day). It can be changed in the sidebar, so the flags don't drift as real days pass. At the
default there are 17 overdue orders and 11 customers with repeat open tickets.

**Tests** (`python -m unittest -v`, 17 tests):
- **Search:** phone, +91 format, lower-case order ID and AWB; newest-first order; unknown input.
- **Flags:** the exact 7-day boundary (7 days is not flagged, 7 days and 1 minute is); the as-of
  date; repeat open tickets.
- **Replies:** each status, and no refund or date promises.
- **Indexes:** each search uses its index, checked with SQLite's `EXPLAIN QUERY PLAN`.
- **Generated data:** 1,000 orders, unique IDs and AWBs, the given rows unchanged.
- **Can the tests fail?** Changing `<` to `<=` in the 7-day check makes the boundary tests fail.

### Would search still be fast with 1 lakh orders?

Yes. The CSVs are loaded into SQLite with three indexes:

- `order_id` is the PRIMARY KEY, which gives it a unique index.
- `awb` has its own index.
- `(customer_phone, created_at)` is a **composite index**. It serves "all orders for this phone,
  newest first" in one step: SQLite jumps to the phone in the B-tree and reads that customer's
  orders already sorted by date, so there's no table scan and no separate sort.

A B-tree lookup costs O(log n), so going from 1,000 to 1,00,000 orders adds only a couple of
levels to the tree. **Measured** on the development laptop with 1,00,000 synthetic orders, using
200 random lookups each and two runs:

| Lookup | With indexes | Without indexes |
|---|---|---|
| All orders for a phone, newest first | 0.014–0.030 ms | 5.5–7.8 ms (`SCAN orders` + temp sort) |
| By AWB | 0.006–0.021 ms | 6.2–6.9 ms |
| By order ID (primary key) | 0.005–0.019 ms | same, because the PK index stays |

A full scan of 1 lakh rows (about 6 ms) is still usable for one person. It grows linearly with
data and with the number of concurrent agents, while indexed lookups stay roughly flat.

**What would need to change at that scale is loading, not search.** Rebuilding the in-memory
database from CSV on every app start took 0.75–2.1 s at 1 lakh rows. The next step would be a
persistent SQLite file, or Postgres with the same indexes, updated incrementally as orders change,
plus an index on `tickets(status, customer_phone)` for the flag queries.

---

## What I'd do next with another week

**Part B**
- **Stop loosely related entries from leaking in** (the cause of #6): drop retrieved entries that
  score well below the top one (for example under half of it), and tell the model to ignore entries
  that don't answer the question. Then re-measure.
- **A bigger, fairer evaluation:**
  - 50+ questions, including a held-out set that wasn't used to tune the router or stopwords.
  - 3 runs per version, reporting the spread rather than a single number.
  - An LLM judge with human spot checks.
- **Reply in the customer's script:** answer Roman-script Hinglish in Roman script. In these runs
  the baseline switched to Hindi script and the improved version to English.
- **Hybrid retrieval** (BM25 plus a small multilingual embedding model) if a model download is
  acceptable. That would fix synonym misses and Hinglish words outside the map.
- **Model routing:** send simple FAQ questions to a smaller model (for example `gpt-oss-20b`),
  keep the big model for complaints and anything sensitive, and cache answers to frequent FAQs.

**Part C**
- Use a real `shipped_at`, or courier tracking webhooks, so the overdue flag is exact.
- Store the ticket workflow (assign, mark as sent, close) in the database instead of demo-only
  sending, and add login for support agents.
- Use a persistent database with incremental imports, plus pagination for large customers and
  queues.

---

## How AI was used

The code was written with Claude Code, directed one phase at a time:
- [`CLAUDE.md`](CLAUDE.md) holds the instructions and decisions the AI worked from.
- [`AI_NOTES.md`](AI_NOTES.md) covers where it went wrong and how that was caught, plus a decision
  made against its suggestion.
- [`ai-logs/`](ai-logs/) holds the raw session transcripts.
