# MentorOS Local Agent

Classification and detection engine for MentorOS Alpha. Determines whether a child's current screen activity is meaningfully related to the active assignment.

## Architecture

Two-stage pipeline:

1. **Pre-filter** -- cheap local rules (keyword, domain, window title matching) that resolve obvious cases without an API call.
2. **Claude API** -- multimodal classification for ambiguous cases.

The pre-filter now uses a generated local domain catalog compiled from curated
blocklist-style sources plus MentorOS overrides. Rebuild it with:

```bash
python3 scripts/build_domain_catalog.py
```

## Quick start

```bash
cd local-agent
pip install -e ".[dev]"
pytest                          # all tests (mocked Claude client)
python -m local_agent.main --mock   # run pipeline against sample data
```

## Intervention types

| Type | Name | Example message |
|------|------|-----------------|
| A | gentle_redirect | "This looks unrelated to your assignment." |
| B | explanation_redirect | "Try this approved explainer before looking for the answer." |
| C | effort_prompt | "Show your work before searching again." |
| D | permission_gate | "This is outside your current study session. Request permission?" |
| E | parent_escalation | "Your parent needs to approve this." |
