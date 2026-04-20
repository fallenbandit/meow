# API Contracts

Base URL: `http://localhost:8000/api/v1`

## Parents

### POST /parents
Create a parent account.

**Request:**
```json
{ "name": "Demo Parent", "email": "parent@mentoros.demo" }
```

**Response (201):**
```json
{
  "id": "f92e8ab1-201b-4090-89e6-de2b5bbf5c3d",
  "name": "Demo Parent",
  "email": "parent@mentoros.demo",
  "device_token": null,
  "created_at": "2026-04-19T13:00:00.000000"
}
```

### GET /parents/{id}
Get parent with their children.

**Response (200):**
```json
{
  "id": "f92e8ab1-...",
  "name": "Demo Parent",
  "email": "parent@mentoros.demo",
  "children": [
    { "id": "9826302f-...", "name": "Billy", "grade_band": "middle_school" }
  ]
}
```

### POST /parents/{id}/children
Add a child to a parent.

**Request:**
```json
{ "name": "Billy", "grade_band": "middle_school" }
```

## Assignments

### POST /assignments
Create an assignment.

**Request:**
```json
{
  "title": "Pythagorean Theorem Worksheet",
  "subject": "Geometry",
  "description": "Complete the worksheet. Show all work.",
  "allowed_resources": ["khanacademy.org", "calculator"],
  "expected_deliverable": "Completed worksheet in Google Docs",
  "source_type": "manual"
}
```

### GET /assignments
List all assignments.

### GET /assignments/{id}
Get a single assignment.

## Sessions

### POST /sessions
Start a new study session.

**Request:**
```json
{
  "child_id": "9826302f-...",
  "assignment_id": "7fb70cd0-..."
}
```

**Response (201):**
```json
{
  "id": "abc123",
  "child_id": "9826302f-...",
  "assignment_id": "7fb70cd0-...",
  "started_at": "2026-04-19T13:05:00.000000",
  "ended_at": null,
  "status": "active",
  "child": {
    "id": "9826302f-...",
    "name": "Billy",
    "grade_band": "6-8",
    "parent_id": "f92e8ab1-..."
  },
  "assignment": {
    "id": "7fb70cd0-...",
    "title": "Pythagorean Theorem Practice",
    "subject": "Geometry",
    "description": "Complete the worksheet on the Pythagorean Theorem.",
    "allowed_resources": [
      "Khan Academy - Pythagorean Theorem",
      "Google Docs - Geometry Worksheet"
    ],
    "source_type": "manual"
  }
}
```

### GET /sessions
List sessions. Optional query: `?status=active`

### GET /sessions/{id}
Get session detail.

### PATCH /sessions/{id}
Update session (end it, change status).

**Request:**
```json
{ "status": "ended" }
```

## Events

### POST /events
Ingest a batch of events.

**Request:**
```json
[
  {
    "session_id": "abc123",
    "event_type": "alignment_scored",
    "screen_context": "Google Docs - Geometry Worksheet",
    "active_window_title": "Pythagorean Theorem Worksheet",
    "state": "on_task",
    "confidence": 0.92
  },
  {
    "session_id": "abc123",
    "event_type": "drift_detected",
    "active_window_title": "YouTube - Gaming Video",
    "state": "off_task",
    "confidence": 0.95
  }
]
```

### GET /sessions/{id}/events
Get all events for a session, ordered by timestamp.

## Chromebook Evaluation

### POST /chromebook/evaluate
Evaluate the active Chrome tab for a bound study session. This endpoint is used
by the Chromebook extension and emits `window_changed`, `alignment_scored`, and
intervention-related events as part of the same request.

**Request:**
```json
{
  "session_id": "abc123",
  "app_name": "Google Chrome",
  "window_title": "Chegg Study | Pythagorean theorem answers",
  "url": "https://www.chegg.com/homework-help/questions-and-answers"
}
```

**Response (201):**
```json
{
  "session_id": "abc123",
  "assignment": {
    "id": "7fb70cd0-...",
    "title": "Pythagorean Theorem Practice",
    "subject": "Geometry",
    "description": "Complete the worksheet on the Pythagorean Theorem.",
    "allowed_resources": [
      "Khan Academy - Pythagorean Theorem",
      "Google Docs - Geometry Worksheet"
    ],
    "source_type": "manual"
  },
  "classification": {
    "state": "shortcut_seeking",
    "confidence": 0.88,
    "suggested_intervention": "Try this approved explainer before looking for the answer.",
    "trigger_parent_request": false
  },
  "intervention": {
    "should_intervene": true,
    "intervention_type": "explanation_redirect",
    "message": "Try this approved explainer before looking for the answer.",
    "trigger_parent_request": false,
    "requires_explicit_child_request": false
  },
  "pending_approval": null
}
```

## Approvals

### POST /approvals
Create an approval request.

**Request:**
```json
{
  "session_id": "abc123",
  "requested_target": "youtube.com - Math tutorial",
  "child_reason": "I want to watch a video about triangles"
}
```

**Response (201):**
```json
{
  "id": "req456",
  "session_id": "abc123",
  "requested_target": "youtube.com - Math tutorial",
  "child_reason": "I want to watch a video about triangles",
  "status": "pending",
  "parent_response": null,
  "created_at": "2026-04-19T13:15:00.000000",
  "resolved_at": null
}
```

### GET /approvals
List approvals. Optional queries: `?status=pending`, `?session_id=abc123`

### PATCH /approvals/{id}
Resolve an approval request.

**Request:**
```json
{
  "status": "approved_once",
  "parent_response": "OK, but only for 10 minutes"
}
```

**Status options:** `approved_once`, `approved_session`, `denied`

## Summaries

### POST /sessions/{id}/summary
Generate a summary from session events.

**Response (200):**
```json
{
  "id": "sum789",
  "session_id": "abc123",
  "aligned_minutes": 28.5,
  "drift_count": 2,
  "shortcut_count": 1,
  "approval_count": 1,
  "narrative": "34-minute geometry session. Billy stayed aligned most of the time, drifted twice to unrelated content, was redirected once from direct-answer seeking, requested one exception, and finished the worksheet."
}
```

### GET /sessions/{id}/summary
Get the summary for a session.

## Seed Data

### POST /seed
Create demo data (parent, child, geometry assignment).

**Response (200):**
```json
{
  "parent_id": "f92e8ab1-...",
  "child_id": "9826302f-...",
  "assignment_id": "7fb70cd0-...",
  "message": "Demo data created successfully"
}
```

## WebSocket

### WS /ws
WebSocket endpoint for real-time notifications.

**Messages sent to client:**
```json
{
  "type": "approval_request",
  "data": { "id": "req456", "session_id": "abc123", "requested_target": "..." }
}
```
```json
{
  "type": "session_update",
  "data": { "id": "abc123", "status": "ended" }
}
```
