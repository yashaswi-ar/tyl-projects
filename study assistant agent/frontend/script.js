let selectedTechnique = "zero-shot";

const TECHNIQUE_NAMES = {
    "zero-shot": "Zero-Shot Prompting",
    "few-shot": "Few-Shot Prompting",
    "role": "Role Prompting",
    "faq": "Intelligent FAQ Assistant",
    "compare": "Compare All 3 Techniques"
};

const el = (id) => document.getElementById(id);


function selectTechnique(technique) {
    selectedTechnique = technique;
    el("selected").innerText = "Selected Technique: " + TECHNIQUE_NAMES[technique];

    document.querySelectorAll(".techniques button").forEach((b) => {
        b.classList.toggle("active", b.id === "btn-" + technique);
    });
}


function showSingle(text, prompt) {
    el("compare-result").hidden = true;
    el("single-result").hidden = false;
    el("answer").innerText = text;

    if (prompt) {
        el("prompt-text").innerText = prompt;
        el("prompt-details").hidden = false;
    } else {
        el("prompt-details").hidden = true;
    }
}


function showCompare(results) {
    const grid = el("compare-result");
    grid.innerHTML = "";

    ["zero-shot", "few-shot", "role"].forEach((name) => {
        const card = document.createElement("div");
        card.className = "answer-box";

        const title = document.createElement("h2");
        title.innerText = TECHNIQUE_NAMES[name];

        const answer = document.createElement("p");
        answer.className = "answer-text";
        answer.innerText = results[name].answer;

        const details = document.createElement("details");
        const summary = document.createElement("summary");
        summary.innerText = "Show the prompt sent to the LLM";
        const pre = document.createElement("pre");
        pre.innerText = results[name].prompt;
        details.append(summary, pre);

        card.append(title, answer, details);
        grid.append(card);
    });

    el("single-result").hidden = true;
    grid.hidden = false;
}


async function askAssistant() {
    const question = el("question").value.trim();

    if (!question) {
        alert("Please enter a question.");
        return;
    }

    const button = el("ask-button");
    button.disabled = true;
    showSingle(
        selectedTechnique === "compare"
            ? "Processing all three techniques..."
            : "Processing..."
    );

    try {
        const response = await fetch("/api/ask", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ question: question, technique: selectedTechnique })
        });

        const data = await response.json();

        if (!data.success) {
            showSingle(data.error);
        } else if (data.technique === "compare") {
            showCompare(data.results);
        } else {
            showSingle(data.answer, data.prompt);
        }
    } catch (error) {
        showSingle("Unable to connect to the backend. Is app.py running?");
    } finally {
        button.disabled = false;
    }
}


async function checkMode() {
    try {
        const data = await (await fetch("/api/status")).json();
        el("mock-banner").hidden = !data.mock;
    } catch (error) {
        /* backend not reachable yet; ignore */
    }
}

checkMode();
