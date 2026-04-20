# Intervention Copy Library

## Design Principles

All intervention messages follow these rules:
- **Neutral** — never accusatory or shaming
- **Clear** — the student immediately understands what happened and what to do
- **Brief** — one sentence, not a lecture
- **Action-oriented** — suggest a next step, not just a warning
- **Never shaming** — the tone is "coach", not "judge"

---

## Type A — Gentle Redirect

**When to use**: Activity is clearly unrelated to the assignment (off-task browsing, gaming, social media).

**Primary message**:
> This looks unrelated to your assignment.

**Variants**:
> Let's get back on track with your {subject} work.

> This doesn't seem related to {assignment_title}.

**Behavior**: Dismiss button. Auto-dismiss after 10 seconds. Logged as `intervention_rendered`.

---

## Type B — Explanation Redirect

**When to use**: First instance of shortcut-seeking (searching for direct answers, visiting answer-farm sites).

**Primary message**:
> Try this approved explainer before looking for the answer.

**Variants**:
> Here's a resource that can help you understand this concept: {resource}.

> Instead of searching for answers, try this {subject} explainer.

**Behavior**: Shows link to an approved resource if available. Dismiss button. Logged as `intervention_rendered`.

---

## Type C — Effort Prompt

**When to use**: Repeated shortcut-seeking (2+ instances in the session). Escalation from Type B.

**Primary message**:
> Show your work before searching again.

**Variants**:
> Try working through this problem first, then search if you're stuck.

> Give it a try on your own before looking for help.

**Behavior**: Dismiss button. Logged as `intervention_rendered`. May include a note in the parent summary.

---

## Type D — Permission Gate

**When to use**: Activity is outside the session bounds but might be legitimate. Gives the child the option to request permission.

**Primary message**:
> This is outside your current study session. Request permission?

**Variants**:
> This doesn't appear to be part of your assignment. Would you like to ask your parent?

> To access this, you'll need permission from your parent.

**Behavior**: "Request Permission" button + "Cancel" button. If requested, opens the permission dialog where the child can enter a reason. Does NOT auto-send to parent — the child chooses.

---

## Type E — Parent Escalation

**When to use**: Activity requires parent approval and is automatically escalated (e.g., attempting to bypass restrictions, persistent off-task behavior).

**Primary message**:
> Your parent needs to approve this.

**Variants**:
> This requires your parent's approval. They've been notified.

> A request has been sent to your parent for approval.

**Behavior**: No dismiss button. Automatically sends notification to parent. Overlay stays until parent responds or session ends.

---

## Example Scenarios

| Scenario | Classification | Intervention |
|----------|---------------|-------------|
| Child opens Instagram during math homework | `off_task` | Type A: "This looks unrelated to your assignment." |
| Child googles "pythagorean theorem answers" | `shortcut_seeking` | Type B: "Try this approved explainer before looking for the answer." |
| Child googles "solve this for me" (3rd time) | `shortcut_seeking` | Type C: "Show your work before searching again." |
| Child tries to open a new learning topic | `needs_parent_approval` | Type D: "This is outside your current study session. Request permission?" |
| Child repeatedly tries to bypass intervention | `needs_parent_approval` | Type E: "Your parent needs to approve this." |
