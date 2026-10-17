export interface IssueWorkflowRequest {
  owner: string;
  repo: string;
  issue_number: number;
}

export interface WorkflowIssue {
  title?: string;
  body?: string;
  html_url?: string;
  state?: string;
  number?: number;
  [key: string]: unknown;
}

export interface WorkflowResponse {
  run_id?: string;
  status?: string;
  issue?: WorkflowIssue;
  result?: Record<string, unknown> | null;
  error?: string;
  message?: string;
  [key: string]: unknown;
}

export interface WorkflowRun {
  id: string;
  owner?: string;
  repo?: string;
  issue_number?: number;
  status: string;
  issue?: WorkflowIssue | null;
  result?: Record<string, unknown> | null;
  error?: string | null;
  created_at?: string;
  updated_at?: string;
}
