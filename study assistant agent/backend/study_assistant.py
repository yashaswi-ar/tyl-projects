"""Three prompt-engineering techniques for the Study Assistant.

Each build_* function returns the exact prompt that is sent to the LLM
(system instruction + messages). Each *_prompt function sends it and
returns the model's answer together with the prompt, so the frontend can
show what was sent and the difference between the techniques is visible.
"""

from llm import call_llm

BASE_INSTRUCTION = "Answer the student's question."


# ---------------------------------------------------------------- zero-shot
def build_zero_shot(question):
    """Zero-shot: just the task and the question. No examples, no persona."""
    return {
        "system": None,
        "messages": [
            {"role": "user", "text": f"{BASE_INSTRUCTION}\n\nQuestion: {question}"}
        ],
    }


# ---------------------------------------------------------------- few-shot
FEW_SHOT_EXAMPLES = [
    {
        "question": "What is RAM?",
        "answer": (
            "Definition: RAM is the temporary working memory of a computer.\n"
            "Key point: it holds data and programs currently in use, and its "
            "contents are lost when power is off.\n"
            "Example: opening a browser loads it into RAM so it runs fast."
        ),
    },
    {
        "question": "What is a database?",
        "answer": (
            "Definition: A database is an organised collection of data that "
            "can be stored, searched and updated easily.\n"
            "Key point: a DBMS such as MySQL manages it and controls access.\n"
            "Example: a college keeps student records in a database."
        ),
    },
    {
        "question": "What is inheritance?",
        "answer": (
            "Definition: Inheritance lets one class acquire the properties and "
            "methods of another class.\n"
            "Key point: it promotes code reuse.\n"
            "Example: class Dog extends Animal, so Dog gets Animal's methods."
        ),
    },
]


def build_few_shot(question):
    """Few-shot: worked examples (as past conversation turns) before the new
    question, so the model copies their Definition / Key point / Example format."""
    messages = []
    for example in FEW_SHOT_EXAMPLES:
        messages.append({"role": "user", "text": f"Question: {example['question']}"})
        messages.append({"role": "model", "text": example["answer"]})
    messages.append({"role": "user", "text": f"Question: {question}"})
    return {
        "system": "Answer student questions in the same format as the examples.",
        "messages": messages,
    }


# ------------------------------------------------------------------- role
ROLE_SYSTEM = (
    "You are an experienced college study mentor who helps engineering "
    "students (VTU, Computer Science).\n"
    "- Explain concepts in simple language.\n"
    "- Give study-oriented, exam-friendly answers.\n"
    "- Use a small example when it helps.\n"
    "- End with one short tip on how to study or revise the topic."
)


def build_role(question):
    """Role prompting: assign a persona and rules through the system prompt."""
    return {
        "system": ROLE_SYSTEM,
        "messages": [{"role": "user", "text": question}],
    }


# ----------------------------------------------------------------- runners
def _run(prompt):
    answer = call_llm(prompt["messages"], system=prompt["system"])
    return {"answer": answer, "prompt": describe_prompt(prompt)}


def describe_prompt(prompt):
    """Readable text of what was sent to the model (shown in the UI)."""
    lines = []
    if prompt["system"]:
        lines.append("[SYSTEM]\n" + prompt["system"])
    for message in prompt["messages"]:
        label = "USER" if message["role"] == "user" else "ASSISTANT (example)"
        lines.append(f"[{label}]\n{message['text']}")
    return "\n\n".join(lines)


def zero_shot_prompt(question):
    return _run(build_zero_shot(question))


def few_shot_prompt(question):
    return _run(build_few_shot(question))


def role_prompt(question):
    return _run(build_role(question))
