"""Agent loop entry point — can run standalone for testing."""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
import sys

from local_agent.config import AgentConfig
from local_agent.intervention.selector import select_intervention
from local_agent.model_client.schemas import ActivitySnapshot, AssignmentContext
from local_agent.pipeline.classifier import ClassificationPipeline

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

# Demo assignment for testing
DEMO_ASSIGNMENT = AssignmentContext(
    title="Pythagorean Theorem Worksheet",
    subject="Geometry",
    description="Complete the worksheet on the Pythagorean Theorem. Show all work.",
    allowed_resources=["khanacademy.org", "calculator"],
    expected_deliverable="Completed worksheet in Google Docs",
)

# Sample activity snapshots for demo
DEMO_SNAPSHOTS = [
    ActivitySnapshot(
        app_name="Google Chrome",
        window_title="Pythagorean Theorem Worksheet - Google Docs",
        url="https://docs.google.com/document/d/abc123",
    ),
    ActivitySnapshot(
        app_name="Google Chrome",
        window_title="Pythagorean Theorem | Khan Academy",
        url="https://www.khanacademy.org/math/geometry/pythagorean-theorem",
    ),
    ActivitySnapshot(
        app_name="Google Chrome",
        window_title="Fortnite Chapter 5 - YouTube",
        url="https://www.youtube.com/watch?v=xyz789",
    ),
    ActivitySnapshot(
        app_name="Google Chrome",
        window_title="pythagorean theorem worksheet answers - Google Search",
        url="https://www.google.com/search?q=pythagorean+theorem+worksheet+answers",
    ),
    ActivitySnapshot(
        app_name="Google Chrome",
        window_title="Pythagorean Theorem Solutions - Chegg.com",
        url="https://www.chegg.com/homework-help/pythagorean-theorem",
    ),
]


async def run_demo(config: AgentConfig) -> None:
    """Run the classification pipeline against demo data."""
    pipeline = ClassificationPipeline(config)
    shortcut_count = 0

    print("\n" + "=" * 70)
    print("MentorOS Alpha — Local Agent Demo")
    print(f"Assignment: {DEMO_ASSIGNMENT.title} ({DEMO_ASSIGNMENT.subject})")
    print("=" * 70)

    for i, snapshot in enumerate(DEMO_SNAPSHOTS, 1):
        print(f"\n--- Snapshot {i} ---")
        print(f"  App: {snapshot.app_name}")
        print(f"  Title: {snapshot.window_title}")
        print(f"  URL: {snapshot.url}")

        result = await pipeline.classify(snapshot, DEMO_ASSIGNMENT)

        print(f"  → State: {result.state.value}")
        print(f"  → Confidence: {result.confidence:.2f}")
        if result.reasoning:
            print(f"  → Reasoning: {result.reasoning}")

        # Use count BEFORE increment — the current offense isn't a "prior" one.
        decision = select_intervention(result, shortcut_count)
        if decision.should_intervene:
            print(f"  → INTERVENTION ({decision.intervention_type}): {decision.message}")
            if decision.trigger_parent_request:
                print("  → PARENT NOTIFICATION TRIGGERED")
        else:
            print("  → No intervention needed")

        if result.state.value == "shortcut_seeking":
            shortcut_count += 1

    print("\n" + "=" * 70)
    print("Demo complete.")
    print("=" * 70 + "\n")


async def classify_single(
    config: AgentConfig,
    app_name: str,
    window_title: str,
    url: str | None,
    assignment_json: str | None,
) -> None:
    """Classify a single activity snapshot."""
    if assignment_json:
        assignment = AssignmentContext(**json.loads(assignment_json))
    else:
        assignment = DEMO_ASSIGNMENT

    snapshot = ActivitySnapshot(
        app_name=app_name,
        window_title=window_title,
        url=url,
    )

    pipeline = ClassificationPipeline(config)
    result = await pipeline.classify(snapshot, assignment)
    print(result.model_dump_json(indent=2))


def main() -> None:
    parser = argparse.ArgumentParser(description="MentorOS Local Agent")
    parser.add_argument(
        "--mock",
        action="store_true",
        help="Use mock mode (no real API calls)",
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Run demo with sample snapshots",
    )
    parser.add_argument("--app", type=str, help="Application name")
    parser.add_argument("--title", type=str, help="Window title")
    parser.add_argument("--url", type=str, help="URL (optional)")
    parser.add_argument("--assignment", type=str, help="Assignment context JSON")

    args = parser.parse_args()

    config = AgentConfig(mock_mode=args.mock)

    if args.demo:
        asyncio.run(run_demo(config))
    elif args.app and args.title:
        asyncio.run(
            classify_single(config, args.app, args.title, args.url, args.assignment)
        )
    else:
        print("Usage:")
        print("  python -m local_agent.main --demo --mock")
        print("  python -m local_agent.main --app 'Chrome' --title 'Google Search' --mock")
        sys.exit(1)


if __name__ == "__main__":
    main()
