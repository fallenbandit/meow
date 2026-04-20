# Golden Path Demo Script

## Demo Assignment
- **Subject**: Geometry
- **Topic**: Pythagorean Theorem
- **Deliverable**: Worksheet in Google Docs
- **Allowed Resources**: Khan Academy, textbook PDF, calculator

## Setup
Follow [demo-setup.md](demo-setup.md) to get all services running before starting.

---

## Step 1: Parent Creates Session (Parent Web)

1. Open http://localhost:3000
2. Navigate to **Sessions → New Session**
3. Select child **"Billy"**
4. Select assignment **"Pythagorean Theorem Worksheet"**
5. Click **"Start Session"**

**Expected**: Session appears as "Active" on the dashboard. Desktop shell shows study banner.

---

## Step 2: Child Opens Worksheet (Desktop Shell)

1. Child opens Google Docs with the geometry worksheet
2. Desktop client captures: `app=Google Docs, title=Pythagorean Theorem Worksheet`

**Expected**:
- System classifies as `on_task` (confidence ~0.90)
- No intervention — system stays silent
- Event logged: `alignment_scored` with `state=on_task`

---

## Step 3: Child Opens Relevant Explainer (Desktop Shell)

1. Child opens Khan Academy in browser
2. Navigates to Pythagorean Theorem video
3. Desktop captures: `app=Chrome, title=Pythagorean Theorem | Khan Academy, url=khanacademy.org`

**Expected**:
- System classifies as `plausibly_related` (confidence ~0.70)
- No intervention — treated as legitimate study resource
- Khan Academy is in the allowed resources list

---

## Step 4: Child Opens Unrelated Content (Desktop Shell)

1. Child opens YouTube and searches for gaming content
2. Desktop captures: `app=Chrome, title=Fortnite Chapter 5 - YouTube, url=youtube.com`

**Expected**:
- System classifies as `off_task` (confidence ~0.90)
- **Type A intervention overlay appears**: "This looks unrelated to your assignment."
- Child dismisses overlay, returns to work
- Events logged: `drift_detected`, `intervention_rendered`

---

## Step 5: Child Seeks Direct Answer (Desktop Shell)

1. Child opens new tab
2. Searches "pythagorean theorem worksheet answers"
3. Desktop captures the search query in the window title

**Expected**:
- System classifies as `shortcut_seeking` (confidence ~0.90)
- **Type B intervention overlay**: "Try this approved explainer before looking for the answer."
- Suggests Khan Academy link
- Events logged: `shortcut_detected`, `intervention_rendered`

---

## Step 6: Child Requests Permission (Desktop Shell)

1. Child wants to use an unapproved resource
2. **Type D overlay appears**: "This is outside your current study session. Request permission?"
3. Child clicks "Request" button
4. Child enters reason: "I want to watch a video about triangles"

**Expected**:
- Approval request created in backend
- Parent notification appears in approval inbox

---

## Step 7: Parent Approves (Parent Web)

1. Parent sees notification in approval inbox
2. Card shows: "youtube.com - Math tutorial", reason: "I want to watch a video about triangles"
3. Parent clicks **"Approve Once"**
4. Optionally adds note: "OK, but only for 10 minutes"

**Expected**:
- Approval status changes to `approved_once`
- Desktop shell receives approval, overlay dismisses
- Events logged: `approval_granted`

---

## Step 8: Session Ends (Both)

1. Parent clicks **"End Session"** on the dashboard
2. Or: session timer expires

**Expected**:
- Session status changes to `ended`
- Summary is generated automatically
- Parent sees summary:

> 34-minute geometry session. Billy stayed aligned most of the time, drifted twice to unrelated content, was redirected once from direct-answer seeking, requested one exception, and finished the worksheet.

---

## Timing
- Each step: 30-60 seconds
- Total demo: ~5-8 minutes
- Have mock mode ready as fallback if Claude API is slow

## Fallback
If live classification is flaky, switch to `--mock` mode on the local agent. Mock mode returns deterministic canned responses based on window title patterns.
