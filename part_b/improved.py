# improved.py: a cheaper Brew Buddy, built on top of baseline.py.
#   1. Order-status questions get a fixed handover reply. No LLM call.
#   2. Every other question gets only the top 3 KB entries (BM25 keyword search), not the whole KB.
# The model, the starter prompt's rules (safety, "not sure, connect to support") and call_llm all
# come from baseline.py. Two additions: a short persona rule, so greetings and "who are you" get a
# friendly answer, and optional chat history for chat_app.py (the eval sends single questions).
import glob, json, math, re, time
from collections import Counter

import baseline

TOP_K = 3
HISTORY_TURNS = 3           # chat memory: how many earlier exchanges are sent with a new message
HISTORY_REPLY_CHARS = 300   # earlier replies are trimmed to this length to keep the extra cost small

# The starter prompt says "answer ONLY using the knowledge base", so "who are you" or "hi" got
# "I'm not sure". This rule is inserted just before the KB section. Facts still come only from the KB.
PERSONA_RULE = """You may also greet the customer, introduce yourself as Brew Buddy (Daily Brew's coffee
assistant), say what you can help with (brewing, storage, caffeine, our products, offers, and
questions about orders and delivery), and reply politely to thanks or goodbyes. These need no
knowledge base. Keep replies short and friendly, and don't start every reply with a greeting.

"""
SYSTEM_PROMPT = baseline.SYSTEM_PROMPT.replace("KNOWLEDGE BASE:", PERSONA_RULE + "KNOWLEDGE BASE:")
assert PERSONA_RULE in SYSTEM_PROMPT, "starter prompt changed: persona rule was not inserted"

# ---------- 1. Order-status route (no LLM call) ----------
# Matched against the lowercased question. Only clear "where is my order" phrasings count: a plain
# mention of delivery, an order or a refund ("How many days does delivery take?") still goes to the LLM.
ORDER_STATUS_PATTERNS = [
    r"\bwhere('s| is) my (order|package|parcel|delivery|coffee)\b",
    r"\b(order|delivery|tracking) status\b",
    r"\btrack (my )?(order|package|parcel)\b",
    r"\b(hasn't|has not|haven't|have not|didn't|did not|never|not yet|still not) "
    r"(arrived|received|reached|delivered|come|got)\b",
    # Hinglish: "mera order kab aayega", "order abhi tak nahi aaya"
    r"\border\b.*\b(kab|kahan|kidhar)\b",
    r"\b(nahi|nahin|nhi) (aaya|aayi|aya|mila|mili|pahuncha)\b",
]

def is_order_status(question):
    q = question.lower().replace("’", "'")  # treat a curly apostrophe like a straight one
    return any(re.search(p, q) for p in ORDER_STATUS_PATTERNS)

def handover_reply(question):
    # Never guesses a status or delivery date: only the support team has the real order data.
    order_id = re.search(r"\bDB\d+\b", question, re.IGNORECASE)
    if order_id:
        return (f"Sorry for the wait! I've noted your order number {order_id.group(0).upper()} and "
                "I'm passing it to our support team. They'll check the latest status and get back to you.")
    return ("Sorry for the wait! Could you please share your order number? I'll pass it to our "
            "support team so they can check the latest status for you.")

# ---------- 2. Retrieval: BM25 keyword search (plain Python, no extra libraries) ----------
# Common English words (a short standard stopword list) plus Hinglish function words. They appear
# everywhere, so matching on them only adds noise.
STOPWORDS = set("""
a an the is are am was were be been being do does did i my me myself you your we our us it its
they them their he she his her to of in on for and or but if at by from as into out up down over
under again then once here there all any both each few more most other some such no nor not only
own same so than too very just now can could will would should how what when where which who whom
why with this that these those about after before have has had having please hi hello
hai hain ho hota hoti hote mein ka ki ke ko se kya kitna kitne kitni ek aur ya bhi
""".split())

# A few common Hinglish words mapped to the English word the KB uses, so a Hinglish question can
# match English entries. Hand-written and small: a Hinglish word not listed here matches nothing.
HINGLISH = {
    "din": "days", "hafte": "weeks", "mahine": "months",
    "thanda": "cold", "garam": "hot", "paani": "water", "doodh": "milk", "cheeni": "sugar",
    "banaye": "make", "banana": "make", "banau": "make", "banate": "make",
    "rakhe": "store", "rakhna": "store", "rakhein": "store",
    "daam": "price", "keemat": "price", "kimat": "price",
}

def stem(word):
    # Very light stemming so that day/days, open/opened/opening and cancel/cancelled match.
    for suffix in ("ing", "ed", "s"):
        if word.endswith(suffix) and len(word) - len(suffix) >= 3:
            word = word[: -len(suffix)]
            break
    if len(word) > 3 and word[-1] == word[-2]:  # cancell -> cancel, shipp -> ship
        word = word[:-1]
    return word

def tokenize(text):
    words = re.findall(r"[a-z0-9]+", text.lower())
    words = [HINGLISH.get(w, w) for w in words]
    # Single characters ("6" from "2–6°C", "t" from "hasn't") carry no meaning on their own.
    return [stem(w) for w in words if w not in STOPWORDS and len(w) > 1]

def load_entries():
    entries = []
    for path in sorted(glob.glob("kb/*")):
        raw = open(path, encoding="utf-8").read()
        fields = dict(line.split(":", 1) for line in raw.splitlines())  # id / topic / text
        entries.append({"id": fields["id"].strip(), "raw": raw,
                        "tokens": tokenize(fields["topic"] + " " + fields["text"])})
    return entries

ENTRIES = load_entries()
N = len(ENTRIES)
AVG_LEN = sum(len(e["tokens"]) for e in ENTRIES) / N
DOC_FREQ = Counter(t for e in ENTRIES for t in set(e["tokens"]))  # how many entries contain each word
K1, B = 1.5, 0.75  # standard BM25 settings: term-frequency saturation and length normalisation

def bm25(query_tokens, entry):
    tf = Counter(entry["tokens"])
    score = 0.0
    for t in set(query_tokens):
        if t in tf:
            idf = math.log(1 + (N - DOC_FREQ[t] + 0.5) / (DOC_FREQ[t] + 0.5))  # rare words count more
            score += idf * tf[t] * (K1 + 1) / (tf[t] + K1 * (1 - B + B * len(entry["tokens"]) / AVG_LEN))
    return score

def retrieve(question, k=TOP_K):
    q = tokenize(question)
    scored = sorted(((bm25(q, e), e) for e in ENTRIES), key=lambda pair: -pair[0])
    # Entries with score 0 share no words with the question (e.g. "Who won the IPL?", "who are you"),
    # so they are left out; the model then answers from the prompt rules alone (persona or "not sure").
    return [e for score, e in scored[:k] if score > 0]

# ---------- Answer one question ----------
def with_history(question, history):
    """Fold the last few exchanges into the user message, so follow-ups like 'how long does it
    last?' make sense. call_llm takes a single user message, so no change to baseline.py is needed."""
    if not history:
        return question
    lines = [f"Customer: {q}\nBrew Buddy: {a[:HISTORY_REPLY_CHARS]}" for q, a in history[-HISTORY_TURNS:]]
    return "Earlier in this conversation:\n" + "\n".join(lines) + f"\n\nCustomer's new message: {question}"

def answer(question, history=None):
    """history: optional [(customer message, Brew Buddy reply), ...] from chat_app.py.
    The eval calls answer(question) with no history."""
    start = time.time()
    if is_order_status(question):  # the new message alone decides this
        return {"question": question, "answer": handover_reply(question),
                "input_tokens": 0, "output_tokens": 0, "cached_input_tokens": 0,
                "latency_s": round(time.time() - start, 2),
                "route": "handover", "kb_ids": []}
    # For a follow-up, the previous question helps retrieval find the topic ("it" -> cold brew).
    query = (question + " " + history[-1][0]) if history else question
    entries = retrieve(query)
    kb = "".join(e["raw"] + "\n" for e in entries)  # same format as baseline.load_kb()
    text, tok_in, tok_out = baseline.call_llm(SYSTEM_PROMPT.format(kb=kb), with_history(question, history))
    return {"question": question, "answer": text,
            "input_tokens": tok_in, "output_tokens": tok_out,
            "cached_input_tokens": baseline.last_cached_tokens,
            # Includes retrieval time; excludes rate-limit waits (same rule as the baseline).
            "latency_s": round(time.time() - start - baseline.last_wait_s, 2),
            "route": "llm", "kb_ids": [e["id"] for e in entries]}

if __name__ == "__main__":
    questions = [q.strip() for q in open("eval/questions.txt", encoding="utf-8") if q.strip()]
    results = []
    for q in questions:
        r = answer(q)
        print(f"[{r['route']}] {r['latency_s']}s  kb={r['kb_ids']}  {q}")
        results.append(r)
    json.dump(results, open("results_improved.json", "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    print("done:", len(results), "questions")
