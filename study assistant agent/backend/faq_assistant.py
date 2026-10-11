"""Intelligent FAQ assistant.

The LLM answers student queries using a small FAQ knowledge base that is
placed in the system prompt (retrieval-free grounding). If the answer is
not in the knowledge base, the assistant must say so instead of guessing.

EDIT FAQ_KNOWLEDGE_BASE to match your own college / department rules.
"""

from llm import call_llm

FAQ_KNOWLEDGE_BASE = """
EXAMS
- Exam preparation: understand the syllabus, split it into modules, study
  important concepts first, solve previous years' question papers, revise
  regularly and keep the last days only for revision.
- Internal assessments (IA): attend all IA tests; marks are added to the
  semester-end exam marks as per the VTU scheme. Confirm exact weightage
  with your department.
- Supplementary exams: students who fail a subject can write supplementary
  exams; check the college exam cell for dates and fees.

ATTENDANCE
- VTU generally requires a minimum of 75% attendance per subject to be
  eligible for the semester-end exam. Confirm the current rule and any
  condonation process with your department or class mentor.

ASSIGNMENTS AND LABS
- Read the question carefully, follow the required format, finish before
  the deadline and review before submitting.
- Keep your lab record and observation book updated every week.

STUDY PLANNING
- Start with weaker or higher-credit subjects, divide daily hours among
  subjects, include short breaks and fixed revision slots, and avoid new
  topics in the last days before an exam.

PROGRAMMING
- Start with fundamentals (C, Java, Python), practise small problems
  daily, understand the logic before memorising code, then move to data
  structures and algorithms.

PROJECTS
- Choose a problem you understand, list requirements, plan features,
  build step by step, test, and document with a README.

PLACEMENTS
- Focus on programming, data structures and algorithms, DBMS, operating
  systems, computer networks, aptitude, projects, resume and mock
  interviews. For eligibility rules and company schedules, contact the
  placement cell.

STUDENT ACTIVITIES
- Colleges usually have technical clubs, hackathons, sports and cultural
  events. Ask your department or the student affairs office for the list.
""".strip()

FAQ_SYSTEM = (
    "You are the FAQ assistant for college students.\n"
    "Answer ONLY from the FAQ knowledge base below. Be short, clear and "
    "friendly. Use a short numbered list when giving steps.\n"
    "If the knowledge base does not contain the answer, say you do not have "
    "that information and tell the student to check with their department "
    "or the relevant college office. Never invent rules, dates, fees or "
    "percentages.\n\n"
    "FAQ KNOWLEDGE BASE:\n" + FAQ_KNOWLEDGE_BASE
)


def faq_assistant(question):
    answer = call_llm(
        [{"role": "user", "text": question}],
        system=FAQ_SYSTEM,
    )
    prompt = "[SYSTEM]\n" + FAQ_SYSTEM + "\n\n[USER]\n" + question
    return {"answer": answer, "prompt": prompt}
