//! Backend HTTP client and shared API contracts for the desktop runtime.

use anyhow::{Context, Result};
use reqwest::Method;
use serde::{Deserialize, Serialize, de::DeserializeOwned};

#[derive(Debug, Clone)]
pub struct MentorBackendClient {
    base_url: String,
    http: reqwest::Client,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ApiChild {
    pub id: String,
    pub name: String,
    pub grade_band: Option<String>,
    pub parent_id: String,
    pub created_at: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ApiAssignment {
    pub id: String,
    pub title: String,
    pub subject: String,
    pub description: Option<String>,
    pub allowed_resources: Option<Vec<String>>,
    pub due_date: Option<String>,
    pub source_type: String,
    pub created_at: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ApiSession {
    pub id: String,
    pub child_id: String,
    pub assignment_id: String,
    pub started_at: String,
    pub ended_at: Option<String>,
    pub status: String,
    pub child: Option<ApiChild>,
    pub assignment: Option<ApiAssignment>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ApiApprovalRequest {
    pub id: String,
    pub session_id: String,
    pub requested_target: String,
    pub child_reason: Option<String>,
    pub screenshot_ref_temporary: Option<String>,
    pub status: String,
    pub parent_response: Option<String>,
    pub created_at: String,
    pub resolved_at: Option<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ApiClassification {
    pub state: String,
    pub confidence: f32,
    pub suggested_intervention: Option<String>,
    pub trigger_parent_request: bool,
    pub reasoning: Option<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ApiIntervention {
    pub should_intervene: bool,
    pub intervention_type: Option<String>,
    pub message: Option<String>,
    pub trigger_parent_request: bool,
    pub requires_explicit_child_request: bool,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ApiEvaluationResponse {
    pub session_id: String,
    pub assignment: ApiAssignment,
    pub classification: ApiClassification,
    pub intervention: ApiIntervention,
    pub pending_approval: Option<ApiApprovalRequest>,
}

#[derive(Debug, Clone, Serialize)]
pub struct DesktopSnapshotRequest<'a> {
    pub session_id: &'a str,
    pub app_name: &'a str,
    pub window_title: &'a str,
    pub url: Option<&'a str>,
    pub screenshot_b64: Option<&'a str>,
}

#[derive(Debug, Clone, Serialize)]
pub struct ApprovalCreateRequest<'a> {
    pub session_id: &'a str,
    pub requested_target: &'a str,
    pub child_reason: &'a str,
}

impl MentorBackendClient {
    pub fn new(base_url: impl Into<String>) -> Self {
        Self {
            base_url: normalize_base_url(base_url.into()),
            http: reqwest::Client::new(),
        }
    }

    pub async fn list_sessions(&self, status: Option<&str>) -> Result<Vec<ApiSession>> {
        let mut path = String::from("/sessions");
        if let Some(status) = status {
            path.push_str("?status=");
            path.push_str(status);
        }

        self.request_json(Method::GET, &path, Option::<&()>::None)
            .await
            .context("list sessions")
    }

    pub async fn list_pending_approvals(
        &self,
        session_id: &str,
    ) -> Result<Vec<ApiApprovalRequest>> {
        let path = format!("/approvals?status=pending&session_id={session_id}");
        self.request_json(Method::GET, &path, Option::<&()>::None)
            .await
            .context("list pending approvals")
    }

    pub async fn evaluate_snapshot(
        &self,
        snapshot: &DesktopSnapshotRequest<'_>,
    ) -> Result<ApiEvaluationResponse> {
        self.request_json(Method::POST, "/chromebook/evaluate", Some(snapshot))
            .await
            .context("evaluate desktop snapshot")
    }

    pub async fn create_approval(
        &self,
        body: &ApprovalCreateRequest<'_>,
    ) -> Result<ApiApprovalRequest> {
        self.request_json(Method::POST, "/approvals", Some(body))
            .await
            .context("create approval request")
    }

    async fn request_json<TRequest, TResponse>(
        &self,
        method: Method,
        path: &str,
        body: Option<&TRequest>,
    ) -> Result<TResponse>
    where
        TRequest: Serialize + ?Sized,
        TResponse: DeserializeOwned,
    {
        let url = format!("{}/api/v1{path}", self.base_url);
        let mut request = self
            .http
            .request(method, url)
            // Alpha-only: parent endpoints are gated behind this demo bearer
            // token. Real auth is a later milestone.
            .header("Authorization", "Bearer demo-parent-001");
        if let Some(body) = body {
            request = request.json(body);
        }

        let response = request.send().await.context("send backend request")?;
        let status = response.status();
        if !status.is_success() {
            let body = response.text().await.unwrap_or_default();
            anyhow::bail!("backend {status}: {body}");
        }

        response
            .json::<TResponse>()
            .await
            .context("decode backend response")
    }
}

fn normalize_base_url(value: String) -> String {
    value.trim_end_matches('/').to_owned()
}

#[cfg(test)]
mod tests {
    use super::normalize_base_url;

    #[test]
    fn normalize_base_url_trims_trailing_slashes() {
        assert_eq!(
            normalize_base_url(String::from("http://127.0.0.1:8000///")),
            "http://127.0.0.1:8000"
        );
    }
}
