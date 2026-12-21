"""Company-Smart Mock Interview Coach - Scalable Multi-Phase Placement Platform.

Run:  python -m streamlit run app.py
"""
from datetime import date, timedelta
import pandas as pd
import streamlit as st

import config
from archive import Archive, ArchiveError, validate_feedback, validate_questions
from pipeline import CoachPipeline
from agents.rag_chatbot import AgenticRAGKnowledgeBase, AgenticRAGRouter
from resume_parser import extract_resume_text, parse_resume_details, recommend_roles
from study_planner import generate_daily_plan, get_company_schedule
from voice_component import voice_input

st.set_page_config(page_title="Company-Smart Mock Interview Coach", page_icon="🎯", layout="wide")

def _init_session_defaults():
    if "_app_initialized" not in st.session_state:
        st.session_state["_app_initialized"] = True
        st.session_state.setdefault("student_name", "")
        st.session_state.setdefault("student_branch", "")
        st.session_state.setdefault("skills_input", "")
        st.session_state.setdefault("projects_input", "")
        st.session_state.setdefault("show_full_progress", False)


st.markdown(
    """
    <style>
    .top-banner {
        padding: 12px 18px;
        border-radius: 10px;
        background: linear-gradient(90deg, rgba(37,99,235,0.10), rgba(16,185,129,0.10));
        border: 1px solid rgba(37,99,235,0.22);
        margin-bottom: 14px;
    }
    .ideal-box {
        padding: 12px 14px;
        border-radius: 8px;
        background-color: rgba(16,185,129,0.09);
        border-left: 4px solid #10b981;
    }
    .user-box {
        padding: 12px 14px;
        border-radius: 8px;
        background-color: rgba(59,130,246,0.08);
        border-left: 4px solid #3b82f6;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

PAGES = [
    "1 · Prepare Before Mocks",
    "2 · Profile & Role Match",
    "3 · Mock Interview",
    "4 · Coaching Report",
    "5 · Concept Revision Plan",
    "6 · Progress & Insights",
    "7 · Agentic RAG Doc Chatbot",
]
CAT_ICON = {"Aptitude": "🧮", "Technical": "💻", "Programming": "⌨️", "Behavioural": "🤝", "HR": "🗣️"}


def get_pipe() -> CoachPipeline:
    if "pipe" not in st.session_state:
        st.session_state.pipe = CoachPipeline()
    return st.session_state.pipe


def reset_interview():
    for k in ("ctx", "iv", "report"):
        st.session_state.pop(k, None)


def goto(page: str):
    st.session_state["goto"] = page
    st.rerun()


def render_next_interview_banner(pipe: CoachPipeline):
    ctx = st.session_state.get("ctx")
    if not ctx:
        return
    active_company = ctx["profile"].company
    active_role = ctx["profile"].role
    sched = get_company_schedule(active_company, st.session_state.get("custom_interview_date"))
    if sched["scheduled"]:
        when_txt = f"📅 Next {active_company} Interview: **{sched['next_date']}** ({sched['days_left']} days left · {sched['drive_type']})"
    else:
        when_txt = f"📅 {active_company} Drive: **Not scheduled yet**"
    st.markdown(
        f'<div class="top-banner">🎯 <b>Target:</b> {active_company} · {active_role} &nbsp;|&nbsp; {when_txt}</div>',
        unsafe_allow_html=True,
    )


def sidebar(pipe: CoachPipeline):
    st.sidebar.title("🎯 Interview Coach")
    if "goto" in st.session_state:
        st.session_state["nav"] = st.session_state.pop("goto")
    st.sidebar.radio("Navigation", PAGES, key="nav", label_visibility="collapsed")

    st.sidebar.divider()
    demo_mode = st.sidebar.toggle(
        "🎬 Demo Script Mode (same Qs per company)",
        value=st.session_state.get("demo_mode", True),
        key="demo_mode",
        help="ON: Deterministic sequence so selecting the same company/role always serves the exact same questions. OFF: Shuffles & avoids previously seen questions.",
    )
    st.sidebar.caption(
        "Deterministic mode ON: predictable question order."
        if demo_mode
        else "Shuffled mode ON: randomized unseen questions + weak-round boost."
    )

    st.sidebar.divider()
    status = pipe.llm.status()
    use = st.sidebar.toggle(
        "Use AI model (richer feedback, slower)",
        value=status["ok"],
        key="use_llm",
        disabled=not status["ok"],
    )
    pipe.llm.enabled = bool(use and status["ok"])
    if status["ok"]:
        st.sidebar.success(f"AI model: {status['provider']} / {status['model']}")
    elif not pipe.llm.enabled and pipe.llm.provider == "none":
        st.sidebar.info("Fast conversational rule-based mode active.")
    else:
        st.sidebar.warning(f"AI model offline ({status['detail']}). Running fast rule-based mode.")

    a = pipe.archive
    st.sidebar.caption(f"Archive: **{a.source}** · {len(a.questions)} records · {len(a.companies)} companies")
    with st.sidebar.expander("Load institution's 10-year CSV"):
        st.caption("Questions columns: " + ", ".join(config.QUESTION_COLUMNS))
        st.caption("Feedback columns: " + ", ".join(config.FEEDBACK_COLUMNS))
        qf = st.file_uploader("Questions CSV", type="csv", key="qup")
        ff = st.file_uploader("Feedback CSV (optional)", type="csv", key="fup")
        if st.button("Use uploaded archive", disabled=qf is None):
            try:
                q = validate_questions(pd.read_csv(qf))
                f = (
                    validate_feedback(pd.read_csv(ff))
                    if ff
                    else validate_feedback(pd.read_csv(config.SAMPLE_FEEDBACK).iloc[0:0])
                )
                q.to_csv(config.CUSTOM_QUESTIONS, index=False)
                f.to_csv(config.CUSTOM_FEEDBACK, index=False)
                st.session_state.pop("pipe", None)
                reset_interview()
                st.rerun()
            except (ArchiveError, ValueError, KeyError) as exc:
                st.error(f"Could not load archive: {exc}")
        if config.CUSTOM_QUESTIONS.exists() and st.button("Back to sample archive"):
            config.CUSTOM_QUESTIONS.unlink(missing_ok=True)
            config.CUSTOM_FEEDBACK.unlink(missing_ok=True)
            st.session_state.pop("pipe", None)
            reset_interview()
            st.rerun()

    with st.sidebar.expander("🤖 Agent activity trace", expanded=False):
        if pipe.trace.events:
            st.dataframe(pd.DataFrame(pipe.trace.events).iloc[::-1], hide_index=True, use_container_width=True)
        else:
            st.caption("Agents have not run yet.")




def _sync_archive_from_toggles(pipe: CoachPipeline):
    use_ptqb = st.session_state.get("src_ptqb", True)
    use_pkb = st.session_state.get("src_pkb", True)
    use_gen = st.session_state.get("src_generic", False)
    sig = f"{use_ptqb}:{use_pkb}:{use_gen}"
    if st.session_state.get("_archive_sig") != sig or getattr(pipe.archive, "use_ptqb", None) != use_ptqb or getattr(pipe.archive, "use_pkb", None) != use_pkb or getattr(pipe.archive, "use_generic_sample", None) != use_gen:
        from archive import Archive
        pipe.archive = Archive(use_ptqb=use_ptqb, use_pkb=use_pkb, use_generic_sample=use_gen)
        pipe.retrieval.archive = pipe.archive
        st.session_state["_archive_sig"] = sig


def page_prepare_before_mocks(pipe: CoachPipeline):
    _sync_archive_from_toggles(pipe)
    st.header("1 · Prepare Before Mocks (CMRIT Prep Vault & Senior Experiences)")
    st.caption(
        "Study questions, CMRIT PKB senior recruitment rounds, and web experiences first—**no name or profile required**. "
        "Your selected company becomes the default target, and you can jump to **Profile & Role Match** whenever you're ready for a mock."
    )

    # 4 Independent Source Checkboxes (any 1, any 2, any 3, or all 4)
    c_b1, c_b2, c_b3, c_b4 = st.columns(4)
    c_b1.checkbox("🏫 CMRIT PTQB Bank", value=st.session_state.get("src_ptqb", True), key="src_ptqb", help="CMRIT ISE PTQB question bank")
    c_b2.checkbox("📘 CMRIT PKB & Seniors", value=st.session_state.get("src_pkb", True), key="src_pkb", help="CMRIT PKB questions & senior recruitment experiences")
    c_b3.checkbox("🌐 Web Search (GFG / LC / TUF)", value=st.session_state.get("src_web", False), key="src_web", help="GeeksforGeeks, LeetCode, takeUforward (Striver), AmbitionBox, Glassdoor & web snippets")
    c_b4.checkbox("📄 Generic Sample Qs", value=st.session_state.get("src_generic", False), key="src_generic", help="Generic baseline sample questions (unchecked by default for pure company prep)")
    _sync_archive_from_toggles(pipe)

    a = pipe.archive
    company_opts = a.companies if a.companies else ["TCS", "Infosys", "Accenture", "Wipro", "Cognizant"]
    default_co = st.session_state.get("selected_company") or company_opts[0]
    if default_co not in company_opts:
        default_co = company_opts[0]
    idx_co = company_opts.index(default_co)

    rec_df = pipe.cmrit_intel.rec_df
    available_years = ["All Years"]
    if not rec_df.empty and "year" in rec_df.columns:
        yrs = sorted(rec_df["year"].dropna().astype(str).unique().tolist(), reverse=True)
        available_years.extend(yrs)

    f1, f2, f3, f4, f5 = st.columns([1.3, 1.1, 1.1, 1.1, 1.4])
    company = f1.selectbox("Company", company_opts, index=idx_co, key="prep_vault_company") or company_opts[0]
    st.session_state["selected_company"] = company

    co_safe = str(company or "TCS")
    sub = a.questions[a.questions["company"].astype(str).str.lower() == co_safe.lower()].copy()
    cat_filter = f2.selectbox("Category", ["All"] + config.CATEGORIES, key="prep_cat_filter")
    year_filter = f3.selectbox("Academic Year", available_years, key="prep_year_filter")
    sort_order = f4.selectbox("Sort By", ["Most Asked", "Newest Year First", "Oldest Year First"], key="prep_sort_order")
    search_q = f5.text_input("Search topic / keyword", key="prep_search_q", placeholder="e.g. SQL, OOP, DSA, HR...")

    if cat_filter != "All":
        sub = sub[sub["category"] == cat_filter]
    if year_filter != "All Years":
        yr_end = year_filter.split("-")[-1]
        sub = sub[sub["year"].astype(str).str.contains(yr_end, na=False)]
    if search_q.strip():
        s_low = search_q.strip().lower()
        sub = sub[
            sub["question"].str.lower().str.contains(s_low, na=False)
            | sub["topic"].str.lower().str.contains(s_low, na=False)
            | sub["expected_keywords"].str.lower().str.contains(s_low, na=False)
        ]

    if sort_order == "Newest Year First":
        sub = sub.sort_values(["year", "times_asked"], ascending=[False, False]).reset_index(drop=True)
    elif sort_order == "Oldest Year First":
        sub = sub.sort_values(["year", "times_asked"], ascending=[True, False]).reset_index(drop=True)
    else:
        sub = sub.sort_values(["times_asked", "year"], ascending=[False, False]).reset_index(drop=True)

    intel = pipe.cmrit_intel.gather(
        company,
        st.session_state.get("selected_role", "Software Engineer"),
        student_experience_query=search_q,
        use_ptqb=st.session_state.get("src_ptqb", True),
        use_pkb=st.session_state.get("src_pkb", True),
        use_live_web=st.session_state.get("src_web", False),
        year_filter=year_filter,
    )

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Filtered Prep Qs", len(sub))
    m2.metric("CMRIT PKB Senior Drives", intel["rec_count"])
    m3.metric("PKB Bank Qs", intel["pkb_count"])
    m4.metric("Web Blog / Forum Items", len(intel["web_experiences"]))



    t1, t2, t3, t4 = st.tabs([
        f"📋 Practice Questions ({len(sub)})",
        f"🎓 Senior Recruitment Experiences ({intel['rec_count']})",
        f"🌐 Web Experiences (GFG / LC / TUF) ({len(intel['web_experiences'])})",
        "📄 Company Job Descriptions (JDs)",
    ])

    with t1:
        from agents.evaluator import build_ideal_answer
        show_model = st.toggle("Show crisp spoken model answer & key concepts", value=True, key="prep_show_model")
        for idx, row in sub.head(40).iterrows():
            q_dict = row.to_dict()
            asked_badge = f"Asked {row['times_asked']}x · Batch/Year: {row['year']}"
            title = f"{CAT_ICON.get(row['category'], '')} [{row['category']} · {row['topic']}] {row['question']} — *{asked_badge}*"
            with st.expander(title, expanded=(idx < 2)):
                if show_model:
                    st.markdown(f"**Direct Spoken Answer:** {build_ideal_answer(q_dict)}")
                    if row.get("follow_up"):
                        st.caption(f"**Likely Follow-up:** _{row['follow_up']}_")

    with t2:
        st.caption("Structured CMRIT PKB senior experiences (Aptitude, JAM/GD, Exam Pattern, Technical & HR rounds) with **When Asked** year tags.")
        r_df = intel["recruitment_experiences"]
        if r_df.empty:
            st.info("No senior recruitment process rows for this exact company/year filter. Try 'All Years' or pick another company.")
        else:
            if sort_order == "Oldest Year First":
                r_df = r_df.sort_values("year", ascending=True)
            else:
                r_df = r_df.sort_values("year", ascending=False)
            for _, r_row in r_df.head(25).iterrows():
                with st.container(border=True):
                    hc1, hc2 = st.columns([3, 1.2])
                    hc1.markdown(f"**{r_row['company']}** · Branch: `{r_row.get('branch', 'All')}`" + (f" · CTC: `{r_row['ctc']}`" if r_row.get("ctc") else ""))
                    hc2.markdown(f"🗓️ **When Asked:** `{r_row.get('year', 'N/A')}`")
                    if r_row.get("exam_pattern"):
                        st.write(f"**Exam Pattern:** {r_row['exam_pattern']}")
                    if r_row.get("aptitude_round"):
                        st.write(f"**Aptitude Round:** {r_row['aptitude_round']}")
                    if r_row.get("jam_gd"):
                        st.write(f"**JAM / GD:** {r_row['jam_gd']}")
                    if r_row.get("technical_focus"):
                        st.write(f"**Technical / Coding Focus:** {r_row['technical_focus']}")
                    if r_row.get("interview_experience"):
                        st.write(f"**Interview Experience:** {r_row['interview_experience']}")
                    st.caption(f"Source: `{r_row.get('source_file', 'CMRIT PKB')}`")

    with t3:
        if not st.session_state.get("src_web", False):
            st.info("Check **🌐 Web Search (GFG / LC / TUF)** above to load GeeksforGeeks, LeetCode, takeUforward (Striver), AmbitionBox, Glassdoor, and web search experiences.")
        elif not intel["web_experiences"]:
            st.info("No web interview experiences matched this filter.")
        else:
            for w in intel["web_experiences"]:
                with st.container(border=True):
                    wc1, wc2 = st.columns([3, 1.3])
                    wc1.markdown(f"**{w['source']}** · `{w['topic']}`")
                    wc2.markdown(f"🗓️ **When:** `{w['asked_when']}`")
                    st.write(w["question"])
                    st.caption(w["experience_note"])

    with t4:
        jd_df = pipe.cmrit_intel._load_csv(config.CMRIT_JOB_DESCRIPTIONS, ["company", "title", "summary", "source_file"])
        j_sub = jd_df[jd_df["company"].astype(str).str.lower() == str(company or "TCS").lower()] if not jd_df.empty else pd.DataFrame()
        if j_sub.empty:
            st.info("No saved JD file for this company in the current JD archive.")
        else:
            for _, j_row in j_sub.iterrows():
                with st.expander(f"📄 {j_row['company']} — {j_row['title']} ({j_row['source_file']})", expanded=True):
                    st.write(j_row["summary"])

    st.divider()
    if st.button("🎯 Proceed for Mock Practice Interview ▶", type="primary", use_container_width=True):
        goto(PAGES[1])


def page_profile(pipe: CoachPipeline):
    st.header("Step 1 · Student Profile, Resume & Role Match")
    st.info(
        "Note: Practice honestly without cheating or using fake inputs to receive accurate performance "
        "feedback and identify your actual areas for improvement."
    )
    a = pipe.archive
    left, right = st.columns([1.15, 1.0], gap="large")

    with left:
        st.subheader("1A. Student Details & Resume / Skills")
        st.caption("Enter your student details manually below; CMRIT PTQB & web interview experiences are retrieved automatically during plan prep and on Step 2.")
        uploaded_resume = st.file_uploader(
            "Upload Resume (PDF, DOCX, or TXT) — optional",
            type=["pdf", "docx", "txt"],
            key="resume_upload",
        )
        if uploaded_resume is not None:
            file_sig = f"{uploaded_resume.name}:{uploaded_resume.size}"
            if st.session_state.get("_last_resume_sig") != file_sig:
                raw_txt = extract_resume_text(uploaded_resume.name, uploaded_resume.getvalue())
                parsed = parse_resume_details(raw_txt)
                st.session_state["_last_resume_sig"] = file_sig
                st.session_state["resume_text"] = parsed["raw_text"]
                if parsed["skills"]:
                    st.session_state["skills_input"] = ", ".join(parsed["skills"])
                if parsed["projects"] and not st.session_state.get("projects_input"):
                    st.session_state["projects_input"] = parsed["projects"]
                st.toast(f"Extracted {len(parsed['skills'])} skills from {uploaded_resume.name}!")

        c1, c2 = st.columns(2)
        name = c1.text_input("Student Name *", value=st.session_state.get("student_name", ""), key="student_name", placeholder="e.g. Asha Rao")
        branch = c2.text_input("Branch", value=st.session_state.get("student_branch", ""), key="student_branch", placeholder="e.g. CSE / ISE")

        skills_str = st.text_input(
            "Technical Skills * (comma-separated, or auto-filled from resume)",
            value=st.session_state.get("skills_input", ""),
            key="skills_input",
            placeholder="java, sql, python, dsa, oop, dbms, react, git...",
        )
        typed_skills = [s.strip() for s in skills_str.replace(";", ",").split(",") if s.strip()]
        if typed_skills:
            st.caption(f"✅ **{len(typed_skills)} skill(s) detected:** " + " · ".join(f"`{s}`" for s in typed_skills))

        c3, c4 = st.columns(2)
        company = c3.selectbox("Target Company *", a.companies, key="selected_company")
        all_roles = list(dict.fromkeys(list(config.ROLE_CATALOG.keys()) + a.roles()))
        recs = recommend_roles(typed_skills, all_roles)
        top_rec_role = recs[0]["role"] if recs else all_roles[0]
        default_role_idx = all_roles.index(top_rec_role) if top_rec_role in all_roles else 0
        role = c4.selectbox("Target Job Role *", all_roles, index=default_role_idx, key="selected_role")

        c5, c6, c7 = st.columns(3)
        cgpa = c5.number_input("CGPA (optional)", min_value=0.0, max_value=10.0, value=0.0, step=0.1)
        length = c6.selectbox("Interview Length", list(config.SESSION_PLANS), index=1)
        has_iv_date = c7.checkbox("Set interview date", value=False, key="has_iv_date")
        iv_date_val = None
        if has_iv_date:
            iv_date_val = st.date_input("Interview Date", value=date.today() + timedelta(days=10), min_value=date.today(), key="profile_iv_date")
        projects = st.text_area(
            "Key Projects (one per line)",
            value=st.session_state.get("projects_input", ""),
            key="projects_input",
            height=75,
        )
        exp_query = st.text_input(
            "Student Interview Experience Focus / Topic (optional filter)",
            value=st.session_state.get("exp_query_input", ""),
            key="exp_query_input",
            placeholder="e.g. SQL joins, OOP polymorphism, Linked List, 2025 drive...",
        )
        src_c1, src_c2 = st.columns(2)
        src_c3, src_c4 = st.columns(2)
        use_ptqb = src_c1.checkbox(
            "🏫 Include CMRIT PTQB Bank",
            value=st.session_state.get("src_ptqb", True),
            key="src_ptqb",
            help="Include matching questions from CMRIT ISE PTQB (2024–2026).",
        )
        use_pkb = src_c2.checkbox(
            "📘 Include CMRIT PKB & Seniors",
            value=st.session_state.get("src_pkb", True),
            key="src_pkb",
            help="Include CMRIT PKB questions & senior recruitment experiences.",
        )
        live_web = src_c3.checkbox(
            "🌐 Include Web Search (GFG / LC / TUF)",
            value=st.session_state.get("src_web", False),
            key="src_web",
            help="Include web interview experiences (GeeksforGeeks, LeetCode, takeUforward, AmbitionBox, Glassdoor).",
        )
        use_generic = src_c4.checkbox(
            "📄 Include Generic Sample Qs",
            value=st.session_state.get("src_generic", False),
            key="src_generic",
            help="Include generic baseline sample questions.",
        )
        _sync_archive_from_toggles(pipe)

        b1, b2 = st.columns(2)
        prepare_clicked = b1.button("Prepare Mock Interview Plan", type="primary", use_container_width=True)
        prep_vault_clicked = b2.button("📖 Study Company Qs First", use_container_width=True)

    with right:
        st.subheader("1B. Schedule & Role Fit")
        sched = get_company_schedule(company)
        if sched["scheduled"]:
            st.info(
                f"**{company} Drive:** {sched['next_date']} (**{sched['days_left']} days left**) · "
                f"{sched['drive_type']} ({sched['venue']})"
            )
        else:
            st.warning(
                f"**{company} Drive:** Not scheduled yet. You can review archive questions or follow the "
                "**Concept Revision Plan** on Step 5."
            )

        if not typed_skills and not st.session_state.get("resume_text"):
            st.info("Upload your resume or enter skills on the left to see role match scores.")
            with st.expander("Preview Available Job Roles", expanded=False):
                for r in recs:
                    st.write(f"- **{r['role']}** — {r['summary']}")
        else:
            for r in recs:
                badge = "🌟 Recommended" if r["recommended"] else "Available Role"
                matched_txt = ", ".join(r["matched_skills"]) if r["matched_skills"] else "Add matching skills to boost fit"
                with st.container(border=True):
                    rc1, rc2 = st.columns([3, 1])
                    rc1.markdown(f"**{r['role']}** · `{badge}`")
                    rc2.markdown(f"**{r['match_pct']}% fit**")
                    st.caption(f"{r['summary']} — **Matched:** {matched_txt}")

    if prep_vault_clicked:
        goto(PAGES[0])

    if prepare_clicked:
        reset_interview()
        if iv_date_val:
            st.session_state["custom_interview_date"] = iv_date_val.isoformat()
        elif not has_iv_date:
            st.session_state.pop("custom_interview_date", None)
        ctx = pipe.prepare(
            {
                "name": name,
                "branch": branch,
                "cgpa": cgpa,
                "skills": skills_str,
                "company": company,
                "role": role,
                "projects": projects,
                "resume_text": st.session_state.get("resume_text", ""),
            },
            length,
            demo_mode=st.session_state.get("demo_mode", True),
            experience_query=exp_query,
            use_ptqb=use_ptqb,
            use_pkb=use_pkb,
            use_generic_sample=use_generic,
            use_live_web=live_web,
        )
        if ctx["issues"]:
            for i in ctx["issues"]:
                st.error(i)
        else:
            st.session_state.ctx = ctx
            st.session_state.iv = {
                "idx": 0,
                "stage": "ask",
                "paused": False,
                "answer": "",
                "followup": "",
                "results": [],
                "ev": None,
                "turns": [],
                "seen": None,
                "voice": True,
            }

    ctx = st.session_state.get("ctx")
    if ctx:
        st.divider()
        p = ctx["profile"]
        intel = ctx.get("intel") or {}
        st.success(
            f"Ready, **{p.name}**! {len(ctx['plan'])} questions planned for **{p.company} · {p.role}** "
            f"(CMRIT PTQB matches: **{intel.get('ptqb_count', 0)}** · Web experiences: **{len(intel.get('web_experiences', []))}**)."
        )
        if intel.get("web_experiences"):
            with st.expander(f"🌐 CMRIT Placement Intelligence Agent · Web & PTQB Insights for {p.company}", expanded=False):
                for w in intel["web_experiences"]:
                    st.markdown(f"- **[{w['asked_when']}] {w['source']}** ({w['topic']}): _{w['question']}_ — {w['experience_note']}")
        plan_df = pd.DataFrame(ctx["plan"])
        mix = plan_df.groupby("category", sort=False).size().rename("questions").reset_index()
        c1, c2 = st.columns([1, 2.2])
        c1.dataframe(mix, hide_index=True, use_container_width=True)
        c2.dataframe(
            plan_df[["category", "topic", "difficulty", "times_asked", "question"]].rename(
                columns={"times_asked": "asked in archive"}
            ),
            hide_index=True,
            use_container_width=True,
        )
        if st.button("Start Mock Interview ▶", type="primary"):
            goto(PAGES[2])


def page_prep_vault(pipe: CoachPipeline):
    st.header("Step 2 · Company Prep Vault")
    a = pipe.archive
    default_co = st.session_state.get("selected_company", a.companies[0])
    idx_co = a.companies.index(default_co) if default_co in a.companies else 0

    f1, f2, f3, f4 = st.columns([1.2, 1.2, 1.2, 1.4])
    company = f1.selectbox("Select Company", a.companies, index=idx_co, key="vault_company")
    st.session_state["selected_company"] = company
    co_safe = str(company or "TCS")
    sub = a.questions[a.questions["company"].astype(str).str.lower() == co_safe.lower()].copy()

    cat_filter = f2.selectbox("Round / Category", ["All"] + config.CATEGORIES)
    topics = ["All"] + sorted(sub["topic"].unique().tolist())
    topic_filter = f3.selectbox("Topic", topics)
    search_q = f4.text_input("Search keyword", placeholder="e.g. join, palindrome, deadlock")

    if cat_filter != "All":
        sub = sub[sub["category"] == cat_filter]
    if topic_filter != "All":
        sub = sub[sub["topic"] == topic_filter]
    if search_q.strip():
        s_low = search_q.strip().lower()
        sub = sub[
            sub["question"].str.lower().str.contains(s_low, na=False)
            | sub["topic"].str.lower().str.contains(s_low, na=False)
            | sub["expected_keywords"].str.lower().str.contains(s_low, na=False)
        ]

    sub = sub.sort_values(["times_asked", "year"], ascending=[False, False]).reset_index(drop=True)
    tab1, tab2, tab3, tab4 = st.tabs([
        f"📋 All Questions ({len(sub)})",
        "💻 Coding & SQL Set",
        "📊 Historical Topics & Notes",
        "🏫 CMRIT PTQB & Web Experiences",
    ])

    with tab1:
        show_answers = st.toggle("Show crisp spoken model answers & key concepts", value=True)
        from agents.evaluator import build_ideal_answer

        for idx, row in sub.iterrows():
            q_dict = row.to_dict()
            header = f"{CAT_ICON.get(row['category'], '')} [{row['category']} · {row['topic']} · {row['year']}] {row['question']} (Asked {row['times_asked']}x)"
            with st.expander(header, expanded=(idx < 3)):
                if show_answers:
                    st.markdown(f"**Direct Spoken Answer:** {build_ideal_answer(q_dict)}")
                    kws = [k.split("|")[0].strip() for k in row["expected_keywords"].split(";") if k.strip()]
                    st.caption("**Key concepts:** " + ", ".join(kws))
                    if row["follow_up"]:
                        st.caption(f"**Follow-up probe:** _{row['follow_up']}_")

    with tab2:
        coding_df = a.questions[
            (a.questions["company"].str.lower() == company.lower())
            & (a.questions["category"] == "Programming")
        ].sort_values(["times_asked", "year"], ascending=[False, False])
        if coding_df.empty:
            st.info("No coding records for this company in the current archive.")
        else:
            from agents.evaluator import build_ideal_answer
            for _, row in coding_df.iterrows():
                with st.container(border=True):
                    st.markdown(f"**{row['topic']}** (Difficulty {row['difficulty']}/3 · Asked {row['times_asked']}x)")
                    st.write(row["question"])
                    st.markdown(f"**Approach:** {build_ideal_answer(row.to_dict())}")

    with tab3:
        c1, c2 = st.columns(2)
        c1.subheader("Most Tested Topics")
        c1.bar_chart(a.topic_frequency(company).head(10).set_index("topic"), horizontal=True)
        c2.subheader("Round Distribution")
        c2.bar_chart(a.category_mix(company).set_index("category"), horizontal=True)
        st.subheader(f"Historical {company} Interviewer Feedback")
        for _, f in a.feedback_for(company).iterrows():
            st.write(f"- **{f['theme']}** ({f['share_pct']}%): {f['detail']}")


    with tab4:
        st.subheader(f"CMRIT ISE PTQB (2024–2026) & Web Experiences · {company}")
        intel = pipe.cmrit_intel.gather(
            company,
            st.session_state.get("selected_role", "Software Engineer"),
            student_experience_query=search_q,
            use_ptqb=st.session_state.get("cmrit_use_ptqb", True),
            use_live_web=st.session_state.get("cmrit_live_web", False),
        )
        c_pt, c_web = st.columns(2)
        with c_pt:
            st.markdown(f"**🏫 CMRIT ISE PTQB Bank ({intel['ptqb_count']} questions)**")
            pt_df = intel["ptqb_questions"]
            if pt_df.empty:
                st.info("No direct company match in CMRIT PTQB; try selecting Epicor, Eurofins, Maersk, Infosys, Accenture, or Ellucian.")
            else:
                st.dataframe(
                    pt_df[["year", "category", "topic", "question"]].rename(columns={"year": "Batch Year"}),
                    hide_index=True,
                    use_container_width=True,
                )
        with c_web:
            st.markdown(f"**🌐 Web Interview Experiences ({len(intel['web_experiences'])} insights)**")
            for w in intel["web_experiences"]:
                with st.container(border=True):
                    st.markdown(f"**{w['source']}** · `{w['asked_when']}`")
                    st.write(w["question"])
                    st.caption(w["experience_note"])


def page_interview(pipe: CoachPipeline):
    st.header("Step 3 · Mock Interview")
    ctx, iv = st.session_state.get("ctx"), st.session_state.get("iv")
    if not ctx:
        st.info("Complete Step 1 first to start your session.")
        if st.button("Go to Step 1"):
            goto(PAGES[0])
        return

    plan, n = ctx["plan"], len(ctx["plan"])
    company = ctx["profile"].company
    i = iv["idx"]
    if i >= n:
        st.success("All questions completed!")
        if st.button("Generate Report", type="primary"):
            finish_interview(pipe)
        return

    q = plan[i]
    top_l, top_mid, top_r = st.columns([2.5, 1.2, 0.9])
    top_l.progress(i / n, text=f"{company} · {ctx['profile'].role} · Question {i + 1} of {n}")
    voice = top_mid.toggle(
        "🎙 Voice Mode",
        value=iv.get("voice", True),
        key="voice_toggle",
        help="ON: interviewer speaks & listens. OFF: pure text mode.",
    )
    if top_r.button("⏸ Pause", use_container_width=True):
        iv["paused"] = True
        st.rerun()
    iv["voice"] = voice

    if iv.get("paused"):
        st.warning("Interview paused. Take a breather, resume this question, or end below to generate your report.")
        if st.button("▶ Resume Interview", type="primary"):
            iv["paused"] = False
            st.rerun()

    def submit(answer, fu="", fua=""):
        pr = pipe.delivery(iv["turns"])
        ev = pipe.evaluate(q, answer, fu, fua, company, presence=pr)
        ev["presence"] = pr
        pipe.record(ctx["session_id"], q, ev)
        iv["results"].append({"q": q, "ev": ev})
        iv["ev"], iv["stage"], iv["paused"] = ev, "feedback", False
        st.rerun()

    def spoken_feedback(ev):
        first = ev["feedback"].split(". ")[0].rstrip(".")
        return f"Thank you. You scored {ev['overall']} out of 10. {first}."

    heard = None
    if voice and not iv.get("paused"):
        sid = ctx["session_id"]
        if iv["stage"] == "ask":
            nonce, say, listen = f"s{sid}-q{i}", f"{pipe.interviewer.opener(q, i, n)} {q['question']}", True
        elif iv["stage"] == "followup":
            nonce, say, listen = f"s{sid}-f{i}", iv["followup"], True
        else:
            nonce, say, listen = f"s{sid}-r{i}", spoken_feedback(iv["ev"]), False
        got = voice_input(speak=say, nonce=nonce, listen=listen)
        if got and got.get("nonce") == nonce and got.get("seq") != iv.get("seen") and listen:
            iv["seen"] = got["seq"]
            heard = got

    def take_voice(h):
        iv["turns"].append({"spoken": True, "transcript": h["transcript"], "duration": h.get("duration", 0)})
        return h["transcript"].strip()

    col_q, col_a = st.columns([1.05, 1.15], gap="large")

    with col_q:
        with st.container(border=True):
            st.caption(pipe.interviewer.opener(q, i, n))
            st.markdown(f"### {CAT_ICON.get(q['category'], '')} {q['question']}")
            st.caption(
                f"**Round:** {q['category']} · **Topic:** {q['topic']} · "
                f"**Difficulty:** {q['difficulty']}/3 · **Asked:** {q['times_asked']}x"
            )
            if iv["stage"] in ("followup", "feedback"):
                st.divider()
                st.info(f"**Interviewer Follow-Up:** {iv['followup']}")

        if iv["results"]:
            with st.expander(f"Completed Questions ({len(iv['results'])}/{n})", expanded=False):
                for idx_r, item in enumerate(iv["results"], 1):
                    st.write(f"**Q{idx_r}** ({item['q']['topic']}): **{item['ev']['overall']}/10**")

    with col_a:
        if iv["stage"] == "ask":
            with st.container(border=True):
                st.subheader("Your Response")
                if voice and heard:
                    spoken_txt = take_voice(heard)
                    edited_box = (st.session_state.get(f"ans_{i}") or "").strip()
                    iv["answer"] = edited_box or spoken_txt
                    prelim = pipe.first_look(q, iv["answer"])
                    iv["followup"] = pipe.follow_up(q, iv["answer"], prelim, company)
                    iv["stage"] = "followup"
                    st.rerun()

                ans = st.text_area(
                    "Answer (edit any misheard words before submitting)",
                    key=f"ans_{i}",
                    height=170,
                    placeholder="Speak or type your answer, then click Submit Answer...",
                )
                c1, c2 = st.columns(2)
                if c1.button("Submit Answer ▶", type="primary", disabled=not ans.strip(), use_container_width=True):
                    iv["answer"] = ans.strip()
                    prelim = pipe.first_look(q, iv["answer"])
                    iv["followup"] = pipe.follow_up(q, iv["answer"], prelim, company)
                    iv["stage"] = "followup"
                    st.rerun()
                if c2.button("Skip Question", use_container_width=True):
                    submit("")

        elif iv["stage"] == "followup":
            with st.container(border=True):
                st.subheader("Follow-Up Reply")
                st.caption(f"**Your initial answer:** {iv['answer']}")
                if voice and heard:
                    spoken_fu = take_voice(heard)
                    edited_fu = (st.session_state.get(f"fu_{i}") or "").strip()
                    submit(iv["answer"], iv["followup"], edited_fu or spoken_fu)

                fa = st.text_area(
                    "Reply to follow-up (edit before submitting if needed)",
                    key=f"fu_{i}",
                    height=135,
                    placeholder="Give a concise, direct reply...",
                )
                c1, c2 = st.columns(2)
                if c1.button("Submit Reply & Compare ▶", type="primary", disabled=not fa.strip(), use_container_width=True):
                    submit(iv["answer"], iv["followup"], fa.strip())
                if c2.button("Skip Follow-Up", use_container_width=True):
                    submit(iv["answer"], iv["followup"], "")

        else:
            ev = iv["ev"]
            with st.container(border=True):
                st.subheader(f"Evaluation & Ideal Comparison · {ev['overall']}/10")
                mcols = st.columns(len(config.CRITERIA))
                for col, (k, label) in zip(mcols, config.CRITERIA.items()):
                    col.metric(label.split()[0], f"{ev['scores'][k]}")

                cmp1, cmp2 = st.columns(2)
                with cmp1:
                    st.markdown("**🧑 Your Answer**")
                    st.markdown(f'<div class="user-box">{ev["answer"] or "<i>(Skipped)</i>"}</div>', unsafe_allow_html=True)
                with cmp2:
                    st.markdown("**✨ Ideal Spoken Answer**")
                    st.markdown(f'<div class="ideal-box">{ev.get("ideal_answer", "")}</div>', unsafe_allow_html=True)

                st.write(f"**Coach Note:** {ev['feedback']}")
                if ev["matched"]:
                    st.caption("✅ **Concepts hit:** " + ", ".join(ev["matched"]))
                if ev["missing"]:
                    st.caption("➕ **Missing concepts:** " + ", ".join(ev["missing"]))
                pr = ev.get("presence")
                if pr and pr.get("score") is not None:
                    bits = [f"delivery {pr['score']}/10"]
                    if pr.get("wpm"):
                        bits.append(f"{pr['wpm']} wpm")
                    st.caption("🎙 " + " · ".join(bits) + (" — " + " ".join(pr["tips"][:2]) if pr["tips"] else ""))

                last = i + 1 >= n
                if st.button("Finish & View Report ▶" if last else "Next Question ▶", type="primary", use_container_width=True):
                    iv["idx"] += 1
                    iv.update(stage="ask", answer="", followup="", ev=None, turns=[])
                    if last:
                        finish_interview(pipe)
                    st.rerun()

    if iv["idx"] < n:
        st.divider()
        if st.button("End Interview & Generate Report", type="primary", key="end_interview_btn"):
            if iv["results"]:
                finish_interview(pipe)
            else:
                st.warning("Answer or skip at least one question before generating a report.")


def finish_interview(pipe: CoachPipeline):
    ctx, iv = st.session_state.ctx, st.session_state.iv
    if not iv["results"]:
        st.warning("Answer at least one question first.")
        return
    st.session_state.report = pipe.finish(ctx, iv["results"])
    goto(PAGES[3])


def page_report(pipe: CoachPipeline):
    st.header("Step 4 · Coaching Report")
    rep, ctx, iv = st.session_state.get("report"), st.session_state.get("ctx"), st.session_state.get("iv")
    if not rep:
        st.info("Finish a mock interview to view your coaching report.")
        return
    p = ctx["profile"]
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Overall Score", f"{rep['overall']}/10")
    c2.metric("Readiness", rep["readiness"])
    cmp_ = rep["comparison"]
    c3.metric("Change vs Last Run", f"{cmp_['delta']:+}" if cmp_ else "First run", delta=cmp_["delta"] if cmp_ else None)
    if c4.button("📅 Concept Revision Plan", type="primary", use_container_width=True):
        goto(PAGES[4])

    st.write(rep["summary"])

    a, b = st.columns(2)
    a.subheader("Scores by Criterion")
    a.bar_chart(pd.Series({config.CRITERIA[k]: v for k, v in rep["criteria_avg"].items()}), horizontal=True)
    b.subheader("Scores by Round")
    b.bar_chart(pd.Series(rep["category_avg"]), horizontal=True)

    pr = rep.get("presence")
    if pr:
        st.subheader("🎙 Spoken Delivery (Presence Agent)")
        cols = st.columns(3)
        cols[0].metric("Delivery Score", f"{pr['score']}/10")
        cols[1].metric("Speaking Pace", f"{pr['wpm']} wpm" if pr["wpm"] else "-")
        cols[2].metric("Filler Words", pr["fillers"])
        for t in pr["tips"]:
            st.write(f"- {t}")

    s, w = st.columns(2)
    s.subheader("💪 Strengths")
    for x in rep["strengths"] or ["Keep practising to build clear strengths."]:
        s.write(f"- {x}")
    w.subheader("🎯 Improve Next")
    for x in rep["weaknesses"] or ["No major weak area in this session."]:
        w.write(f"- {x}")

    if rep["gaps"]:
        st.subheader("Knowledge Gaps")
        st.dataframe(
            pd.DataFrame([{"Topic": g["topic"], "Score": g["score"], "Missing Concepts": ", ".join(g["missing"])} for g in rep["gaps"]]),
            hide_index=True,
            use_container_width=True,
        )

    st.subheader(f"Historical {p.company} Interviewer Feedback")
    for pt in rep["patterns"]:
        flag = "🔴 " if pt["matches_you"] else "⚪ "
        st.write(f"{flag}**{pt['theme']}** — {pt['detail']} _({pt['mentions']} of {pt['total']} records)_")

    st.subheader("Question-by-Question Review")
    for k, r in enumerate(iv["results"], 1):
        with st.expander(f"{k}. {r['q']['question']} — {r['ev']['overall']}/10", expanded=(k == 1)):
            cc1, cc2 = st.columns(2)
            cc1.markdown("**Your Answer:**")
            cc1.info(r["ev"]["answer"] or "(skipped)")
            cc2.markdown("**Ideal Model Answer:**")
            cc2.success(r["ev"].get("ideal_answer", ""))
            if r["ev"]["follow_up"]:
                st.write(f"**Follow-up:** {r['ev']['follow_up']} | **Your reply:** {r['ev']['follow_up_answer'] or '(skipped)'}")
            st.write(f"**Feedback:** {r['ev']['feedback']}")

    b1, b2 = st.columns(2)
    b1.download_button(
        "⬇ Download Report (Markdown)",
        rep["markdown"],
        file_name=f"interview_report_{p.name.replace(' ', '_')}.md",
        mime="text/markdown",
        use_container_width=True,
    )
    if b2.button("Take Another Mock Interview", use_container_width=True):
        goto(PAGES[0])


def page_daily_plan_and_leave(pipe: CoachPipeline):
    st.header("Step 5 · Concept Revision Plan")
    ctx = st.session_state.get("ctx")
    rep = st.session_state.get("report")
    a = pipe.archive

    default_co = ctx["profile"].company if ctx else st.session_state.get("selected_company", a.companies[0])
    default_role = ctx["profile"].role if ctx else st.session_state.get("selected_role", "Software Engineer")
    all_roles = list(dict.fromkeys(list(config.ROLE_CATALOG.keys()) + a.roles()))

    c1, c2, c3, c4 = st.columns([1.2, 1.2, 1.2, 1.2])
    company = c1.selectbox(
        "Company",
        a.companies,
        index=a.companies.index(default_co) if default_co in a.companies else 0,
        key="plan_company",
    )
    role = c2.selectbox(
        "Role",
        all_roles,
        index=all_roles.index(default_role) if default_role in all_roles else 0,
        key="plan_role",
    )
    prep_level = c3.selectbox(
        "Level",
        ["Beginner", "Basics Done", "Intermediate"],
        index=1,
    )
    use_custom_dt = c4.checkbox(
        "Enter interview date",
        value=bool(st.session_state.get("custom_interview_date")),
        key="plan_has_date",
    )
    chosen_dt_str = None
    if use_custom_dt:
        default_d = date.today() + timedelta(days=10)
        if st.session_state.get("custom_interview_date"):
            try:
                default_d = max(date.today(), date.fromisoformat(st.session_state["custom_interview_date"]))
            except ValueError:
                pass
        picked = st.date_input("Interview Date", value=default_d, min_value=date.today(), key="plan_iv_date")
        chosen_dt_str = picked.isoformat()
        st.session_state["custom_interview_date"] = chosen_dt_str
    else:
        st.session_state.pop("custom_interview_date", None)

    sched = get_company_schedule(company, chosen_dt_str)
    weak_topics = [g["topic"] for g in rep["gaps"]] if rep and rep.get("gaps") else []
    top_topics_df = a.topic_frequency(company)
    company_topics = top_topics_df["topic"].head(6).tolist() if not top_topics_df.empty else []

    if sched["scheduled"]:
        plan_days = sched["days_left"]
        st.caption(f"Interview: **{sched['next_date']}** ({plan_days} days left)")
    else:
        plan_days = 14
        st.caption("No interview date set — using a **14-day** plan.")

    if weak_topics:
        st.caption("Weak from session: " + ", ".join(weak_topics))

    already_read: list[str] = []
    partially_read: list[str] = []

    with st.expander("Optional: Tick topics Already Read or Partially Read (remaining topics get more time)", expanded=False):
        skip_boxes = st.checkbox("Skip topic selection (treat all equally)", value=False, key="skip_topic_boxes")
        if not skip_boxes:
            candidate_topics = list(dict.fromkeys(company_topics + [t.split(":")[0].strip() for t in config.ROLE_CATALOG.get(role, {}).get("focus", [])]))[:6]
            st.caption("Unticked/remaining topics automatically get more study days & practice.")
            for idx_t, t_name in enumerate(candidate_topics):
                tc1, tc2, tc3 = st.columns([2.2, 1.2, 1.2])
                tc1.write(f"**{t_name}**")
                is_read = tc2.checkbox("Already read", key=f"read_{company}_{role}_{idx_t}")
                is_part = tc3.checkbox("Partially read", key=f"part_{company}_{role}_{idx_t}")
                if is_read:
                    already_read.append(t_name)
                elif is_part:
                    partially_read.append(t_name)

    plan_rows = generate_daily_plan(
        company,
        role,
        prep_level,
        weak_topics=weak_topics,
        custom_days=plan_days,
        company_topics=company_topics,
        already_read=already_read,
        partially_read=partially_read,
    )
    plan_df = pd.DataFrame(plan_rows)
    st.dataframe(
        plan_df[["Day", "Date", "Topic", "Status", "Time", "Revise", "Practice"]],
        hide_index=True,
        use_container_width=True,
    )
    st.download_button(
        "⬇ Download Plan (CSV)",
        plan_df.to_csv(index=False),
        file_name=f"{company}_{role.replace(' ', '_')}_plan.csv",
        mime="text/csv",
    )


def page_progress_and_insights(pipe: CoachPipeline):
    st.header("Step 6 · Progress & Archive Insights")
    t1, t2 = st.tabs(["📈 Student Progress", "🏛️ Archive Analytics"])

    with t1:
        default = st.session_state.ctx["profile"].name if st.session_state.get("ctx") else st.session_state.get("student_name", "")
        name = st.text_input("Student Name", value=default, key="progress_student_name")
        if name.strip():
            sid = pipe.db.find_student(name)
            if sid is None:
                st.info("No completed interviews found for this student name yet.")
            else:
                hist = pipe.tracker.history(sid)
                if hist.empty:
                    st.info("No completed interviews yet.")
                else:
                    hist = hist.assign(session=range(1, len(hist) + 1))
                    latest = hist.iloc[-1]
                    summary_row = pd.DataFrame([{
                        "Student": name.strip(),
                        "Sessions": int(len(hist)),
                        "Latest Score": f"{latest['overall']}/10",
                        "Best Score": f"{hist['overall'].max()}/10",
                    }])
                    st.dataframe(summary_row, hide_index=True, use_container_width=True)
                    btn_label = "Hide Full Progress" if st.session_state.get("show_full_progress") else "View Full Progress"
                    if st.button(btn_label, key="toggle_full_progress_btn"):
                        st.session_state["show_full_progress"] = not st.session_state.get("show_full_progress", False)
                        st.rerun()
                    if st.session_state.get("show_full_progress"):
                        c1, c2, c3 = st.columns(3)
                        c1.metric("Sessions Completed", len(hist))
                        c2.metric("Latest Score", f"{hist['overall'].iloc[-1]}/10")
                        c3.metric("Best Score", f"{hist['overall'].max()}/10")
                        if len(hist) > 1:
                            st.line_chart(hist.set_index("session")["overall"])
                        st.dataframe(
                            hist[["session", "started_at", "company", "role", "questions", "overall", "presence"]].rename(
                                columns={"presence": "delivery"}
                            ),
                            hide_index=True,
                            use_container_width=True,
                        )

    with t2:
        a = pipe.archive
        st.caption(f"Source: {a.source}")
        default = a.companies.index(st.session_state.ctx["profile"].company) if st.session_state.get("ctx") else 0
        company = st.selectbox("Company", a.companies, index=default, key="insights_company")
        c1, c2 = st.columns(2)
        c1.subheader("Most Important Topics")
        c1.bar_chart(a.topic_frequency(company).head(10).set_index("topic"), horizontal=True)
        c2.subheader("Round Mix")
        c2.bar_chart(a.category_mix(company).set_index("category"), horizontal=True)
        st.subheader("Most Frequently Asked Questions")
        st.dataframe(a.frequent_questions(company, 10), hide_index=True, use_container_width=True)




def page_rag_chatbot(pipe: CoachPipeline):
    st.header("Step 7 · Agentic RAG Interview Preparation Chatbot")
    st.caption(
        "Upload **PDF**, **TXT**, or **XLSX** interview banks (or read automatically from the `ptqb/` folder). "
        "Queries are dispatched across **Retrieval**, **Categorization**, and **MCQ Generator** agents."
    )

    if "rag_kb" not in st.session_state:
        kb = AgenticRAGKnowledgeBase(persist_dir=config.BASE_DIR / "chroma_db", ptqb_dir=config.BASE_DIR / "ptqb")
        kb.load_ptqb_folder()
        st.session_state["rag_kb"] = kb
    if "rag_messages" not in st.session_state:
        st.session_state["rag_messages"] = []

    kb: AgenticRAGKnowledgeBase = st.session_state["rag_kb"]
    router = AgenticRAGRouter(kb, llm=pipe.llm)

    c_up, c_info = st.columns([1.4, 1.0], gap="large")
    with c_up:
        rag_files = st.file_uploader(
            "Upload Interview Question Files (PDF, TXT, XLSX)",
            type=["pdf", "txt", "xlsx", "xls", "csv"],
            accept_multiple_files=True,
            key="rag_doc_uploader",
        )
        b_ing, b_rst = st.columns(2)
        if b_ing.button("🚀 Ingest Uploaded Files", type="primary", disabled=not rag_files, use_container_width=True):
            added_chunks = 0
            for uf in rag_files:
                added_chunks += kb.ingest_file_bytes(uf.name, uf.getvalue())
            st.success(f"Ingested {added_chunks} chunks from {len(rag_files)} file(s).")
        if b_rst.button("🔄 Reset Chat & KB", use_container_width=True):
            kb.reset()
            kb.load_ptqb_folder()
            st.session_state["rag_messages"] = []
            st.rerun()

    with c_info:
        st.info(
            f"**Vector Store:** `{kb.backend_name}`\n\n"
            f"**Indexed Chunks:** `{len(kb.chunks)}` · **Loaded Documents:** `{len(kb.sources)}`\n\n"
            + (", ".join(f"`{s}`" for s in kb.sources) if kb.sources else "_No files ingested yet — upload PDF/TXT/XLSX on the left._")
        )

    st.divider()
    for msg in st.session_state["rag_messages"]:
        with st.chat_message(msg["role"]):
            if msg.get("agent"):
                st.caption(f"🤖 Routed to: **{msg['agent']}**")
            st.markdown(msg["content"])
            if msg.get("sources"):
                st.caption("📄 **Sources:** " + " · ".join(f"`{s}`" for s in msg["sources"]))

    prompt = st.chat_input("Ask about company questions, categorize topics, or say 'Generate 5 MCQs on SQL'...")
    if prompt:
        st.session_state["rag_messages"].append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)
        with st.chat_message("assistant"):
            with st.spinner("Routing query across Agentic RAG..."):
                res = router.run(prompt)
            st.caption(f"🤖 Routed to: **{res['agent']}**")
            st.markdown(res["answer"])
            if res["sources"]:
                st.caption("📄 **Sources:** " + " · ".join(f"`{s}`" for s in res["sources"]))
        st.session_state["rag_messages"].append({
            "role": "assistant",
            "agent": res["agent"],
            "content": res["answer"],
            "sources": res["sources"],
        })


pipe = get_pipe()
sidebar(pipe)
st.title("Company-Smart Mock Interview Coach")
render_next_interview_banner(pipe)
page = st.session_state.get("nav", PAGES[0])
{
    PAGES[0]: page_prepare_before_mocks,
    PAGES[1]: page_profile,
    PAGES[2]: page_interview,
    PAGES[3]: page_report,
    PAGES[4]: page_daily_plan_and_leave,
    PAGES[5]: page_progress_and_insights,
    PAGES[6]: page_rag_chatbot,
}[page](pipe)
