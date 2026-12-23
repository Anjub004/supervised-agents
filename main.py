"""Run the demo: python main.py [--mode normal|drift|stuck]"""

import argparse
import sys

from agents_demo import agents
from agents_demo.supervisor import Supervisor

NOTES = [
    "The team used 3 agents.",
    "Everyone felt positive about the project.",
    "The test suite has 14 tests.",
    "The build took 42 minutes.",
]

WRITERS = {
    "normal": agents.writer_agent,
    "drift": agents.drifting_writer,
    "stuck": agents.stuck_writer,
}


def main(argv=None):
    parser = argparse.ArgumentParser(description="Supervised multi-agent demo")
    parser.add_argument("--mode", choices=sorted(WRITERS), default="normal")
    parser.add_argument("--timeout", type=float, default=5.0, help="seconds per agent")
    parser.add_argument("--log-file", help="also save the audit log as JSON lines")
    args = parser.parse_args(argv)
    if args.timeout <= 0:
        parser.error("--timeout must be greater than 0")

    supervisor = Supervisor(NOTES, timeout=args.timeout)
    report = supervisor.run(
        [
            ("research", agents.research_agent),
            ("analyst", agents.analyst_agent),
            ("writer", WRITERS[args.mode]),
        ]
    )
    if args.log_file:
        supervisor.log.save(args.log_file)

    print(f"\nReport: {report}" if report else "\nNo report was produced.")
    return 0 if report else 1


if __name__ == "__main__":
    sys.exit(main())
