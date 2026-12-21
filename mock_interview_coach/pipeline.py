"""Orchestrator: wires the 8 agents (+ Presence Agent) into one workflow.

Registration -> CMRIT Placement Intel (PTQB + web interview experiences) -> retrieval -> planning
-> (ask -> evaluate -> follow-up -> evaluate) x N -> coaching report -> performance tracking.
"""
import config
from agents.base import Trace
from agents.cmrit_intel import CMRITPlacementIntelAgent
from agents.coach import FeedbackCoachingAgent, report_to_markdown
from agents.evaluator import ResponseEvaluationAgent
from agents.interviewer import MockInterviewAgent
from agents.planning import InterviewPlanningAgent
from agents.presence import PresenceAgent
from agents.profile import StudentProfileAgent
from agents.retrieval import QuestionRetrievalAgent
from agents.tracker import PerformanceTrackingAgent
from archive import Archive
from db import Database
from llm import LLM


class CoachPipeline:
    def __init__(self, db_path=None, archive: Archive | None = None, llm: LLM | None = None):
        self.trace = Trace()
        self.llm = llm or LLM()
        if archive is not None:
            self.archive = archive
        else:
            self.archive = Archive(use_ptqb=True, use_pkb=True, use_generic_sample=False)
        self.db = Database(db_path or config.DB_PATH)
        self.profile_agent = StudentProfileAgent(self.llm, self.trace)
        self.cmrit_intel = CMRITPlacementIntelAgent(self.llm, self.trace)
        self.retrieval = QuestionRetrievalAgent(self.llm, self.trace, self.archive)
        self.planner = InterviewPlanningAgent(self.llm, self.trace)
        self.interviewer = MockInterviewAgent(self.llm, self.trace)
        self.evaluator = ResponseEvaluationAgent(self.llm, self.trace)
        self.coach = FeedbackCoachingAgent(self.llm, self.trace, self.archive)
        self.tracker = PerformanceTrackingAgent(self.llm, self.trace, self.db)
        self.presence = PresenceAgent(self.llm, self.trace)

    # 1-4: profile, CMRIT intel, retrieval, planning
    def prepare(self, form: dict, plan_name: str, demo_mode: bool = True,
                experience_query: str = "", use_ptqb: bool = True, use_pkb: bool = True,
                use_generic_sample: bool = False, use_live_web: bool = False):
        profile, issues = self.profile_agent.build(form, self.archive.companies, self.archive.roles())
        if issues:
            return {"profile": profile, "issues": issues}
        self.archive = Archive(use_ptqb=use_ptqb, use_pkb=use_pkb, use_generic_sample=use_generic_sample)
        self.retrieval.archive = self.archive
        student_id = self.tracker.register(profile)
        intel = self.cmrit_intel.gather(
            profile.company,
            profile.role,
            profile.skills,
            student_experience_query=experience_query,
            use_ptqb=use_ptqb,
            use_pkb=use_pkb,
            use_live_web=use_live_web,
        )
        retrieved = self.retrieval.run(profile)
        weak = self.tracker.weak_categories(student_id, profile.company)
        seen = self.tracker.seen_ids(student_id, profile.company)
        plan = self.planner.run(retrieved, plan_name, weak, seen, demo_mode=demo_mode)
        mode = "llm" if self.llm.available() else "rules"
        session_id = self.tracker.start(student_id, profile, mode)
        return {
            "profile": profile,
            "issues": [],
            "student_id": student_id,
            "session_id": session_id,
            "intel": intel,
            "plan": plan,
            "retrieved": retrieved,
            "demo_mode": demo_mode,
        }

    def first_look(self, q: dict, answer: str) -> dict:
        return self.evaluator.quick(q, answer)

    def follow_up(self, q: dict, answer: str, prelim: dict, company: str) -> str:
        return self.interviewer.follow_up(q, answer, prelim, company)[0]

    def evaluate(self, q, answer, follow_up, follow_up_answer, company, presence=None) -> dict:
        return self.evaluator.evaluate(q, answer, follow_up, follow_up_answer, company, presence=presence)

    def delivery(self, turns: list[dict]):
        return self.presence.analyze(turns)

    def record(self, session_id, q, ev):
        self.tracker.record(session_id, q, ev)

    def finish(self, ctx: dict, results: list[dict]) -> dict:
        profile = ctx["profile"]
        overall = round(sum(r["ev"]["overall"] for r in results) / len(results), 1)
        self.tracker.finish(ctx["session_id"], overall)
        comparison = self.tracker.compare(ctx["student_id"], ctx["session_id"])
        report = self.coach.report(profile, results, comparison)
        report["presence"] = self.presence.summary([r["ev"].get("presence") for r in results])
        report["markdown"] = report_to_markdown(profile, report, results)
        return report
