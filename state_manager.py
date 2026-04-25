"""
AgentStateManager - In-memory + file-backed state for the Social Media Agent.
Tracks conversation history, drafts, weekly plans, and user modes.
"""

import json
import os
from datetime import datetime
from typing import Optional


class AgentStateManager:
    def __init__(self, persist_path: str = "state.json"):
        self.persist_path = persist_path
        self._state: dict = {}
        self._load()

    def _load(self):
        if os.path.exists(self.persist_path):
            try:
                with open(self.persist_path, "r") as f:
                    self._state = json.load(f)
            except Exception:
                self._state = {}

    def _save(self):
        try:
            with open(self.persist_path, "w") as f:
                json.dump(self._state, f, indent=2, default=str)
        except Exception:
            pass

    def _user(self, uid: int) -> dict:
        key = str(uid)
        if key not in self._state:
            self._state[key] = {
                "mode": None,
                "conversation": [],
                "drafts": {},
                "weekly_plan": [],
                "pending_posts": [],
                "last_topic": ""
            }
        return self._state[key]

    # ── Mode management ────────────────────────────────────────────────────────
    def set_mode(self, uid: int, mode: str):
        self._user(uid)["mode"] = mode
        self._save()

    def get_mode(self, uid: int) -> Optional[str]:
        return self._user(uid).get("mode")

    def clear_mode(self, uid: int):
        self._user(uid)["mode"] = None
        self._save()

    # ── Conversation history ───────────────────────────────────────────────────
    def add_to_conversation(self, uid: int, role: str, content: str):
        conv = self._user(uid)["conversation"]
        conv.append({"role": role, "content": content})
        # Keep last 20 messages to avoid token bloat
        if len(conv) > 20:
            conv.pop(0)
        self._save()

    def get_conversation(self, uid: int) -> list:
        return self._user(uid).get("conversation", [])

    def clear_conversation(self, uid: int):
        self._user(uid)["conversation"] = []
        self._save()

    # ── Drafts ─────────────────────────────────────────────────────────────────
    def store_drafts(self, uid: int, drafts: dict):
        self._user(uid)["drafts"] = drafts
        self._save()

    def get_drafts(self, uid: int) -> dict:
        return self._user(uid).get("drafts", {})

    # ── Weekly plan ────────────────────────────────────────────────────────────
    def store_weekly_plan(self, uid: int, plan: list):
        self._user(uid)["weekly_plan"] = plan
        self._save()

    def get_weekly_plan(self, uid: int) -> list:
        return self._user(uid).get("weekly_plan", [])

    # ── Pending posts ──────────────────────────────────────────────────────────
    def add_pending_post(self, uid: int, platform: str, content: str, scheduled_for: str):
        post = {
            "id": f"{platform}_{datetime.now().timestamp()}",
            "platform": platform,
            "content": content,
            "preview": content[:80],
            "scheduled_for": scheduled_for,
            "created_at": datetime.now().isoformat()
        }
        self._user(uid)["pending_posts"].append(post)
        self._save()
        return post["id"]

    def get_pending_posts(self, uid: int) -> list:
        return self._user(uid).get("pending_posts", [])

    def remove_pending_post(self, uid: int, post_id: str):
        posts = self._user(uid)["pending_posts"]
        self._user(uid)["pending_posts"] = [p for p in posts if p["id"] != post_id]
        self._save()

    # ── Last topic ─────────────────────────────────────────────────────────────
    def get_last_topic(self, uid: int, default: str = "") -> str:
        return self._user(uid).get("last_topic", default)

    def set_last_topic(self, uid: int, topic: str):
        self._user(uid)["last_topic"] = topic
        self._save()
