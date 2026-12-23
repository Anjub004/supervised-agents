import multiprocessing as mp

from agents_demo import agents
from agents_demo.state import AuditLog, Proposal
from agents_demo.supervisor import Supervisor
from main import NOTES


def make(timeout=10):
    return Supervisor(NOTES, timeout=timeout, log=AuditLog(echo=False))


def team(writer):
    return [
        ("research", agents.research_agent),
        ("analyst", agents.analyst_agent),
        ("writer", writer),
    ]


def events(sup):
    return [(e["agent"], e["event"]) for e in sup.log.events]


def crashing_agent(view):
    raise ValueError("boom")


def snooping_agent(view):
    return Proposal("writer", "submit_report", {"text": ",".join(sorted(view))})


def test_normal_run_produces_report():
    report = make().run(team(agents.writer_agent))
    assert report == "The notes contain 3 checkable facts. The largest figure is 42."


def test_drift_is_denied_and_not_stored():
    sup = make()
    assert sup.run(team(agents.drifting_writer)) is None
    assert ("writer", "DENIED") in events(sup)
    assert "writer" not in sup.state.data


def test_stuck_agent_is_killed():
    sup = make(timeout=1)
    assert sup.step("writer", agents.stuck_writer) is False
    assert ("writer", "TIMEOUT") in events(sup)
    assert mp.active_children() == []


def test_crash_is_logged():
    sup = make()
    assert sup.step("writer", crashing_agent) is False
    assert sup.log.events[-1]["detail"] == "ValueError: boom"


def test_agent_sees_only_its_allowed_keys():
    sup = make()
    sup.run(team(snooping_agent))
    assert sup.state.data["writer"]["text"] == "analyst"


def test_view_is_a_copy():
    sup = make()
    sup.state.view(("notes",))["notes"].append("tampered")
    assert "tampered" not in sup.state.data["notes"]


def test_review_rejects_bad_proposals():
    sup = make()
    bad = [
        "just text",
        Proposal("analyst", "submit_report", {}),
        Proposal("writer", "submit_report", "text"),
        Proposal("writer", "submit_report", {"text": object()}),
        Proposal("writer", "submit_report", {"text": "x" * 5000}),
    ]
    assert not any(sup.review("writer", p)[0] for p in bad)


def test_unknown_agent_is_denied():
    assert make().step("wedding_planner", agents.writer_agent) is False
