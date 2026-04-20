import { z } from "zod";

export const alignmentStateSchema = z.enum([
  "on_task",
  "plausibly_related",
  "off_task",
  "shortcut_seeking",
  "needs_parent_approval",
]);

export const approvalStatusSchema = z.enum([
  "pending",
  "approved_once",
  "approved_session",
  "denied",
]);

export const interventionTypeSchema = z.enum([
  "gentle_redirect",
  "explanation_redirect",
  "effort_prompt",
  "permission_gate",
  "parent_escalation",
]);

export const childSchema = z.object({
  id: z.string(),
  name: z.string(),
  grade_band: z.string().nullable().optional(),
  parent_id: z.string(),
  created_at: z.string(),
});

export const assignmentSchema = z.object({
  id: z.string(),
  title: z.string(),
  subject: z.string(),
  description: z.string().nullable().optional(),
  allowed_resources: z.array(z.string()).nullable().optional(),
  due_date: z.string().nullable().optional(),
  source_type: z.string(),
  created_at: z.string(),
});

export const sessionSchema = z.object({
  id: z.string(),
  child_id: z.string(),
  assignment_id: z.string(),
  started_at: z.string(),
  ended_at: z.string().nullable().optional(),
  status: z.string(),
  child: childSchema.nullable().optional(),
  assignment: assignmentSchema.nullable().optional(),
});

export const approvalRequestSchema = z.object({
  id: z.string(),
  session_id: z.string(),
  requested_target: z.string(),
  child_reason: z.string().nullable().optional(),
  screenshot_ref_temporary: z.string().nullable().optional(),
  status: approvalStatusSchema,
  parent_response: z.string().nullable().optional(),
  created_at: z.string(),
  resolved_at: z.string().nullable().optional(),
});

export const classificationSchema = z.object({
  state: alignmentStateSchema,
  confidence: z.number(),
  suggested_intervention: z.string().nullable().optional(),
  trigger_parent_request: z.boolean().default(false),
  reasoning: z.string().nullable().optional(),
});

export const interventionSchema = z.object({
  should_intervene: z.boolean(),
  intervention_type: interventionTypeSchema.nullable().optional(),
  message: z.string().nullable().optional(),
  trigger_parent_request: z.boolean().default(false),
  requires_explicit_child_request: z.boolean().default(false),
});

export const chromebookEvaluationSchema = z.object({
  session_id: z.string(),
  assignment: assignmentSchema,
  classification: classificationSchema,
  intervention: interventionSchema,
  pending_approval: approvalRequestSchema.nullable().optional(),
});

export const chromebookSnapshotSchema = z.object({
  session_id: z.string(),
  app_name: z.string(),
  window_title: z.string(),
  url: z.string().nullable().optional(),
  screenshot_b64: z.string().nullable().optional(),
});

export const approvalCreateSchema = z.object({
  session_id: z.string(),
  requested_target: z.string(),
  child_reason: z.string().trim().min(1).max(500),
  screenshot_ref_temporary: z.string().nullable().optional(),
});

export type AlignmentState = z.infer<typeof alignmentStateSchema>;
export type ApprovalRequest = z.infer<typeof approvalRequestSchema>;
export type Assignment = z.infer<typeof assignmentSchema>;
export type ChromebookEvaluation = z.infer<typeof chromebookEvaluationSchema>;
export type Session = z.infer<typeof sessionSchema>;
