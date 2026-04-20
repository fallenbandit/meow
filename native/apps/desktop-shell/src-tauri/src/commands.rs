use crate::{
    api::{ApprovalCreateRequest, MentorBackendClient},
    shell::{AppState, CommandError, SessionAction, ShellSnapshot, reveal_main_window},
};
use tauri::{AppHandle, Manager, State};

#[tauri::command]
pub fn get_shell_snapshot(
    app: AppHandle,
    state: State<'_, AppState>,
) -> Result<ShellSnapshot, CommandError> {
    state.snapshot(&app)
}

#[tauri::command]
pub fn transition_session(
    action: SessionAction,
    app: AppHandle,
    state: State<'_, AppState>,
) -> Result<ShellSnapshot, CommandError> {
    state.transition(&app, action)
}

#[tauri::command]
pub async fn refresh_sessions(
    app: AppHandle,
    state: State<'_, AppState>,
) -> Result<ShellSnapshot, CommandError> {
    state.refresh_sessions(&app).await
}

#[tauri::command]
pub fn select_session(
    session_id: Option<String>,
    app: AppHandle,
    state: State<'_, AppState>,
) -> Result<ShellSnapshot, CommandError> {
    state.select_session(&app, session_id)
}

#[tauri::command]
pub fn set_backend_url(
    backend_url: String,
    app: AppHandle,
    state: State<'_, AppState>,
) -> Result<ShellSnapshot, CommandError> {
    state.set_backend_url(&app, backend_url)
}

/// Hide the overlay and bring the main app window forward. The content-script
/// equivalent on Chromebook navigates to the assignment URL; on desktop we
/// surface the assignment context in the main shell so the child sees where to
/// return to.
#[tauri::command]
pub async fn overlay_dismiss_and_focus_assignment(app: AppHandle) -> Result<(), CommandError> {
    if let Some(overlay) = app.get_webview_window("overlay") {
        overlay
            .hide()
            .map_err(|e| CommandError::WindowOperation(format!("hide overlay: {e}")))?;
    }
    reveal_main_window(&app)?;
    Ok(())
}

/// File a parent-approval request from the overlay. Leaves the overlay
/// visible in an "awaiting parent" state; the watcher loop will hide it on
/// the next evaluation once the parent has resolved the request.
#[tauri::command]
pub async fn overlay_submit_approval(
    reason: String,
    app: AppHandle,
    state: State<'_, AppState>,
) -> Result<(), CommandError> {
    let (backend_url, session_id, requested_target) = {
        let snap = state.snapshot(&app)?;
        let session_id = snap
            .selected_session_id
            .ok_or_else(|| CommandError::MissingSessionSelection)?;
        let requested_target = snap
            .last_window
            .as_ref()
            .map(|w| w.window_title.clone())
            .unwrap_or_else(|| "unknown".to_owned());
        (snap.backend_url, session_id, requested_target)
    };

    let client = MentorBackendClient::new(backend_url);
    client
        .create_approval(&ApprovalCreateRequest {
            session_id: &session_id,
            requested_target: &requested_target,
            child_reason: reason.trim(),
        })
        .await
        .map_err(|e| CommandError::Backend(format!("create approval: {e}")))?;
    Ok(())
}
