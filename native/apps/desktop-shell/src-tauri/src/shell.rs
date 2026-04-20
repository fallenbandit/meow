//! Shared shell state and command-facing adapters for the desktop runtime.

use crate::api::{ApiApprovalRequest, ApiEvaluationResponse, ApiSession, MentorBackendClient};
use chrono::Utc;
use mentoros_core::{
    AlignmentState, EventType, InvalidTransition, SessionState, SessionStateMachine,
};
use serde::{Deserialize, Serialize, Serializer};
use std::{
    env,
    sync::{Mutex, MutexGuard},
};
use tauri::{AppHandle, Manager, WebviewWindow};
use thiserror::Error;

pub const MAIN_WINDOW_LABEL: &str = "main";
const DEFAULT_BACKEND_URL: &str = "http://127.0.0.1:8000";

#[derive(Debug, Default)]
pub struct AppState {
    inner: Mutex<ShellState>,
}

#[derive(Debug)]
struct ShellState {
    session: SessionStateMachine,
    backend_url: String,
    sessions: Vec<ApiSession>,
    selected_session_id: Option<String>,
    monitoring_enabled: bool,
    capture_enabled: bool,
    last_window_fingerprint: Option<String>,
    last_window: Option<ObservedWindow>,
    last_evaluation: Option<EvaluationSummary>,
    pending_approval: Option<ApiApprovalRequest>,
    last_error: Option<String>,
}

impl Default for ShellState {
    fn default() -> Self {
        Self {
            session: SessionStateMachine::default(),
            backend_url: resolve_backend_url(),
            sessions: Vec::new(),
            selected_session_id: None,
            monitoring_enabled: false,
            capture_enabled: true,
            last_window_fingerprint: None,
            last_window: None,
            last_evaluation: None,
            pending_approval: None,
            last_error: None,
        }
    }
}

#[derive(Debug, Clone, Copy, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum SessionAction {
    Start,
    Pause,
    Resume,
    Stop,
    Reset,
}

#[derive(Debug, Clone, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct ObservedWindow {
    pub app_name: String,
    pub window_title: String,
    pub process_path: String,
    pub process_id: u64,
    pub window_id: String,
    pub observed_at: String,
}

#[derive(Debug, Clone, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct EvaluationSummary {
    pub observed_at: String,
    pub screenshot_attached: bool,
    pub response: ApiEvaluationResponse,
}

#[derive(Debug, Clone, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct ShellSnapshot {
    pub current_state: &'static str,
    pub started_at: Option<String>,
    pub allowed_transitions: Vec<&'static str>,
    pub event_types: Vec<&'static str>,
    pub alignment_states: Vec<&'static str>,
    pub window_visible: bool,
    pub window_label: &'static str,
    pub runtime_flavor: &'static str,
    pub backend_url: String,
    pub sessions: Vec<ApiSession>,
    pub selected_session_id: Option<String>,
    pub selected_session: Option<ApiSession>,
    pub monitoring_enabled: bool,
    pub capture_enabled: bool,
    pub last_window: Option<ObservedWindow>,
    pub last_evaluation: Option<EvaluationSummary>,
    pub pending_approval: Option<ApiApprovalRequest>,
    pub last_error: Option<String>,
}

#[derive(Debug, Clone)]
pub struct MonitorRequest {
    pub backend_url: String,
    pub session_id: String,
    pub observed_window: ObservedWindow,
    pub capture_enabled: bool,
}

#[derive(Debug, Error)]
pub enum CommandError {
    #[error("main window is unavailable")]
    WindowUnavailable,
    #[error("state lock poisoned")]
    StateLockPoisoned,
    #[error("window operation failed: {0}")]
    WindowOperation(String),
    #[error("{0}")]
    InvalidTransition(String),
    #[error("choose a live session before starting supervision")]
    MissingSessionSelection,
    #[error("backend request failed: {0}")]
    Backend(String),
}

impl Serialize for CommandError {
    fn serialize<S>(&self, serializer: S) -> Result<S::Ok, S::Error>
    where
        S: Serializer,
    {
        serializer.serialize_str(&self.to_string())
    }
}

impl From<InvalidTransition> for CommandError {
    fn from(value: InvalidTransition) -> Self {
        Self::InvalidTransition(value.to_string())
    }
}

impl AppState {
    pub fn snapshot(&self, app: &AppHandle) -> Result<ShellSnapshot, CommandError> {
        let state = self.lock_inner()?;
        build_snapshot(app, &state)
    }

    pub fn transition(
        &self,
        app: &AppHandle,
        action: SessionAction,
    ) -> Result<ShellSnapshot, CommandError> {
        {
            let mut state = self.lock_inner()?;
            apply_action(&mut state, action)?;
        }

        if matches!(action, SessionAction::Start | SessionAction::Resume) {
            reveal_main_window(app)?;
        }

        self.snapshot(app)
    }

    pub async fn refresh_sessions(&self, app: &AppHandle) -> Result<ShellSnapshot, CommandError> {
        let (backend_url, selected_session_id) = {
            let state = self.lock_inner()?;
            (state.backend_url.clone(), state.selected_session_id.clone())
        };

        let client = MentorBackendClient::new(backend_url);
        let sessions = client
            .list_sessions(Some("active"))
            .await
            .map_err(|error| CommandError::Backend(error.to_string()))?;

        let pending_approval = if let Some(session_id) = selected_session_id.as_deref() {
            client
                .list_pending_approvals(session_id)
                .await
                .map_err(|error| CommandError::Backend(error.to_string()))?
                .into_iter()
                .next()
        } else {
            None
        };

        {
            let mut state = self.lock_inner()?;
            state.sessions = sessions;
            if let Some(selected) = state.selected_session_id.as_ref() {
                let selection_still_exists =
                    state.sessions.iter().any(|session| session.id == *selected);
                if !selection_still_exists {
                    state.selected_session_id = None;
                    state.pending_approval = None;
                    state.last_window_fingerprint = None;
                } else {
                    state.pending_approval = pending_approval;
                }
            }
            state.last_error = None;
        }

        self.snapshot(app)
    }

    pub fn set_backend_url(
        &self,
        app: &AppHandle,
        backend_url: String,
    ) -> Result<ShellSnapshot, CommandError> {
        let mut state = self.lock_inner()?;
        state.backend_url = backend_url.trim_end_matches('/').to_owned();
        state.last_window_fingerprint = None;
        state.last_error = None;
        drop(state);
        self.snapshot(app)
    }

    pub fn select_session(
        &self,
        app: &AppHandle,
        session_id: Option<String>,
    ) -> Result<ShellSnapshot, CommandError> {
        let mut state = self.lock_inner()?;
        state.selected_session_id = session_id;
        state.pending_approval = None;
        state.last_window_fingerprint = None;
        state.last_error = None;
        drop(state);
        self.snapshot(app)
    }

    pub fn begin_window_sample(
        &self,
        observed_window: ObservedWindow,
    ) -> Result<Option<MonitorRequest>, CommandError> {
        if is_internal_window(&observed_window) {
            return Ok(None);
        }

        let mut state = self.lock_inner()?;
        if !state.monitoring_enabled || state.session.state() != SessionState::Active {
            return Ok(None);
        }

        let Some(session_id) = state.selected_session_id.clone() else {
            return Ok(None);
        };

        let fingerprint = window_fingerprint(&observed_window);
        if state.last_window_fingerprint.as_deref() == Some(fingerprint.as_str()) {
            return Ok(None);
        }

        state.last_window_fingerprint = Some(fingerprint);
        state.last_window = Some(observed_window.clone());
        state.last_error = None;

        Ok(Some(MonitorRequest {
            backend_url: state.backend_url.clone(),
            session_id,
            observed_window,
            capture_enabled: state.capture_enabled,
        }))
    }

    pub fn record_evaluation(
        &self,
        observed_window: ObservedWindow,
        screenshot_attached: bool,
        evaluation: ApiEvaluationResponse,
    ) -> Result<(), CommandError> {
        let mut state = self.lock_inner()?;
        state.last_window = Some(observed_window.clone());
        state.pending_approval = evaluation.pending_approval.clone();
        state.last_evaluation = Some(EvaluationSummary {
            observed_at: observed_window.observed_at.clone(),
            screenshot_attached,
            response: evaluation,
        });
        state.last_error = None;
        Ok(())
    }

    pub fn record_monitor_error(&self, message: impl Into<String>) -> Result<(), CommandError> {
        let mut state = self.lock_inner()?;
        state.last_error = Some(message.into());
        Ok(())
    }

    fn lock_inner(&self) -> Result<MutexGuard<'_, ShellState>, CommandError> {
        self.inner
            .lock()
            .map_err(|_| CommandError::StateLockPoisoned)
    }
}

pub fn hide_main_window(app: &AppHandle) -> Result<(), CommandError> {
    main_window(app)?
        .hide()
        .map_err(|error| CommandError::WindowOperation(error.to_string()))
}

pub fn reveal_main_window(app: &AppHandle) -> Result<(), CommandError> {
    let window = main_window(app)?;
    window
        .show()
        .map_err(|error| CommandError::WindowOperation(error.to_string()))?;
    let _ = window.unminimize();
    window
        .set_focus()
        .map_err(|error| CommandError::WindowOperation(error.to_string()))
}

pub fn toggle_main_window(app: &AppHandle) -> Result<(), CommandError> {
    let window = main_window(app)?;
    let is_visible = window
        .is_visible()
        .map_err(|error| CommandError::WindowOperation(error.to_string()))?;

    if is_visible {
        window
            .hide()
            .map_err(|error| CommandError::WindowOperation(error.to_string()))
    } else {
        let _ = window.show();
        let _ = window.unminimize();
        window
            .set_focus()
            .map_err(|error| CommandError::WindowOperation(error.to_string()))
    }
}

fn apply_action(state: &mut ShellState, action: SessionAction) -> Result<(), CommandError> {
    match action {
        SessionAction::Start => {
            if state.selected_session_id.is_none() {
                return Err(CommandError::MissingSessionSelection);
            }
            state.session.start()?;
            state.monitoring_enabled = true;
            state.last_window_fingerprint = None;
        }
        SessionAction::Pause => {
            state.session.pause()?;
            state.monitoring_enabled = false;
        }
        SessionAction::Resume => {
            if state.selected_session_id.is_none() {
                return Err(CommandError::MissingSessionSelection);
            }
            state.session.resume()?;
            state.monitoring_enabled = true;
            state.last_window_fingerprint = None;
        }
        SessionAction::Stop => {
            state.session.stop()?;
            state.monitoring_enabled = false;
            state.last_window_fingerprint = None;
        }
        SessionAction::Reset => {
            state.session.reset()?;
            state.monitoring_enabled = false;
            state.last_window_fingerprint = None;
            state.last_window = None;
            state.last_evaluation = None;
            state.pending_approval = None;
            state.last_error = None;
        }
    }

    Ok(())
}

fn build_snapshot(app: &AppHandle, state: &ShellState) -> Result<ShellSnapshot, CommandError> {
    let window = main_window(app)?;
    let window_visible = window
        .is_visible()
        .map_err(|error| CommandError::WindowOperation(error.to_string()))?;
    let selected_session = state
        .selected_session_id
        .as_ref()
        .and_then(|selected| {
            state
                .sessions
                .iter()
                .find(|session| session.id == *selected)
        })
        .cloned();

    Ok(ShellSnapshot {
        current_state: state.session.state().as_str(),
        started_at: state.session.started_at().map(|value| value.to_rfc3339()),
        allowed_transitions: state
            .session
            .allowed_transitions()
            .into_iter()
            .map(SessionState::as_str)
            .collect(),
        event_types: EventType::all()
            .iter()
            .copied()
            .map(EventType::as_str)
            .collect(),
        alignment_states: AlignmentState::all()
            .iter()
            .copied()
            .map(AlignmentState::as_str)
            .collect(),
        window_visible,
        window_label: MAIN_WINDOW_LABEL,
        runtime_flavor: "tauri",
        backend_url: state.backend_url.clone(),
        sessions: state.sessions.clone(),
        selected_session_id: state.selected_session_id.clone(),
        selected_session,
        monitoring_enabled: state.monitoring_enabled,
        capture_enabled: state.capture_enabled,
        last_window: state.last_window.clone(),
        last_evaluation: state.last_evaluation.clone(),
        pending_approval: state.pending_approval.clone(),
        last_error: state.last_error.clone(),
    })
}

fn is_internal_window(observed_window: &ObservedWindow) -> bool {
    let title = observed_window.window_title.to_ascii_lowercase();
    let app_name = observed_window.app_name.to_ascii_lowercase();
    title.contains("mentoros") || app_name.contains("mentoros")
}

fn main_window(app: &AppHandle) -> Result<WebviewWindow, CommandError> {
    app.get_webview_window(MAIN_WINDOW_LABEL)
        .ok_or(CommandError::WindowUnavailable)
}

fn resolve_backend_url() -> String {
    env::var("MENTOROS_BACKEND_URL")
        .or_else(|_| env::var("BACKEND_URL"))
        .unwrap_or_else(|_| String::from(DEFAULT_BACKEND_URL))
        .trim_end_matches('/')
        .to_owned()
}

fn window_fingerprint(observed_window: &ObservedWindow) -> String {
    format!(
        "{}::{}::{}::{}",
        observed_window.app_name,
        observed_window.window_title,
        observed_window.process_id,
        observed_window.window_id
    )
}

pub fn make_observed_window(
    app_name: String,
    window_title: String,
    process_path: String,
    process_id: u64,
    window_id: String,
) -> ObservedWindow {
    ObservedWindow {
        app_name,
        window_title,
        process_path,
        process_id,
        window_id,
        observed_at: Utc::now().to_rfc3339(),
    }
}

#[cfg(test)]
mod tests {
    use super::{ObservedWindow, is_internal_window, window_fingerprint};

    fn observed_window(title: &str, app_name: &str) -> ObservedWindow {
        ObservedWindow {
            app_name: app_name.to_owned(),
            window_title: title.to_owned(),
            process_path: String::from("/Applications/Test.app"),
            process_id: 42,
            window_id: String::from("abc123"),
            observed_at: String::from("2026-04-19T12:00:00Z"),
        }
    }

    #[test]
    fn mentoros_window_is_treated_as_internal() {
        assert!(is_internal_window(&observed_window(
            "MentorOS Desktop Shell",
            "MentorOS",
        )));
    }

    #[test]
    fn window_fingerprint_is_stable() {
        let fingerprint = window_fingerprint(&observed_window("Docs", "Safari"));
        assert_eq!(fingerprint, "Safari::Docs::42::abc123");
    }
}
