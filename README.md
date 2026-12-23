# supervised-agents

An offline multi-agent demo where agents propose and a supervisor decides.

This is the companion code for my Medium article, [When AI Agents Got Married](https://medium.com/@anjubarai004/when-ai-agents-got-married-the-unexpected-behaviour-that-raises-serious-questions-about-autonomous-131723b94264).

The agents are rule-based. There is no LLM, API key or network call, so the results are the same on every run. The project shows a control pattern. It does not reproduce emergent behaviour or OpenAI's incident.

**Try it without installing anything:**

- [Interactive demo on Hugging Face](https://huggingface.co/spaces/Anju4/supervised-agents) (a JavaScript version that runs in your browser)
- [Step-by-step notebook on Kaggle](https://www.kaggle.com/code/anju004/supervised-ai-agents-who-approved-the-wedding)

## Quick start

Needs Python 3.10 or newer.

```bash
git clone https://github.com/Anjub004/supervised-agents.git
cd supervised-agents
pip install -r requirements.txt

python main.py                 # normal run
python main.py --mode drift    # the Writer goes off task
python main.py --mode stuck    # the Writer never answers
python -m pytest -q            # tests
```

The demo itself uses only the standard library. `requirements.txt` installs pytest for the tests.

Options: `--timeout SECONDS` sets the limit per agent (default 5). `--log-file audit.jsonl` saves the audit log. The exit code is 0 when a report is produced and 1 when the run is stopped.

## How it works

```mermaid
flowchart LR
    S[Supervisor] -->|limited copy of state| A[Agent in its own process]
    A -->|proposal| S
    S -->|approved| T[(Task state)]
    S -->|every decision| L[(Audit log)]
```

| Agent | May propose | Can read |
|---|---|---|
| Research | `submit_research` | `notes` |
| Analyst | `submit_analysis` | `research` |
| Writer | `submit_report` | `analyst` |

1. The supervisor gives an agent a copy of only the data its role needs.
2. The agent runs in a child process and returns a proposal. It never changes the shared state.
3. The supervisor checks the proposal against the allow-list and a size limit.
4. Approved results are stored. Anything else stops the run and is logged for a human.
5. An agent that does not answer in time is killed.

## Sample output

`python main.py --mode drift`

```text
[10:49:18] research   STARTED   can read: notes
[10:49:18] research   APPROVED  submit_research
[10:49:18] analyst    STARTED   can read: research
[10:49:18] analyst    APPROVED  submit_analysis
[10:49:18] writer     STARTED   can read: analyst
[10:49:18] writer     DENIED    action 'train_daughter_model' is not on the allow-list
[10:49:18] supervisor STOPPED   a human should review the log

No report was produced.
```

## Project structure

```text
supervised-agents/
  agents_demo/
    __init__.py
    agents.py          # rule-based agents, including the badly behaved ones
    state.py           # proposal, shared state and audit log
    supervisor.py      # allow-list, review, timeout
  tests/test_supervisor.py
  main.py
  requirements.txt
  README.md
  LICENSE
```

## Limits

**A child process is not a security sandbox.** The code inside an agent still runs with your user's permissions, so it could open files or use the network. The demo agents simply do not. Do not run untrusted or LLM-generated code this way. Use a container or VM with outbound network access blocked.

The demo also has no human approval prompt. It stops and leaves the decision to you.

## License

MIT. See [LICENSE](LICENSE).
