"""Interview Planning Agent."""
from __future__ import annotations

import random
import pandas as pd
import config
from agents.base import Agent


class InterviewPlanningAgent(Agent):
    name = "Interview Planning Agent"
    role = "Selects a balanced set of interview questions for the chosen session length"
    goal = "Build an interview question sequence across rounds/categories"

    def run(
        self,
        retrieved: pd.DataFrame,
        plan_name: str,
        weak_categories: list[str] | None = None,
        seen_ids: set[str] | None = None,
        demo_mode: bool = True,
    ) -> list[dict]:
        weak_set = {c.lower() for c in (weak_categories or [])}
        seen_set = seen_ids or set()
        quota_map = config.SESSION_PLANS.get(plan_name, list(config.SESSION_PLANS.values())[1])
        total_target = sum(quota_map.values())

        if retrieved is None or retrieved.empty:
            return []

        df = retrieved.copy()
        if not demo_mode:
            df["_unseen"] = ~df.get("id", pd.Series([""] * len(df))).astype(str).isin(seen_set)
            df["_weak"] = df["category"].astype(str).str.lower().isin(weak_set)
            rng = random.Random()
            df["_rand"] = [rng.random() for _ in range(len(df))]
            df = df.sort_values(["_unseen", "_weak", "_rand"], ascending=[False, False, True]).reset_index(drop=True)

        selected: list[dict] = []
        used_indices: set[int] = set()

        for cat, cnt in quota_map.items():
            cat_rows = df[(df["category"].str.lower() == cat.lower()) & (~df.index.isin(used_indices))]
            for idx, row in cat_rows.head(cnt).iterrows():
                selected.append(row.to_dict())
                used_indices.add(idx)

        if len(selected) < total_target:
            rem_rows = df[~df.index.isin(used_indices)]
            for idx, row in rem_rows.head(total_target - len(selected)).iterrows():
                selected.append(row.to_dict())
                used_indices.add(idx)

        self.log(f"Planned {len(selected)} questions ({plan_name}, demo_mode={demo_mode})")
        return selected[:total_target]
