# Study assistant Agent

## TYL Lab Activity 2

### Aim

To design and implement a study assistant agent capable of
answering student questions using different prompt engineering
techniques such as zero-shot prompting, few-shot prompting,
and role prompting.

Finally, develop an intelligent FAQ assistant using an LLM
to answer common student queries.


## Problem Statement

Develop a Study assistant Agent that demonstrates different
prompt engineering techniques and uses an LLM to answer
student questions.

The system should implement:

1. Zero-Shot Prompting
2. Few-Shot Prompting
3. Role Prompting
4. Intelligent FAQ Assistant


## Technologies Used

- Python
- Flask
- HTML
- CSS
- JavaScript
- Google Gemini API (google-genai SDK)
- REST API
- python-dotenv


## Project Structure

Study Assistant Agent/
│
├── backend/
│   ├── app.py
│   ├── study_assistant.py
│   ├── faq_assistant.py
│   ├── requirements.txt
│   ├── .env
│   └── .gitignore
│
├── frontend/
│   ├── index.html
│   ├── style.css
│   └── script.js
│
└── README.md


## Prompt Engineering Techniques

### 1. Zero-Shot Prompting

In zero-shot prompting, the LLM is given a task or question
without being provided with examples.

Example:

"Explain the OSI model in simple terms."


### 2. Few-Shot Prompting

In few-shot prompting, the LLM is provided with a small number
of examples before receiving the new question.

The examples demonstrate the expected answer style.


### 3. Role Prompting

In role prompting, the LLM is assigned a specific role.

In this project, the LLM is given the role of an experienced
college study mentor.


## Intelligent FAQ Assistant

The Intelligent FAQ Assistant uses an LLM to answer common
student questions related to:

- Academics
- Exams
- Assignments
- Study planning
- Programming
- Projects
- Placements
- Attendance
- Student activities


## How It Works

All techniques call one function, `call_llm()` in `backend/llm.py`, which sends
the prompt to Gemini. The UI has a "Show the prompt sent to the LLM" toggle so
the exact prompt of each technique is visible.

| Technique | What is sent to the LLM |
|---|---|
| Zero-shot | One instruction + the question. No examples, no persona. |
| Few-shot | 3 worked Q&A examples (Definition / Key point / Example) as earlier turns, then the question. |
| Role | System prompt: "experienced college study mentor" with rules, then the question. |
| Intelligent FAQ | System prompt containing an FAQ knowledge base; answers only from it and says "check with your department" when unsure. |
| Compare All 3 | Runs zero-shot, few-shot and role on the same question side by side. |

The FAQ knowledge base is in `backend/faq_assistant.py` (`FAQ_KNOWLEDGE_BASE`).
Edit it to match your college rules.


## How to Run

1. Get a Gemini API key from Google AI Studio (https://aistudio.google.com).
2. Open a terminal in the project:

```bash
cd backend
pip install -r requirements.txt
```

3. Copy `.env.example` to `.env` and put your key in it:

```
GEMINI_API_KEY=your_key_here
GEMINI_MODEL=gemini-3.8-flash
```

`GEMINI_MODEL` must be a model name listed in AI Studio.

4. Start the server and open http://127.0.0.1:5000

```bash
python app.py
```

No key? The app runs in mock mode (a yellow banner appears) so you can test
the interface. Never commit `.env`.


## Testing Idea (for the lab report)

Ask the same question in each mode, for example "Explain the OSI model", and
compare the answers using "Compare All 3". Zero-shot gives a generic answer,
few-shot copies the Definition / Key point / Example format, and role
prompting gives a mentor-style answer with a study tip. For the FAQ, ask
something in the knowledge base ("What is the attendance rule?") and
something outside it ("What is the hostel fee?") to show it declines to guess.


## API

`POST /api/ask` with `{"question": "...", "technique": "zero-shot | few-shot | role | faq | compare"}`
