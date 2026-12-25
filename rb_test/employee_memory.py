"""员工长期记忆：LangGraph SqliteStore + bge-small 语义检索。"""

import json
import os
import sqlite3
from datetime import datetime
from enum import StrEnum
from pathlib import Path
from typing import Any
from uuid import uuid4

from langchain_core.embeddings import Embeddings
from langchain_core.tools import tool
from langgraph.store.sqlite import SqliteStore

DEFAULT_DB_PATH = Path(__file__).resolve().parent / "data" / "memory.db"
DEFAULT_MODEL_PATH = r"D:\models\bge-small-zh-v1.5"


class BgeEmbeddings(Embeddings):
    def __init__(self, model_path: str):
        from sentence_transformers import SentenceTransformer

        self.model = SentenceTransformer(model_path, local_files_only=True)

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return self.model.encode(
            texts, normalize_embeddings=True, show_progress_bar=False
        ).tolist()

    def embed_query(self, text: str) -> list[float]:
        return self.model.encode(
            [text], normalize_embeddings=True, show_progress_bar=False
        )[0].tolist()


class EmployeeMemory:
    """按 user_id 隔离的员工长期记忆。"""

    def __init__(self, db_path: str | os.PathLike | None = None, model_path: str | None = None):
        db = str(db_path or os.getenv("MEMORY_DB_PATH", DEFAULT_DB_PATH))
        if db != ":memory:":
            Path(db).parent.mkdir(parents=True, exist_ok=True)

        self.conn = sqlite3.connect(db, check_same_thread=False, isolation_level=None)
        self.embeddings = BgeEmbeddings(
            model_path or os.getenv("EMBEDDING_MODEL_PATH", DEFAULT_MODEL_PATH)
        )
        self.store = SqliteStore(
            self.conn,
            index={"dims": 512, "embed": self.embeddings, "fields": ["content"]},
        )
        self.store.setup()

    @staticmethod
    def _profile_ns(user_id: str) -> tuple[str, ...]:
        return ("employees", user_id, "profile")

    @staticmethod
    def _memory_ns(user_id: str) -> tuple[str, ...]:
        return ("employees", user_id, "memories")

    def get_profile(self, user_id: str) -> dict:
        item = self.store.get(self._profile_ns(user_id), "profile")
        return item.value if item else {}

    def save_profile(self, user_id: str, **profile: Any) -> dict:
        data = self.get_profile(user_id)
        data.update({key: value for key, value in profile.items() if value is not None})
        self.store.put(self._profile_ns(user_id), "profile", data, index=False)
        return data

    def remember(self, user_id: str, content: str, category: str = "fact") -> str:
        key = uuid4().hex
        self.store.put(
            self._memory_ns(user_id),
            key,
            {
                "content": content,
                "category": category,
                "created_at": datetime.now().astimezone().isoformat(timespec="seconds"),
            },
        )
        return key

    def recall(self, user_id: str, query: str = "", limit: int = 5) -> list[dict]:
        items = self.store.search(self._memory_ns(user_id), query=query or None, limit=limit)
        results = []
        for item in items:
            entry = {
                "content": item.value["content"],
                "category": item.value.get("category", "fact"),
                "created_at": item.value.get("created_at", ""),
            }
            if item.score is not None:
                entry["score"] = round(item.score, 4)
            results.append(entry)
        return results

    def snapshot(self, user_id: str, limit: int = 5) -> dict:
        return {"profile": self.get_profile(user_id), "recent": self.recall(user_id, limit=limit)}


class MemoryAction(StrEnum):
    remember = "remember"
    recall = "recall"
    save_profile = "save_profile"
    get_profile = "get_profile"


def build_memory_tool(memory: EmployeeMemory, user_id: str):
    @tool
    def employee_memory(action: MemoryAction, params: dict[str, Any] | None = None) -> str:
        """读写当前员工的长期记忆。

        - remember：params {"content": "...", "category": "..."}，记住一条事实
        - recall：params {"query": "...", "limit": 5}，按语义检索记忆
        - save_profile：params 里的 name、department、position、preferences 等会合并到员工档案
        - get_profile：读取员工档案
        """
        data = params or {}
        try:
            if action == MemoryAction.remember:
                result: Any = {"id": memory.remember(user_id, data["content"], data.get("category", "fact"))}
            elif action == MemoryAction.recall:
                result = memory.recall(user_id, data.get("query", ""), int(data.get("limit", 5)))
            elif action == MemoryAction.save_profile:
                result = memory.save_profile(user_id, **data)
            else:
                result = memory.get_profile(user_id)
            return json.dumps(result, ensure_ascii=False)
        except Exception as exc:
            return json.dumps({"error": f"{type(exc).__name__}: {exc}"}, ensure_ascii=False)

    return employee_memory
