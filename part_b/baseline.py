# baseline.py: the naive version. Sends the WHOLE knowledge base every time.
import glob, time, json

# --- added: Groq setup (everything else is the starter code, except 3 lines marked "changed") ---
import os
from pathlib import Path

import groq
from dotenv import load_dotenv

# .env lives at the repo root, one level above part_b/
load_dotenv(Path(__file__).resolve().parent.parent / ".env")

MODEL = os.environ["GROQ_MODEL"]
# max_retries=0: the SDK would otherwise retry 429s itself, and that hidden wait would end up
# inside latency_s. call_llm does its own retries so the wait can be measured and subtracted.
client = groq.Groq(api_key=os.environ["GROQ_API_KEY"], max_retries=0)
MAX_RETRIES = 5
MAX_WAIT_S = 120  # a longer retry-after usually means the daily limit is used up: stop, don't hang
last_wait_s = 0.0  # seconds the last call_llm spent on rate-limit retries; answer() subtracts it
# Groq caches repeated prompt prefixes automatically and bills cached input tokens at a lower
# price. They are already included in input_tokens; this records how many, so cost is honest.
last_cached_tokens = 0
# --- end of added setup ---

def load_kb():
    text = ""
    for path in sorted(glob.glob("kb/*")):
        text += open(path, encoding="utf-8").read() + "\n"
    return text

SYSTEM_PROMPT = """You are Brew Buddy, the friendly assistant for Daily Brew coffee.
Answer ONLY using the knowledge base below. If the answer is not in it, say you
are not sure and offer to connect the customer to the support team.
Never give medical advice.

KNOWLEDGE BASE:
{kb}
"""

def call_llm(system, user):
    """Plug in your provider here (Claude, OpenAI, Gemini, Groq...).
    Must return: (answer_text, input_tokens, output_tokens).
    Most provider responses include token usage; use those numbers."""
    global last_wait_s, last_cached_tokens
    started = time.time()
    for attempt in range(MAX_RETRIES + 1):
        request_start = time.time()
        try:
            # No temperature / reasoning_effort set: Groq's defaults are used (Groq recommends
            # 0.5-0.7 for reasoning models like gpt-oss, so temperature=0 is avoided on purpose).
            resp = client.chat.completions.create(
                model=MODEL,
                messages=[{"role": "system", "content": system},
                          {"role": "user", "content": user}],
            )
        except groq.RateLimitError as e:
            # Groq sends retry-after (seconds) with a 429; fall back to 1, 2, 4, 8, 16 s.
            wait = float(e.response.headers.get("retry-after", 2 ** attempt))
            if attempt == MAX_RETRIES or wait > MAX_WAIT_S:
                raise
            print(f"  rate limited, waiting {wait:.0f}s (retry {attempt + 1}/{MAX_RETRIES})")
            time.sleep(wait)
            continue
        # Everything before the successful request (failed attempts + sleeps) is wait time.
        last_wait_s = request_start - started
        details = resp.usage.prompt_tokens_details  # may be missing when nothing was cached
        last_cached_tokens = (details.cached_tokens or 0) if details else 0
        # gpt-oss returns its reasoning in message.reasoning, so content is only the answer.
        # Token counts come from Groq's usage numbers, never estimated.
        return (resp.choices[0].message.content,
                resp.usage.prompt_tokens,
                resp.usage.completion_tokens)

def answer(question):
    kb = load_kb()
    start = time.time()
    text, tok_in, tok_out = call_llm(SYSTEM_PROMPT.format(kb=kb), question)
    # changed: subtract rate-limit wait (set by call_llm) so latency is only the successful request
    return {"question": question, "answer": text,
            "input_tokens": tok_in, "output_tokens": tok_out,
            "cached_input_tokens": last_cached_tokens,  # changed: added field (set by call_llm)
            "latency_s": round(time.time() - start - last_wait_s, 2)}

if __name__ == "__main__":
    questions = [q.strip() for q in open("eval/questions.txt", encoding="utf-8") if q.strip()]
    results = [answer(q) for q in questions]
    # changed: encoding="utf-8" (Windows defaults to cp1252, which can't write ₹)
    json.dump(results, open("results_baseline.json", "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    print("done:", len(results), "questions")
