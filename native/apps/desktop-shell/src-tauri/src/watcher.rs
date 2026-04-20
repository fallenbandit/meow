//! Background watcher loop for active-window observation and backend evaluation.

use crate::{
    api::{DesktopSnapshotRequest, MentorBackendClient},
    shell::{AppState, make_observed_window},
};
use active_win_pos_rs::get_active_window;
use anyhow::{Context, Result};
use base64::{Engine as _, engine::general_purpose::STANDARD};
use image::{DynamicImage, codecs::jpeg::JpegEncoder, imageops::FilterType};
use std::{process::Command, time::Duration};
use tauri::{AppHandle, Emitter, Manager};
use tokio::time::{MissedTickBehavior, interval};
use xcap::Monitor;

const WATCH_INTERVAL: Duration = Duration::from_secs(2);
const SCREENSHOT_MAX_WIDTH: u32 = 1440;
const SCREENSHOT_QUALITY: u8 = 72;

pub fn spawn(app: AppHandle) {
    tauri::async_runtime::spawn(async move {
        let mut ticker = interval(WATCH_INTERVAL);
        ticker.set_missed_tick_behavior(MissedTickBehavior::Skip);

        loop {
            ticker.tick().await;
            if let Err(error) = tick(&app).await {
                let state = app.state::<AppState>();
                let _ = state.record_monitor_error(error.to_string());
            }
        }
    });
}

async fn tick(app: &AppHandle) -> Result<()> {
    let observed_window = observe_active_window().await?;
    let state = app.state::<AppState>();
    let Some(request) = state.begin_window_sample(observed_window.clone())? else {
        return Ok(());
    };

    let screenshot_b64 = if request.capture_enabled {
        capture_primary_monitor().await.unwrap_or_else(|_| None)
    } else {
        None
    };
    let active_url = resolve_active_browser_url(&request.observed_window.app_name).await;

    let client = MentorBackendClient::new(request.backend_url.clone());
    let evaluation = client
        .evaluate_snapshot(&DesktopSnapshotRequest {
            session_id: &request.session_id,
            app_name: &request.observed_window.app_name,
            window_title: &request.observed_window.window_title,
            url: active_url.as_deref(),
            screenshot_b64: screenshot_b64.as_deref(),
        })
        .await?;

    state.record_evaluation(
        request.observed_window.clone(),
        screenshot_b64.is_some(),
        evaluation.clone(),
    )?;

    app.emit("mentoros://evaluation", &evaluation)
        .context("emit evaluation event")?;

    if evaluation.intervention.should_intervene {
        app.emit("mentoros://intervention", &evaluation.intervention)
            .context("emit intervention event")?;
    }

    // Hard states — off_task / shortcut_seeking with should_intervene — get
    // a full-screen transparent overlay. Soft states hide it. The overlay
    // window itself listens for mentoros://evaluation and decides what to
    // render, but we still need to show/hide the native window here so its
    // alwaysOnTop + transparent behavior kicks in.
    if let Some(overlay) = app.get_webview_window("overlay") {
        let state = evaluation.classification.state.as_str();
        let is_hard = evaluation.intervention.should_intervene
            && (state == "off_task" || state == "shortcut_seeking");
        if is_hard {
            let _ = overlay.show();
        } else {
            let _ = overlay.hide();
        }
    }

    Ok(())
}

async fn observe_active_window() -> Result<crate::shell::ObservedWindow> {
    let active_window = tokio::task::spawn_blocking(get_active_window)
        .await
        .context("join active window task")?
        .map_err(|_| anyhow::anyhow!("failed to query active window"))?;

    Ok(make_observed_window(
        active_window.app_name,
        active_window.title,
        active_window.process_path.display().to_string(),
        active_window.process_id,
        active_window.window_id,
    ))
}

async fn capture_primary_monitor() -> Result<Option<String>> {
    tokio::task::spawn_blocking(|| {
        let monitors = Monitor::all().context("list monitors")?;
        let monitor = monitors
            .into_iter()
            .find(|monitor| monitor.is_primary().unwrap_or(false))
            .or_else(|| Monitor::all().ok().and_then(|mut monitors| monitors.pop()));

        let Some(monitor) = monitor else {
            return Ok(None);
        };

        let image = monitor.capture_image().context("capture primary monitor")?;
        let dynamic_image = DynamicImage::ImageRgba8(image);
        let resized = if dynamic_image.width() > SCREENSHOT_MAX_WIDTH {
            dynamic_image.resize(SCREENSHOT_MAX_WIDTH, u32::MAX, FilterType::Triangle)
        } else {
            dynamic_image
        };

        let mut bytes = Vec::new();
        let mut encoder = JpegEncoder::new_with_quality(&mut bytes, SCREENSHOT_QUALITY);
        encoder
            .encode_image(&resized)
            .context("encode monitor image as jpeg")?;

        Ok(Some(STANDARD.encode(bytes)))
    })
    .await
    .context("join screenshot task")?
}

async fn resolve_active_browser_url(app_name: &str) -> Option<String> {
    let app_name = app_name.to_owned();
    tokio::task::spawn_blocking(move || current_browser_url(&app_name))
        .await
        .ok()
        .flatten()
}

#[cfg(target_os = "macos")]
fn current_browser_url(app_name: &str) -> Option<String> {
    let script = match app_name.to_ascii_lowercase().as_str() {
        "google chrome" => {
            r#"tell application "Google Chrome" to get URL of active tab of front window"#
        }
        "brave browser" => {
            r#"tell application "Brave Browser" to get URL of active tab of front window"#
        }
        "microsoft edge" => {
            r#"tell application "Microsoft Edge" to get URL of active tab of front window"#
        }
        "arc" => r#"tell application "Arc" to get URL of active tab of front window"#,
        "vivaldi" => r#"tell application "Vivaldi" to get URL of active tab of front window"#,
        "opera" => r#"tell application "Opera" to get URL of active tab of front window"#,
        "safari" => r#"tell application "Safari" to get URL of front document"#,
        _ => return None,
    };

    let output = Command::new("osascript")
        .arg("-e")
        .arg(script)
        .output()
        .ok()?;
    if !output.status.success() {
        return None;
    }

    let url = String::from_utf8(output.stdout).ok()?.trim().to_owned();
    if url.starts_with("http://") || url.starts_with("https://") {
        Some(url)
    } else {
        None
    }
}

#[cfg(not(target_os = "macos"))]
fn current_browser_url(app_name: &str) -> Option<String> {
    let _ = app_name;
    None
}
