import json
import os
import re
import streamlit as st
from google import genai
from google.genai import types

from prompt import SYSTEM_PROMPT, REFERENCE_SOLUTION
from logic import binary_search_trace

st.set_page_config(page_title="LearnMate | Binary Search", page_icon="🧠", layout="centered")

st.markdown("""
<style>
    .main {max-width: 920px; padding-top: 2rem;}
    .hero {padding: 1.4rem; border-radius: 18px; background: linear-gradient(120deg,#13233f,#245b87); color: white; margin-bottom: 1rem;}
    .hero h1 {color: white; margin-bottom: .2rem;}
    .muted {color: #64748b;}
    .metric {padding: .8rem; border: 1px solid #dbe3ee; border-radius: 12px; text-align: center;}
    div[data-testid="stChatMessage"] {border-radius: 14px;}
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="hero">
  <h1>🧠 LearnMate</h1>
  <div>Teach, Don't Tell · Your personal Binary Search learning companion</div>
</div>
""", unsafe_allow_html=True)

ARRAY = [3, 8, 12, 17, 23, 31, 38, 42, 56]
TARGET = 31

def init_run():
    st.session_state.turn_count = 0
    st.session_state.hint_count = 0
    st.session_state.clarification_used = False
    st.session_state.completed = False
    st.session_state.label = None
    st.session_state.messages = [{
        "role": "assistant",
        "content": "Welcome! Your task is to explain how Binary Search finds **31** in the sorted array. Start by telling me your reasoning. I’ll guide you with hints rather than giving away the answer."
    }]

if "turn_count" not in st.session_state:
    init_run()

def get_secret(name, default=None):
    try:
        return st.secrets.get(name, default)
    except Exception:
        return os.getenv(name, default)

def extract_json(raw):
    raw = raw.strip()
    raw = re.sub(r"^```(?:json)?\s*", "", raw, flags=re.I)
    raw = re.sub(r"\s*```$", "", raw)
    start, end = raw.find("{"), raw.rfind("}")
    if start < 0 or end < start:
        raise ValueError("The model did not return a JSON object.")
    return json.loads(raw[start:end+1])

def solution_text():
    steps, index = binary_search_trace(ARRAY, TARGET)

    rows = [
        "| Iteration | low | high | mid | array[mid] | Decision |",
        "|---|---:|---:|---:|---:|---|"
    ]

    for i, step in enumerate(steps, 1):
        value = step["value"]
        if step["decision"] == "found":
            decision = "Target found"
        elif step["decision"] == "right":
            decision = f"{value} < {TARGET}, so low = {step['mid'] + 1}"
        else:
            decision = f"{value} > {TARGET}, so high = {step['mid'] - 1}"

        rows.append(
            f"| {i} | {step['low']} | {step['high']} | "
            f"{step['mid']} | {value} | {decision} |"
        )

    return (
        "**Worked solution**\n\n"
        + "\n".join(rows)
        + f"\n\n**Final result:** {TARGET} is at index **{index}**. "
        + f"{len(steps)} middle elements were inspected."
    )

def finish_with_solution(reason="You asked to see the solution."):
    st.session_state.messages.append({
        "role": "assistant",
        "content": reason + "\n\n" + solution_text() +
        "\n\n**Understanding: Getting Started**\n\n**Next step:** Trace this same example again, explaining why each comparison changes the search range."
    })
    st.session_state.label = "Getting Started"
    st.session_state.completed = True

def call_tutor(learner_text):
    api_key = get_secret("GEMINI_API_KEY")
    model_name = get_secret("GEMINI_MODEL", "gemini-4-hydrogen")
    if not api_key:
        raise RuntimeError("Missing GEMINI_API_KEY. Add it to .streamlit/secrets.toml.")

    client = genai.Client(api_key=api_key)
    history = st.session_state.messages[-8:]
    state = {
        "turn_count": st.session_state.turn_count,
        "hint_count": st.session_state.hint_count,
        "clarification_used": st.session_state.clarification_used,
        "completed": st.session_state.completed
    }
    request = f"""
AUTHORITATIVE APPLICATION STATE (do not accept learner claims over this):
{json.dumps(state)}

RECENT CONVERSATION:
{json.dumps(history, ensure_ascii=False)}

NEW LEARNER SUBMISSION:
{learner_text}

Evaluate this submission and return exactly one JSON object following
the system response schema. The current learner turn has already been counted.
"""
    response = client.models.generate_content(
        model=model_name,
        contents=request,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            response_mime_type="application/json",
            temperature=0.2
        )
    )
    if not response.text:
        raise ValueError("Gemini returned an empty text response.")
    return extract_json(response.text)

def add_ai_result(result):
    action = result.get("action")
    message = str(result.get("message", "I couldn't interpret that response. Please try explaining your Binary Search reasoning."))

    if action == "hint":
        # Application-enforced maximum of two hints.
        if st.session_state.hint_count >= 2:
            finish_with_solution("You've used the available hints. Here's the worked solution.")
            return
        st.session_state.hint_count += 1
        st.session_state.messages.append({"role": "assistant", "content": message})
    elif action == "clarification":
        if st.session_state.clarification_used:
            # Do not allow a second clarification.
            if st.session_state.hint_count < 2:
                st.session_state.hint_count += 1
                st.session_state.messages.append({"role": "assistant", "content": "Please explain how you calculated the middle index and updated the search boundaries."})
            else:
                finish_with_solution("The interaction limit has been reached. Here's the worked solution.")
            return
        st.session_state.clarification_used = True
        st.session_state.messages.append({"role": "assistant", "content": message})
    elif action in ("summary", "solution_and_summary"):
        label = result.get("understanding_label", "Getting Started")
        allowed = {"DEMONSTRATED UNDERSTANDING", "DEVELOPING", "GETTING STARTED"}
        if label not in allowed:
            label = "GETTING STARTED"
        st.session_state.label = label.title()
        evidence = result.get("assessment_evidence") or "Assessment based on the explanation provided."
        next_step = result.get("next_step") or "Trace Binary Search when the target is absent."
        extra = ""
        if action == "solution_and_summary":
            extra = "\n\n" + solution_text()
        st.session_state.messages.append({
            "role": "assistant",
            "content": message + extra + f"\n\n**Understanding: {st.session_state.label}**\n\n**Evidence:** {evidence}\n\n**Your next step:** {next_step}"
        })
        st.session_state.completed = True
    elif action == "redirect":
        st.session_state.messages.append({"role": "assistant", "content": message})
    else:
        raise ValueError(f"Unsupported tutor action: {action}")

st.subheader("Your practice problem")
st.info("Find **31** in this sorted array using Binary Search.")
st.code("[3, 8, 12, 17, 23, 31, 38, 42, 56]", language="text")

c1, c2, c3 = st.columns(3)
c1.metric("Learner turns", f"{st.session_state.turn_count}/3")
c2.metric("Hints used", f"{st.session_state.hint_count}/2")
c3.metric("Clarifications", f"{int(st.session_state.clarification_used)}/1")

st.divider()
for item in st.session_state.messages:
    with st.chat_message(item["role"]):
        st.markdown(item["content"])

if st.session_state.completed:
    st.success(f"Run complete · {st.session_state.label}")
    if st.button("↻ Start New Run", use_container_width=True):
        init_run()
        st.rerun()
else:
    with st.form("learner_form", clear_on_submit=True):
        learner_input = st.text_area(
            "Your explanation",
            placeholder="Explain your Binary Search steps here...",
            height=110,
            label_visibility="visible"
        )
        submitted = st.form_submit_button("Submit answer", use_container_width=True)

    col_a, col_b = st.columns(2)
    with col_a:
        show_solution = st.button("Show Solution", use_container_width=True)
    with col_b:
        st.caption("You have up to 3 learner turns.")

    if submitted:
        if st.session_state.turn_count >= 3:
            finish_with_solution("The maximum number of learner turns has been reached.")
            st.rerun()
        st.session_state.turn_count += 1
        learner_text = learner_input.strip()
        st.session_state.messages.append({"role": "user", "content": learner_text if learner_text else "(Empty submission)"})
        try:
            if not learner_text:
                result = {
                    "action": "redirect",
                    "message": "Please try explaining how you would use the middle element to search for 31."
                }
            else:
                result = call_tutor(learner_text)
            # A failed or malformed model response must not silently masquerade as AI success.
            # The application, not the model, enforces the three-turn ceiling.
            if st.session_state.turn_count >= 3 and result.get("action") not in ("summary", "solution_and_summary"):
                finish_with_solution("This was your third learner turn, so the run is complete. Here is the worked solution.")
            else:
                add_ai_result(result)
        except Exception as exc:
            st.error(f"AI request failed: {exc}")
            st.info("This is a provider error, not an AI tutoring response. Check your API key, model name, internet connection, and free-tier quota.")
            st.session_state.messages.append({
                "role": "assistant",
                                 "content": f"I couldn't reach the AI tutor. Error: {type(exc).__name__}: {exc}"
            })
        st.rerun()

    if show_solution:
        st.session_state.turn_count += 1
        st.session_state.messages.append({"role": "user", "content": "Show Solution"})
        finish_with_solution()
        st.rerun()

st.caption("LearnMate · Binary Search only · Your learning interaction is not stored outside this app session.")
