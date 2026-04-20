//! Native tray integration for the desktop shell.

use crate::shell::{hide_main_window, reveal_main_window, toggle_main_window};
use tauri::{
    App, AppHandle,
    menu::{Menu, MenuItem},
    tray::{MouseButton, MouseButtonState, TrayIconBuilder, TrayIconEvent},
};

const TRAY_ID: &str = "mentoros-shell-tray";
const SHOW_ID: &str = "show-window";
const HIDE_ID: &str = "hide-window";
const QUIT_ID: &str = "quit-app";

pub fn build_tray(app: &App) -> tauri::Result<()> {
    let show = MenuItem::with_id(app, SHOW_ID, "Show MentorOS", true, None::<&str>)?;
    let hide = MenuItem::with_id(app, HIDE_ID, "Hide MentorOS", true, None::<&str>)?;
    let quit = MenuItem::with_id(app, QUIT_ID, "Quit", true, None::<&str>)?;
    let menu = Menu::with_items(app, &[&show, &hide, &quit])?;

    TrayIconBuilder::with_id(TRAY_ID)
        .icon(tauri::include_image!("./icons/32x32.png"))
        .icon_as_template(true)
        .menu(&menu)
        .show_menu_on_left_click(false)
        .on_menu_event(|app, event| match event.id().as_ref() {
            SHOW_ID => {
                let _ = reveal_main_window(app);
            }
            HIDE_ID => {
                let _ = hide_main_window(app);
            }
            QUIT_ID => {
                app.exit(0);
            }
            _ => {}
        })
        .on_tray_icon_event(|tray, event| {
            if matches!(
                event,
                TrayIconEvent::Click {
                    button: MouseButton::Left,
                    button_state: MouseButtonState::Up,
                    ..
                }
            ) {
                let _ = toggle_main_window(&tray.app_handle());
            }
        })
        .build(app)?;

    Ok(())
}

pub fn close_to_tray(app: &AppHandle) {
    let _ = hide_main_window(app);
}
