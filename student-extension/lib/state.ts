import type {
  ApprovalRequest,
  ChromebookEvaluation,
  Session,
} from "@/lib/contracts";

export interface ExtensionState {
  backendUrl: string;
  monitoringEnabled: boolean;
  selectedSessionId: string | null;
  sessions: Session[];
  activeSession: Session | null;
  pendingApproval: ApprovalRequest | null;
  lastEvaluation: ChromebookEvaluation | null;
  lastError: string | null;
  lastSampledAt: string | null;
}

const DEFAULT_STATE: ExtensionState = {
  backendUrl: "http://127.0.0.1:8000",
  monitoringEnabled: false,
  selectedSessionId: null,
  sessions: [],
  activeSession: null,
  pendingApproval: null,
  lastEvaluation: null,
  lastError: null,
  lastSampledAt: null,
};

export async function getState(): Promise<ExtensionState> {
  const stored = await browser.storage.local.get(
    DEFAULT_STATE as unknown as Record<string, unknown>,
  );
  return stored as unknown as ExtensionState;
}

export async function patchState(
  patch: Partial<ExtensionState>,
): Promise<ExtensionState> {
  const current = await getState();
  const next = {
    ...current,
    ...patch,
  };
  await browser.storage.local.set(next);
  return next;
}

export async function resetTransientState(): Promise<void> {
  await patchState({
    lastError: null,
    lastEvaluation: null,
    pendingApproval: null,
    lastSampledAt: null,
  });
}
