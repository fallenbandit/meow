//! MentorOS desktop shell entrypoint for the Tauri-based runtime adapter.

mod api;
mod commands;
mod shell;
mod tray;
mod watcher;

use shell::AppState;
use tauri::{Manager, WindowEvent};

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    tauri::Builder::default()
        .manage(AppState::default())
        .setup(|app| {
            tray::build_tray(app)?;
            watcher::spawn(app.handle().clone());
            Ok(())
        })
        .invoke_handler(tauri::generate_handler![
            commands::get_shell_snapshot,
            commands::transition_session,
            commands::refresh_sessions,
            commands::select_session,
            commands::set_backend_url,
            commands::overlay_dismiss_and_focus_assignment,
            commands::overlay_submit_approval,
        ])
        .on_window_event(|window, event| {
            if let WindowEvent::CloseRequested { api, .. } = event {
                // The overlay window has closable=false, but just in case
                // the OS still routes a close, prevent it without dumping
                // the user into the tray.
                if window.label() == "overlay" {
                    api.prevent_close();
                    return;
                }
                api.prevent_close();
                tray::close_to_tray(&window.app_handle());
            }
        })
        .run(tauri::generate_context!())
        .expect("error while running MentorOS desktop shell");
}
