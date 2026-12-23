"""The supervisor: least-privilege views, an allow-list, limits and a timeout."""

import json
import multiprocessing as mp

from .state import AuditLog, Proposal, TaskState

# agent: (the one action it may propose, the state keys it may read)
ALLOWED = {
    "research": ("submit_research", ("notes",)),
    "analyst": ("submit_analysis", ("research",)),
    "writer": ("submit_report", ("analyst",)),
}

MAX_PAYLOAD_CHARS = 2000


def _run_agent(func, view, conn):
    """Child-process entry point. Sends back a proposal or an error."""
    try:
        conn.send(("ok", func(view)))
    except Exception as exc:  # report any agent failure instead of hiding it
        conn.send(("error", f"{type(exc).__name__}: {exc}"))
    finally:
        conn.close()


class Supervisor:
    def __init__(self, notes, timeout=5.0, log=None):
        self.state = TaskState({"notes": list(notes)})
        self.timeout = timeout
        self.log = log or AuditLog()

    def review(self, name, proposal):
        """Return (approved, reason). Anything not explicitly allowed is denied."""
        if name not in ALLOWED:
            return False, "unknown agent"
        if not isinstance(proposal, Proposal):
            return False, "not a proposal"
        if proposal.agent != name:
            return False, f"claims to be '{proposal.agent}'"
        if proposal.action != ALLOWED[name][0]:
            return False, f"action '{proposal.action}' is not on the allow-list"
        if not isinstance(proposal.payload, dict):
            return False, "payload must be a dict"
        try:
            size = len(json.dumps(proposal.payload))
        except (TypeError, ValueError):
            return False, "payload is not plain data"
        if size > MAX_PAYLOAD_CHARS:
            return False, f"payload is too large ({size} characters)"
        return True, proposal.action

    def _call(self, name, func):
        """Run one agent in its own process. Returns (status, result)."""
        ctx = mp.get_context("spawn")
        receiver, sender = ctx.Pipe(duplex=False)
        view = self.state.view(ALLOWED[name][1])
        process = ctx.Process(target=_run_agent, args=(func, view, sender), daemon=True)
        process.start()
        sender.close()
        try:
            if not receiver.poll(self.timeout):
                return "timeout", f"no answer in {self.timeout:g}s, process killed"
            return receiver.recv()
        except EOFError:
            return "error", "process ended without an answer"
        finally:
            if process.is_alive():
                process.join(0.5)
            if process.is_alive():
                process.kill()
            process.join()
            receiver.close()

    def step(self, name, func):
        """Run one agent, review its proposal, and commit it only if approved."""
        if name not in ALLOWED:
            self.log.record(name, "DENIED", "unknown agent")
            return False
        self.log.record(name, "STARTED", f"can read: {', '.join(ALLOWED[name][1])}")
        status, result = self._call(name, func)
        if status != "ok":
            self.log.record(name, status.upper(), result)
            return False
        approved, reason = self.review(name, result)
        self.log.record(name, "APPROVED" if approved else "DENIED", reason)
        if approved:
            self.state.data[name] = result.payload
        return approved

    def run(self, team):
        """Run the agents in order. Stop at the first failure.

        Returns the report text, or None if the task was stopped.
        """
        for name, func in team:
            if not self.step(name, func):
                self.log.record("supervisor", "STOPPED", "a human should review the log")
                return None
        self.log.record("supervisor", "FINISHED", "all proposals approved")
        return self.state.data.get("writer", {}).get("text")
