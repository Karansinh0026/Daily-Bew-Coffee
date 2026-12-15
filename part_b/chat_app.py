# chat_app.py: a customer-facing chat page for Brew Buddy (improved.py).
# Run from part_b/:  streamlit run chat_app.py
# Each message goes to improved.answer() together with the last few exchanges (chat memory), so
# follow-ups work. Every message is one real Groq call, except order-status questions, which get
# the fixed handover reply without calling the LLM.
# Customers only see the answer: tokens, cost and routing stay out of the page.
import streamlit as st

st.set_page_config(page_title="Brew Buddy | Daily Brew", page_icon="☕")

try:
    import improved  # also loads ../.env and creates the Groq client (via baseline.py)
except KeyError as missing:  # shown to whoever runs the app, before any customer sees it
    st.error(f"Missing {missing} in the .env file at the repo root. Copy .env.example to .env and fill it in.")
    st.stop()

st.title("☕ Brew Buddy")
st.caption("Hi! I'm Daily Brew's assistant. Ask me about brewing, storage, caffeine, offers or your order.")

if "messages" not in st.session_state:
    st.session_state.messages = []  # [{"role": "user" | "assistant", "content": ...}]

for m in st.session_state.messages:  # Streamlit reruns the script on every message: redraw history
    with st.chat_message(m["role"]):
        st.markdown(m["content"])

def past_exchanges(messages):
    """[(customer message, Brew Buddy reply), ...] from the chat so far (messages alternate)."""
    return [(messages[i]["content"], messages[i + 1]["content"]) for i in range(0, len(messages) - 1, 2)]

if question := st.chat_input("Type your question"):
    history = past_exchanges(st.session_state.messages)  # before adding the new question
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)
    with st.chat_message("assistant"):
        try:
            with st.spinner("Brewing an answer..."):
                reply = improved.answer(question, history)["answer"]
        except Exception as e:  # e.g. a wrong API key, or the daily rate limit is used up
            print(f"chat_app error: {e!r}")  # full error in the terminal for the team
            reply = ("Sorry, I couldn't answer that right now. Please try again in a moment, "
                     "or contact our support team.")
        st.markdown(reply)
    st.session_state.messages.append({"role": "assistant", "content": reply})
