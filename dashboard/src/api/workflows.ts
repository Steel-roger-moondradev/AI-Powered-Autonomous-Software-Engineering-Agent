import type {
  IssueWorkflowRequest,
  WorkflowResponse,
  WorkflowRun,
} from "../types/workflow";

const API_BASE = "/api/v1";

async function readResponse<T>(response: Response): Promise<T> {
  const data: unknown = await response.json().catch(() => null);

  if (!response.ok) {
    const message =
      typeof data === "object" &&
      data !== null &&
      "detail" in data &&
      typeof data.detail === "string"
        ? data.detail
        : `Request failed with HTTP ${response.status}`;

    throw new Error(message);
  }

  return data as T;
}

export async function analyzeIssue(
  request: IssueWorkflowRequest,
): Promise<WorkflowResponse> {
  const response = await fetch(`${API_BASE}/workflows/issue-analysis`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(request),
  });

  return readResponse<WorkflowResponse>(response);
}

export async function getWorkflowRun(runId: string): Promise<WorkflowRun> {
  const response = await fetch(
    `${API_BASE}/workflows/runs/${encodeURIComponent(runId)}`,
  );

  return readResponse<WorkflowRun>(response);
}
