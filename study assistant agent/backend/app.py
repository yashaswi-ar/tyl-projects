from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS

from llm import LLMError, is_mock_mode
from study_assistant import zero_shot_prompt, few_shot_prompt, role_prompt
from faq_assistant import faq_assistant

app = Flask(__name__, static_folder="../frontend")
CORS(app)

TECHNIQUES = {
    "zero-shot": zero_shot_prompt,
    "few-shot": few_shot_prompt,
    "role": role_prompt,
    "faq": faq_assistant,
}

COMPARE_ORDER = ["zero-shot", "few-shot", "role"]
MAX_QUESTION_LENGTH = 1000


@app.route("/")
def home():
    return send_from_directory("../frontend", "index.html")


@app.route("/<path:filename>")
def frontend_files(filename):
    return send_from_directory("../frontend", filename)


@app.route("/api/status")
def status():
    return jsonify({"mock": is_mock_mode()})


@app.route("/api/ask", methods=["POST"])
def ask():
    data = request.get_json(silent=True) or {}
    question = str(data.get("question", "")).strip()
    technique = str(data.get("technique", "")).strip()

    if not question:
        return jsonify({"success": False, "error": "Please enter a question."}), 400

    if len(question) > MAX_QUESTION_LENGTH:
        return jsonify({
            "success": False,
            "error": f"Question is too long (max {MAX_QUESTION_LENGTH} characters).",
        }), 400

    try:
        if technique == "compare":
            results = {}
            for name in COMPARE_ORDER:
                results[name] = TECHNIQUES[name](question)
            return jsonify({
                "success": True,
                "technique": "compare",
                "question": question,
                "results": results,
            })

        if technique not in TECHNIQUES:
            return jsonify({"success": False, "error": "Invalid technique."}), 400

        result = TECHNIQUES[technique](question)

    except LLMError as error:
        return jsonify({"success": False, "error": str(error)}), 502

    return jsonify({
        "success": True,
        "technique": technique,
        "question": question,
        "answer": result["answer"],
        "prompt": result["prompt"],
    })


if __name__ == "__main__":
    app.run(debug=True)
