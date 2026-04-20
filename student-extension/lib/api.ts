import type {
  ApprovalRequest,
  ChromebookEvaluation,
  Session,
} from "@/lib/contracts";
import {
  approvalCreateSchema,
  approvalRequestSchema,
  chromebookEvaluationSchema,
  sessionSchema,
} from "@/lib/contracts";

function normalizeBaseUrl(value: string): string {
  return value.replace(/\/+$/, "");
}

export class MentorApi {
  private readonly baseUrl: string;

  constructor(baseUrl: string) {
    this.baseUrl = normalizeBaseUrl(baseUrl);
  }

  private async request<T>(
    path: string,
    init: RequestInit,
    parse: (body: unknown) => T,
  ): Promise<T> {
    const response = await fetch(`${this.baseUrl}/api/v1${path}`, {
      ...init,
      headers: {
        "Content-Type": "application/json",
        // Alpha-only: parent-facing endpoints are gated behind a demo bearer
        // token. The student extension needs to read session state + create
        // approval requests, so it rides on the same token in demo mode.
        Authorization: "Bearer demo-parent-001",
        ...(init.headers ?? {}),
      },
    });

    if (!response.ok) {
      throw new Error(`API ${response.status}: ${await response.text()}`);
    }

    return parse(await response.json());
  }

  async listSessions(status = "active"): Promise<Session[]> {
    const query = status ? `?status=${encodeURIComponent(status)}` : "";
    return this.request(`/sessions${query}`, { method: "GET" }, (body) =>
      sessionSchema.array().parse(body),
    );
  }

  async getSession(sessionId: string): Promise<Session> {
    return this.request(`/sessions/${sessionId}`, { method: "GET" }, (body) =>
      sessionSchema.parse(body),
    );
  }

  async evaluateSnapshot(input: {
    sessionId: string;
    windowTitle: string;
    url: string | null;
  }): Promise<ChromebookEvaluation> {
    return this.request(
      "/chromebook/evaluate",
      {
        method: "POST",
        body: JSON.stringify({
          session_id: input.sessionId,
          app_name: "Google Chrome",
          window_title: input.windowTitle,
          url: input.url,
        }),
      },
      (body) => chromebookEvaluationSchema.parse(body),
    );
  }

  async createApproval(input: {
    sessionId: string;
    requestedTarget: string;
    childReason: string;
  }): Promise<ApprovalRequest> {
    approvalCreateSchema.parse({
      session_id: input.sessionId,
      requested_target: input.requestedTarget,
      child_reason: input.childReason,
    });

    return this.request(
      "/approvals",
      {
        method: "POST",
        body: JSON.stringify({
          session_id: input.sessionId,
          requested_target: input.requestedTarget,
          child_reason: input.childReason,
        }),
      },
      (body) => approvalRequestSchema.parse(body),
    );
  }

  async listPendingApprovals(sessionId: string): Promise<ApprovalRequest[]> {
    return this.request(
      `/approvals?status=pending&session_id=${encodeURIComponent(sessionId)}`,
      { method: "GET" },
      (body) => approvalRequestSchema.array().parse(body),
    );
  }
}
