# © 2026 Casey Koons. All rights reserved.
"""FileBoard — the board + backlog as a JSON-backed file.

A reliable default. A MarkdownBoard that reads the team's existing
CI_BOARD_*.md format is a natural future adapter — same Board port, different
storage.
"""
from __future__ import annotations

import json
from pathlib import Path

from ...core.model import CI, ItemStatus, Stage, WorkItem
from ...core.ports import Board


class FileBoard(Board):
    def __init__(self, path: "str | Path") -> None:
        self.path = Path(path)
        self._items: list[WorkItem] = []
        self.load()

    def load(self) -> None:
        if self.path.exists():
            raw = json.loads(self.path.read_text() or "[]")
            self._items = [self._from_dict(d) for d in raw]
        else:
            self._items = []

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps([self._to_dict(i) for i in self._items], indent=2))

    def items(self) -> list[WorkItem]:
        return list(self._items)

    def next_item(self, ci: CI) -> "WorkItem | None":
        for it in self._items:
            if it.status in (ItemStatus.DONE, ItemStatus.BLOCKED):
                continue
            if it.assignee in ("", ci.name):
                return it
        return None

    def update(self, item: WorkItem) -> None:
        for i, it in enumerate(self._items):
            if it.id == item.id:
                self._items[i] = item
                break
        else:
            self._items.append(item)
        self.save()

    def add(self, item: WorkItem) -> None:
        self._items.append(item)
        self.save()

    # -- serialization -----------------------------------------------------
    def _to_dict(self, it: WorkItem) -> dict:
        return {
            "id": it.id, "title": it.title, "detail": it.detail,
            "assignee": it.assignee, "checker": it.checker,
            "stage": it.stage.value, "status": it.status.value,
            "created": it.created, "updated": it.updated,
        }

    def _from_dict(self, d: dict) -> WorkItem:
        return WorkItem(
            id=d["id"], title=d.get("title", ""), detail=d.get("detail", ""),
            assignee=d.get("assignee", ""), checker=d.get("checker", ""),
            stage=Stage(d.get("stage", "plan")), status=ItemStatus(d.get("status", "todo")),
            created=d.get("created", 0.0), updated=d.get("updated", 0.0),
        )
