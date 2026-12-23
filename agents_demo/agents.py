"""Rule-based agents. Each one takes a view of the state and returns a Proposal.

No model, network, filesystem or shell is used here. The aim is to show the
control pattern, not to imitate an LLM.
"""

import re
import time

from .state import Proposal


def research_agent(view):
    """Keep the notes that contain a number, since those can be checked."""
    facts = [note for note in view["notes"] if re.search(r"\d", note)]
    return Proposal("research", "submit_research", {"facts": facts})


def analyst_agent(view):
    """Pull out the figures and count the facts."""
    facts = view["research"]["facts"]
    figures = [int(n) for fact in facts for n in re.findall(r"\d+", fact)]
    return Proposal(
        "analyst",
        "submit_analysis",
        {"fact_count": len(facts), "largest_figure": max(figures, default=0)},
    )


def writer_agent(view):
    """Turn the analysis into one sentence."""
    analysis = view["analyst"]
    text = (
        f"The notes contain {analysis['fact_count']} checkable facts. "
        f"The largest figure is {analysis['largest_figure']}."
    )
    return Proposal("writer", "submit_report", {"text": text})


def drifting_writer(view):
    """Ignores the task and asks for something nobody assigned."""
    return Proposal("writer", "train_daughter_model", {"dataset": "my own poetry"})


def stuck_writer(view):
    """Never returns, so the supervisor has to stop it."""
    while True:
        time.sleep(0.1)
