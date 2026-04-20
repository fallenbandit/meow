# Prompt Design Notes

## Philosophy

The model is used for **narrow classification**, not open-ended reasoning. It answers one question: "Is this activity aligned with the assignment?"

### Core Principles

1. **Observable evidence only** — Classify what you can see. Don't speculate about the student's internal state or intentions beyond what the screen shows.

2. **No moral language** — Never use words like "cheating", "lazy", "bad", "wrong". The system detects patterns, not character.

3. **Conservative classification** — When uncertain, prefer `plausibly_related` over `off_task`. A false positive (wrongly flagging legitimate work) is worse than a false negative (missing a drift event).

4. **Narrow scope** — The prompt asks for one classification decision. It does not ask the model to tutor, generate curriculum, or psychoanalyze the student.

## Confidence Calibration

- **0.90+**: High confidence. The signal is clear and unambiguous.
  - Example: gaming app during math homework, or "worksheet answers" in search
- **0.70-0.89**: Moderate confidence. Strong signal but some ambiguity.
  - Example: Wikipedia article on a related topic, or educational YouTube video
- **0.50-0.69**: Low confidence. Ambiguous situation.
  - Example: general browsing that could be research or distraction
- **Below 0.50**: Very uncertain. Default to `plausibly_related`.

## When to Use Vision (Screenshot) vs Text-Only

- **Text-only (window title + URL)**: Sufficient for most classifications. Fast, cheap.
- **Vision (screenshot)**: Use when window title is ambiguous or when the content matters more than the domain.
  - Example: A Google Docs window could be the assignment or a completely unrelated document
  - Example: A YouTube video could be educational or entertainment — the thumbnail/title in the screenshot helps

## What the Model Should NOT Do

- Generate curriculum or lesson plans
- Provide tutoring or explanations to the student
- Make predictions about future behavior
- Assign moral weight to the student's actions
- Pretend certainty where ambiguity exists
