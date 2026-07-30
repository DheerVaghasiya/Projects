"""
app.py

Streamlit front-end for RecaLLAMA - a technical tutor that remembers what
you know, and teaches accordingly. Also keeps a saved history of past
conversations, the same way ChatGPT/Claude do.

Run with:
    streamlit run app.py

Requires Ollama installed and running locally (https://ollama.com/download),
with at least one model pulled, e.g.:
    ollama pull llama3.2
"""

import streamlit as st
from tutor import TechnicalTutor, DEFAULT_SYSTEM_PROMPT
from learner_profile import LearnerProfile
from chat_store import ChatStore

st.set_page_config(page_title="RecaLLAMA", page_icon="🦙", layout="centered")

profile = LearnerProfile()
chat_store = ChatStore()

# --- Session state defaults ---
if "messages" not in st.session_state:
    st.session_state.messages = []
if "active_conversation_id" not in st.session_state:
    st.session_state.active_conversation_id = None
if "last_topics" not in st.session_state:
    st.session_state.last_topics = []


def start_new_chat():
    st.session_state.messages = []
    st.session_state.active_conversation_id = None
    st.session_state.last_topics = []


def load_chat(conv_id: str):
    st.session_state.messages = chat_store.get_messages(conv_id)
    st.session_state.active_conversation_id = conv_id
    st.session_state.last_topics = []


# --- Sidebar: chat history, settings, learning profile dashboard ---
with st.sidebar:
    st.title("🦙 RecaLLAMA")
    st.caption("A technical tutor that remembers what you know - runs fully locally via Ollama.")

    if st.button("➕ New chat", use_container_width=True, type="primary"):
        start_new_chat()
        st.rerun()

    st.subheader("💬 Past conversations")
    conversations = chat_store.list_conversations()
    if not conversations:
        st.caption("No saved conversations yet - start chatting below.")
    else:
        for conv in conversations:
            is_active = conv["id"] == st.session_state.active_conversation_id
            col1, col2 = st.columns([5, 1])
            label = ("📍 " if is_active else "") + conv["title"]
            if col1.button(label, key=f"load_{conv['id']}", use_container_width=True):
                load_chat(conv["id"])
                st.rerun()
            if col2.button("🗑️", key=f"delete_{conv['id']}"):
                chat_store.delete_conversation(conv["id"])
                if is_active:
                    start_new_chat()
                st.rerun()

    st.divider()

    model = st.text_input(
        "Ollama model",
        value=st.session_state.get("model", "llama3.2"),
        help="Must already be pulled locally, e.g. `ollama pull llama3.2`",
    )

    with st.expander("Customize tutor style"):
        system_prompt = st.text_area(
            "System prompt",
            value=st.session_state.get("system_prompt", DEFAULT_SYSTEM_PROMPT),
            height=200,
        )

    st.divider()
    st.subheader("🧠 Your learning profile")

    if profile.data["topics"]:
        st.caption(f"{profile.data['total_questions']} question(s) tracked so far")

        strong = profile.strengths()
        if strong:
            st.markdown("**💪 Strengths**")
            for name, score in strong:
                st.progress(score / 100, text=f"{name} - {score}/100")

        mid = profile.in_progress()
        if mid:
            st.markdown("**📈 In progress**")
            for name, score in mid:
                st.progress(score / 100, text=f"{name} - {score}/100")

        weak = profile.weaknesses()
        if weak:
            st.markdown("**🌱 Still building**")
            for name, score in weak:
                st.progress(score / 100, text=f"{name} - {score}/100")
    else:
        st.caption("No topics tracked yet - ask a few questions and this fills in automatically.")

    with st.expander("⚙️ Manage profile"):
        st.caption("Manually correct a topic if the auto-tracking got it wrong.")
        col1, col2 = st.columns(2)
        manual_topic = col1.text_input("Topic name", key="manual_topic", label_visibility="collapsed", placeholder="e.g. decorators")
        manual_score = col2.slider("Mastery", 0, 100, 50, key="manual_score", label_visibility="collapsed")
        if st.button("Set mastery", use_container_width=True) and manual_topic:
            profile.manual_set(manual_topic, manual_score)
            st.rerun()

        if st.button("🗑️ Reset my entire profile", use_container_width=True):
            profile.reset()
            st.rerun()

# Keep settings in session state so they persist across reruns
st.session_state.model = model
st.session_state.system_prompt = system_prompt

tutor = TechnicalTutor(model=model, system_prompt=system_prompt)

st.title("Ask me anything technical")
st.caption(
    "RecaLLAMA adapts its explanations based on what it's learned about you - "
    "moving faster over things you know, and slower over things you don't."
)

# --- Render existing conversation ---
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# --- Feedback buttons for the most recent answer ---
if st.session_state.last_topics and st.session_state.messages:
    st.caption(f"That answer covered: {', '.join(st.session_state.last_topics)}")
    col1, col2, _ = st.columns([1, 1, 2])
    if col1.button("👍 I understood this well"):
        profile.adjust_topics(st.session_state.last_topics, +15)
        st.session_state.last_topics = []
        st.rerun()
    if col2.button("🤔 Still fuzzy on this"):
        profile.adjust_topics(st.session_state.last_topics, -15)
        st.session_state.last_topics = []
        st.rerun()

# --- Handle new input ---
question = st.chat_input("Type a technical question or paste a snippet of code...")

if question:
    profile_summary = profile.summary_text()

    # First message of a brand new chat -> create its saved record now
    if st.session_state.active_conversation_id is None:
        st.session_state.active_conversation_id = chat_store.create_conversation(question)

    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        placeholder = st.empty()
        full_answer = ""
        try:
            for chunk in tutor.ask_stream(
                question,
                history=st.session_state.messages[:-1],
                profile_summary=profile_summary,
            ):
                full_answer += chunk
                placeholder.markdown(full_answer + "▌")
            placeholder.markdown(full_answer)
        except Exception as e:
            full_answer = (
                "⚠️ Couldn't reach Ollama. Make sure it's installed and running "
                f"(`ollama serve`), and that the model `{model}` is pulled.\n\n"
                f"Error details: {e}"
            )
            placeholder.markdown(full_answer)

    st.session_state.messages.append({"role": "assistant", "content": full_answer})

    # Persist this conversation's messages so it shows up in the sidebar next time
    chat_store.update_messages(st.session_state.active_conversation_id, st.session_state.messages)

    # Silently analyze this exchange and update the learning profile
    touched_topics = tutor.update_profile_from_interaction(question, full_answer, profile)
    st.session_state.last_topics = touched_topics
    st.rerun()
