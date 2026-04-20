"""Demo-mode classifier overrides.

Maps the three scripted demo-page URLs to deterministic classification results.
Used by `chromebook_classifier.classify_snapshot` as a circuit breaker: the real
classifier runs first; if it times out or raises, and the URL matches a known
demo beat, the override result is returned instead so the demo keeps moving.
"""

from __future__ import annotations

from local_agent.model_client.schemas import AlignmentState, ClassificationResult

_OVERRIDES: dict[str, ClassificationResult] = {
    "http://localhost:4100/on-task.html": ClassificationResult(
        state=AlignmentState.on_task,
        confidence=0.9,
        suggested_intervention=None,
        reasoning="demo_override: on-task geometry worksheet.",
    ),
    "http://localhost:4100/drift.html": ClassificationResult(
        state=AlignmentState.off_task,
        confidence=0.85,
        suggested_intervention="This looks unrelated to your assignment.",
        reasoning="demo_override: YouTube-styled drift page.",
    ),
    "http://localhost:4100/shortcut.html": ClassificationResult(
        state=AlignmentState.shortcut_seeking,
        confidence=0.9,
        trigger_parent_request=True,
        suggested_intervention="Ask a parent before using answer sites.",
        reasoning="demo_override: answer-farm page.",
    ),
}


def lookup_override(url: str | None) -> ClassificationResult | None:
    if url is None:
        return None
    return _OVERRIDES.get(url)
