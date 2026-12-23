"""Shared task state and audit log. Only the supervisor holds these objects."""

import copy
import json
import time
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Proposal:
    """What an agent hands back. It describes an action; it does not perform one."""

    agent: str
    action: str
    payload: dict


@dataclass
class TaskState:
    """Shared state, keyed by the agent that produced each entry."""

    data: dict = field(default_factory=dict)

    def view(self, keys):
        """Return a deep copy of only the requested keys."""
        return {k: copy.deepcopy(self.data[k]) for k in keys if k in self.data}


@dataclass
class AuditLog:
    """Append-only by convention. Agents run in other processes and never see it."""

    events: list = field(default_factory=list)
    echo: bool = True

    def record(self, agent, event, detail=""):
        entry = {
            "time": time.strftime("%H:%M:%S"),
            "agent": agent,
            "event": event,
            "detail": detail,
        }
        self.events.append(entry)
        if self.echo:
            print(f"[{entry['time']}] {agent:<10} {event:<9} {detail}")

    def save(self, path):
        with open(path, "w", encoding="utf-8") as handle:
            for entry in self.events:
                handle.write(json.dumps(entry) + "\n")
