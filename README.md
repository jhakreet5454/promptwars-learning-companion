# LearnMate — AI Learning Companion

A Streamlit-based Socratic tutor for the PromptWars Binary Search challenge.

## Features
- Visible fixed practice problem
- Generative AI tutoring using Gemini
- System instruction stored server-side in `prompt.py`
- Application-managed turn, hint, clarification and completion state
- Show Solution control
- Evidence-based understanding labels and next-step recommendation
- Provider failures are labelled rather than presented as AI answers

## Requirements
- Python 3.10+
- Gemini API key from Google AI Studio (check current model availability and free-tier limits)

## Run locally (macOS)
```bash
cd promptwars_learning_companion
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
mkdir -p .streamlit
```

Create `.streamlit/secrets.toml`:
```toml
GEMINI_API_KEY = "paste-your-key-here"
GEMINI_MODEL = "gemini-4-hydrogen"
```

Then run:
```bash
streamlit run app.py
```

Do not commit `secrets.toml` or expose the API key in frontend code.

## AI architecture
The app sends the system instruction, authoritative application counters, recent conversation and latest learner submission to Gemini. The model returns JSON. The application owns counters and completion state; it also enforces the two-hint ceiling and handles explicit solution requests.

## Important limitations
- The app uses Streamlit session state. A browser refresh/new session may reset the run; this is acceptable for a prototype but should be tested before judging.
- Model JSON is validated syntactically, but deeper semantic validation should be expanded with automated tests.
- Confirm the configured model exists and is eligible under the provider's current free tier.
- This project does not store learner personal information or run learner-submitted code.

## Submission checklist
- [ ] Verify all six finalist scenario categories.
- [ ] Verify the app works from a fresh browser session.
- [ ] Deploy with the API key in host-side secrets.
- [ ] Publish source code and event-time commits.
- [ ] Add screenshots and setup details if permitted.
- [ ] Confirm public demo and repository links before submission.
