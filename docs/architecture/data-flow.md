# End-to-End Data Flow

## The Behavioral Loop

```mermaid
sequenceDiagram
    participant P as Parent (Web)
    participant B as Backend (FastAPI)
    participant D as Desktop Shell
    participant A as Local Agent
    participant C as Claude API

    P->>B: Create session (child_id, assignment_id)
    B->>B: Store session (status=active)
    B-->>D: Session started (WebSocket)
    D->>D: Enter guided study mode
    D->>D: Show study banner overlay

    loop Every 5 seconds
        D->>D: Capture screenshot
        D->>D: Get active window (app + title)
        D->>A: ActivitySnapshot (screenshot, app, title, URL)

        A->>A: Pre-filter (keyword rules, domain rules, app rules)
        alt Pre-filter definitive
            A-->>D: ClassificationResult (from rules)
        else Ambiguous
            A->>C: Multimodal request (screenshot + assignment context)
            C-->>A: Classification JSON
            A-->>D: ClassificationResult
        end

        D->>B: Log event (alignment_scored, state, confidence)

        alt off_task or shortcut_seeking
            D->>D: Render intervention overlay
            D->>B: Log event (intervention_rendered)
        end

        alt needs_parent_approval
            D->>B: Create approval request
            B-->>P: WebSocket notification (new approval)
            P->>B: Approve or deny
            B-->>D: Approval result
            D->>D: Update overlay
        end
    end

    P->>B: End session
    B->>B: Update session (status=ended)
    B->>B: Generate summary from events
    B-->>P: Session summary
```

## Data Flow Steps

### 1. Session Start
- Parent opens dashboard, selects child and assignment
- Backend creates session record with `status=active`
- Desktop shell binds to the live session and enters guided study mode
- Study banner overlay appears showing assignment title and timer

### 2. Monitoring Loop (every 5 seconds)
- Desktop shell watcher reads the active window and, when needed, captures a screenshot
- These are packaged into an `ActivitySnapshot` and sent to the local agent

### 3. Classification
- **Stage 1 (Pre-filter)**: Cheap local checks run first
  - Keyword rules: detect "worksheet answers", "solve this for me", etc.
  - Domain rules: classify URLs as educational, answer-farm, or off-task
  - Window rules: identify off-task apps (games, social media) or on-task apps (Google Docs)
  - If the pre-filter produces a high-confidence result, skip the API call

- **Stage 2 (Claude API)**: For ambiguous cases only
  - Send the screenshot (base64) + assignment context + window info
  - Claude returns a structured JSON classification
  - Parse into `ClassificationResult`: state, confidence, suggested intervention

### 4. Intervention
- If `off_task`: Type A gentle redirect overlay
- If `shortcut_seeking`: Type B (explanation redirect) or C (effort prompt)
- If `needs_parent_approval`: Type D (permission gate) or E (parent escalation)
- Events logged for every classification and intervention

### 5. Parent Approval Loop
- Child requests permission for something outside session bounds
- Backend creates `ApprovalRequest`, notifies parent via WebSocket
- Parent sees request in approval inbox with context
- Parent approves or denies with optional guidance
- Result flows back to desktop shell

### 6. Session End
- Parent ends session from dashboard (or timer expires)
- Backend computes summary: aligned minutes, drift count, shortcut count, narrative
- Parent views summary

## Event Flow

All events are logged to the backend throughout the session:

```
session_started → [loop: window_changed, screenshot_captured, alignment_scored,
drift_detected, shortcut_detected, intervention_rendered, approval_requested,
approval_granted/denied] → session_ended → summary_generated
```
