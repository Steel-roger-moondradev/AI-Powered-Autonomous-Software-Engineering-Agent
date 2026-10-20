import { useState, type FormEvent } from "react";
import {
  Activity,
  ArrowDownRight,
  ArrowRight,
  ArrowUpRight,
  Bot,
  Check,
  ChevronRight,
  CircleHelp,
  Clock3,
  Command,
  FileCode2,
  GitBranch,
  GitPullRequest,
  GitFork,
  History,
  Layers3,
  LoaderCircle,
  Radio,
  ShieldCheck,
  Sparkles,
  Terminal,
  X,
  Zap,
} from "lucide-react";

import { analyzeIssue, getWorkflowRun } from "./api/workflows";
import type {
  IssueWorkflowRequest,
  WorkflowResponse,
  WorkflowRun,
} from "./types/workflow";

type ActivityState = "idle" | "loading" | "success" | "error";

function displayValue(value: unknown): string {
  if (typeof value === "string") return value;
  if (typeof value === "number" || typeof value === "boolean") {
    return String(value);
  }
  if (value == null) return "";
  try {
    return JSON.stringify(value, null, 2);
  } catch {
    return String(value);
  }
}

function App() {
  const [owner, setOwner] = useState("");
  const [repo, setRepo] = useState("");
  const [issueNumber, setIssueNumber] = useState("");
  const [activity, setActivity] = useState<ActivityState>("idle");
  const [response, setResponse] = useState<WorkflowResponse | null>(null);
  const [savedRun, setSavedRun] = useState<WorkflowRun | null>(null);
  const [error, setError] = useState("");
  const [activeTab, setActiveTab] = useState<"overview" | "raw">("overview");

  const runId = response?.run_id ?? savedRun?.id;
  const status = savedRun?.status ?? response?.status ?? "not_started";
  const issue = savedRun?.issue ?? response?.issue;
  const result = savedRun?.result ?? response?.result;

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    const request: IssueWorkflowRequest = {
      owner: owner.trim(),
      repo: repo.trim(),
      issue_number: Number(issueNumber),
    };

    setActivity("loading");
    setError("");
    setResponse(null);
    setSavedRun(null);

    try {
      const data = await analyzeIssue(request);
      setResponse(data);

      if (data.run_id) {
        try {
          const run = await getWorkflowRun(data.run_id);
          setSavedRun(run);
        } catch {
          // The initial workflow response remains usable if a refresh fails.
        }
      }

      setActivity("success");
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "The workflow could not be completed.",
      );
      setActivity("error");
    }
  }

  async function refreshRun() {
    if (!runId) return;

    setError("");
    try {
      const run = await getWorkflowRun(runId);
      setSavedRun(run);
      setActivity("success");
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Could not refresh this run.",
      );
    }
  }

  const statusLabel = status.replaceAll("_", " ");

  return (
    <div className="app-shell min-h-screen text-[#f1f0e9]">
      <div className="mx-auto flex min-h-screen max-w-[1600px]">
        <aside className="hidden w-[236px] shrink-0 flex-col border-r border-[#30332b] px-5 py-6 lg:flex">
          <a href="#" className="mb-12 flex items-center gap-3 no-underline">
            <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#d7ff72] text-[#171a10]">
              <GitPullRequest size={21} strokeWidth={2.4} />
            </span>
            <span>
              <span className="block text-[17px] font-semibold tracking-[-0.06em]">
                patchpilot<span className="text-[#d7ff72]">.</span>
              </span>
              <span className="eyebrow mt-1 block text-[9px]">
                Engineering workspace
              </span>
            </span>
          </a>

          <p className="eyebrow mb-3 px-3">Workspace</p>
          <nav className="space-y-1">
            <a
              href="#investigate"
              className="flex items-center gap-3 rounded-lg border border-[#383c2e] bg-[#24271d] px-3 py-3 text-sm text-[#d7ff72]"
            >
              <Command size={17} />
              Investigate issue
              <span className="ml-auto h-1.5 w-1.5 rounded-full bg-[#d7ff72]" />
            </a>
            <button
              type="button"
              onClick={() =>
                document
                  .getElementById("run-results")
                  ?.scrollIntoView({ behavior: "smooth" })
              }
              className="flex w-full items-center gap-3 rounded-lg px-3 py-3 text-left text-sm text-[#9a9d90] transition hover:bg-[#20221d] hover:text-white"
            >
              <History size={17} />
              Latest run
            </button>
          </nav>

          <div className="mt-10">
            <p className="eyebrow mb-3 px-3">System</p>
            <div className="flex items-center gap-3 px-3 py-3 text-sm text-[#9a9d90]">
              <Activity size={17} />
              Workflow engine
              <span className="ml-auto flex items-center gap-1.5 text-[10px] text-[#d7ff72]">
                <span className="h-1.5 w-1.5 rounded-full bg-[#d7ff72]" />
                READY
              </span>
            </div>
            <div className="flex items-center gap-3 px-3 py-3 text-sm text-[#9a9d90]">
              <ShieldCheck size={17} />
              Sandbox controls
            </div>
          </div>

          <div className="mt-auto rounded-xl border border-[#30332b] bg-[#181a16] p-4">
            <div className="mb-3 flex items-center justify-between">
              <span className="eyebrow">Built for builders</span>
              <Zap size={15} className="text-[#d7ff72]" />
            </div>
            <p className="text-sm leading-6 text-[#b7baad]">
              From a reported bug to a reviewable engineering result.
            </p>
            <div className="mt-4 flex items-center gap-2 border-t border-[#30332b] pt-3 text-xs text-[#73776b]">
              <span className="mono">PATCHPILOT</span>
              <span>·</span>
              <span>Local workspace</span>
            </div>
          </div>
        </aside>

        <main className="min-w-0 flex-1">
          <header className="flex min-h-[72px] items-center justify-between border-b border-[#30332b] px-5 sm:px-8 lg:px-10">
            <div className="flex items-center gap-2 text-sm text-[#9a9d90]">
              <Layers3 size={16} />
              <span>Workspace</span>
              <ChevronRight size={14} />
              <span className="text-[#f1f0e9]">Investigations</span>
            </div>
            <div className="flex items-center gap-3">
              <span className="hidden items-center gap-2 rounded-full border border-[#30332b] px-3 py-1.5 text-xs text-[#9a9d90] sm:flex">
                <span className="h-1.5 w-1.5 rounded-full bg-[#d7ff72]" />
                Local environment
              </span>
              <div className="flex h-9 w-9 items-center justify-center rounded-full border border-[#414438] bg-[#20221d] text-xs font-semibold">
                PP
              </div>
            </div>
          </header>

          <div className="mx-auto max-w-[1160px] px-5 pb-16 pt-10 sm:px-8 sm:pt-14 lg:px-10">
            <div className="mb-9 flex flex-wrap items-end justify-between gap-5">
              <div>
                <div className="eyebrow mb-4 flex items-center gap-2">
                  <span className="h-px w-6 bg-[#d7ff72]" />
                  Autonomous engineering / 001
                </div>
                <h1 className="max-w-[700px] text-4xl font-medium leading-[1.08] tracking-[-0.065em] sm:text-5xl lg:text-[60px]">
                  From issue
                  <br />
                  to <span className="text-[#d7ff72]">fix.</span>
                </h1>
                <p className="mt-5 max-w-xl text-sm leading-7 text-[#9a9d90] sm:text-base">
                  Point PatchPilot at a GitHub issue. Investigate the problem,
                  inspect the workflow output, and review what the agent
                  actually produced.
                </p>
              </div>

              <div className="mb-1 flex items-center gap-2 rounded-full border border-[#30332b] px-3 py-2 text-xs text-[#9a9d90]">
                <Sparkles size={14} className="text-[#d7ff72]" />
                <span>Issue intelligence</span>
              </div>
            </div>

            <div className="mb-7 grid grid-cols-1 gap-3 sm:grid-cols-3">
              <div className="panel flex items-center gap-4 p-4">
                <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-[#292d20] text-[#d7ff72]">
                  <GitFork size={19} />
                </div>
                <div>
                  <p className="eyebrow">Source</p>
                  <p className="mt-1 text-sm font-medium">GitHub issue</p>
                </div>
                <ArrowDownRight className="ml-auto text-[#666b5d]" size={17} />
              </div>
              <div className="panel flex items-center gap-4 p-4">
                <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-[#292d20] text-[#d7ff72]">
                  <Bot size={19} />
                </div>
                <div>
                  <p className="eyebrow">Process</p>
                  <p className="mt-1 text-sm font-medium">Agent workflow</p>
                </div>
                <ArrowRight className="ml-auto text-[#666b5d]" size={17} />
              </div>
              <div className="panel flex items-center gap-4 p-4">
                <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-[#292d20] text-[#d7ff72]">
                  <FileCode2 size={19} />
                </div>
                <div>
                  <p className="eyebrow">Result</p>
                  <p className="mt-1 text-sm font-medium">Reviewable output</p>
                </div>
                <ArrowUpRight className="ml-auto text-[#666b5d]" size={17} />
              </div>
            </div>

            <div className="grid items-start gap-5 xl:grid-cols-[1.15fr_0.85fr]">
              <section id="investigate" className="panel overflow-hidden">
                <div className="flex items-center justify-between border-b border-[#30332b] px-5 py-4 sm:px-6">
                  <div className="flex items-center gap-3">
                    <div className="flex h-8 w-8 items-center justify-center rounded-lg border border-[#414438] text-[#d7ff72]">
                      <GitBranch size={16} />
                    </div>
                    <div>
                      <h2 className="text-sm font-semibold">
                        New investigation
                      </h2>
                      <p className="mt-1 text-xs text-[#85897b]">
                        Connect an issue to the workflow
                      </p>
                    </div>
                  </div>
                  <span className="mono text-[10px] text-[#73776b]">
                    INPUT / 01
                  </span>
                </div>

                <form onSubmit={handleSubmit} className="space-y-5 p-5 sm:p-6">
                  <div>
                    <label
                      htmlFor="owner"
                      className="mb-2 block text-xs font-medium text-[#c4c6bb]"
                    >
                      Repository owner
                    </label>
                    <div className="relative">
                      <GitFork
                        size={16}
                        className="absolute left-3.5 top-1/2 -translate-y-1/2 text-[#73776b]"
                      />
                      <input
                        id="owner"
                        name="owner"
                        className="field pl-10"
                        placeholder="e.g. vercel"
                        value={owner}
                        onChange={(event) => setOwner(event.target.value)}
                        maxLength={100}
                        required
                        autoComplete="off"
                      />
                    </div>
                  </div>

                  <div>
                    <label
                      htmlFor="repo"
                      className="mb-2 block text-xs font-medium text-[#c4c6bb]"
                    >
                      Repository name
                    </label>
                    <div className="relative">
                      <GitBranch
                        size={16}
                        className="absolute left-3.5 top-1/2 -translate-y-1/2 text-[#73776b]"
                      />
                      <input
                        id="repo"
                        name="repo"
                        className="field pl-10"
                        placeholder="e.g. next.js"
                        value={repo}
                        onChange={(event) => setRepo(event.target.value)}
                        maxLength={100}
                        required
                        autoComplete="off"
                      />
                    </div>
                  </div>

                  <div>
                    <label
                      htmlFor="issue-number"
                      className="mb-2 block text-xs font-medium text-[#c4c6bb]"
                    >
                      Issue number
                    </label>
                    <input
                      id="issue-number"
                      name="issue_number"
                      type="number"
                      min={1}
                      step={1}
                      className="field mono"
                      placeholder="42"
                      value={issueNumber}
                      onChange={(event) => setIssueNumber(event.target.value)}
                      required
                    />
                    <p className="mt-2 text-[11px] leading-5 text-[#73776b]">
                      Enter the numeric ID of an issue in the selected public or
                      accessible repository.
                    </p>
                  </div>

                  <button
                    type="submit"
                    disabled={activity === "loading"}
                    className="primary-button w-full"
                  >
                    {activity === "loading" ? (
                      <>
                        <LoaderCircle size={17} className="animate-spin" />
                        Investigating issue…
                      </>
                    ) : (
                      <>
                        <Sparkles size={17} />
                        Investigate issue
                        <ArrowRight size={16} className="ml-auto" />
                      </>
                    )}
                  </button>

                  <p className="flex items-center justify-center gap-2 text-[11px] text-[#73776b]">
                    <ShieldCheck size={13} />
                    Results reflect the connected workflow response
                  </p>
                </form>
              </section>

              <section className="panel overflow-hidden">
                <div className="flex items-center justify-between border-b border-[#30332b] px-5 py-4 sm:px-6">
                  <div>
                    <h2 className="text-sm font-semibold">Execution map</h2>
                    <p className="mt-1 text-xs text-[#85897b]">
                      Workflow stages at a glance
                    </p>
                  </div>
                  <Radio size={17} className="text-[#d7ff72]" />
                </div>

                <div className="p-5 sm:p-6">
                  <div className="mb-6 rounded-xl border border-[#30332b] bg-[#111310] p-4">
                    <div className="mb-3 flex items-center justify-between">
                      <span className="eyebrow">Current run</span>
                      <span className="mono text-[10px] text-[#73776b]">
                        {typeof runId === "string" ? runId.slice(0, 12) : "—"}
                      </span>
                    </div>
                    <div className="flex items-center gap-3">
                      <span
                        className={`flex h-9 w-9 items-center justify-center rounded-lg ${
                          activity === "error"
                            ? "bg-[#3b2220] text-[#ff827e]"
                            : activity === "loading"
                              ? "bg-[#292d20] text-[#d7ff72]"
                              : activity === "success"
                                ? "bg-[#292d20] text-[#d7ff72]"
                                : "bg-[#20221d] text-[#85897b]"
                        }`}
                      >
                        {activity === "error" ? (
                          <X size={18} />
                        ) : activity === "loading" ? (
                          <LoaderCircle size={18} className="animate-spin" />
                        ) : activity === "success" ? (
                          <Check size={18} />
                        ) : (
                          <Clock3 size={18} />
                        )}
                      </span>
                      <div className="min-w-0 flex-1">
                        <p className="text-sm font-medium capitalize">
                          {activity === "loading"
                            ? "Request in progress"
                            : activity === "error"
                              ? "Request failed"
                              : activity === "success"
                                ? statusLabel
                                : "Waiting for an issue"}
                        </p>
                        <p className="mt-1 text-xs text-[#85897b]">
                          {activity === "loading"
                            ? "Waiting for the API response"
                            : activity === "error"
                              ? "See the error details below"
                              : activity === "success"
                                ? "Status reported by the backend"
                                : "Your next run will appear here"}
                        </p>
                      </div>
                    </div>
                  </div>

                  <div className="space-y-0">
                    {[
                      {
                        name: "Issue intake",
                        note: "Retrieve source issue",
                        icon: GitFork,
                      },
                      {
                        name: "Issue analysis",
                        note: "Inspect workflow output",
                        icon: Bot,
                      },
                      {
                        name: "Patch generation",
                        note: "Review available changes",
                        icon: FileCode2,
                      },
                      {
                        name: "Validation & tests",
                        note: "Inspect actual test results",
                        icon: Terminal,
                      },
                    ].map((stage, index) => (
                      <div
                        key={stage.name}
                        className="relative flex gap-3 pb-5 last:pb-0"
                      >
                        {index < 3 && (
                          <span className="absolute left-[15px] top-8 h-[calc(100%-16px)] w-px bg-[#30332b]" />
                        )}
                        <div className="relative z-10 flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border border-[#30332b] bg-[#20221d] text-[#85897b]">
                          <stage.icon size={15} />
                        </div>
                        <div className="min-w-0 flex-1 pt-0.5">
                          <p className="text-xs font-medium">{stage.name}</p>
                          <p className="mt-1 text-[11px] text-[#73776b]">
                            {stage.note}
                          </p>
                        </div>
                        <span className="pt-1 text-[9px] uppercase tracking-wider text-[#73776b]">
                          {activity === "idle" ? "Pending" : "Stage"}
                        </span>
                      </div>
                    ))}
                  </div>

                  <div className="mt-6 border-t border-[#30332b] pt-4">
                    <div className="flex items-start gap-2 text-xs leading-5 text-[#85897b]">
                      <CircleHelp size={15} className="mt-0.5 shrink-0" />
                      <p>
                        The map is a workflow overview, not a live stage
                        tracker. Only backend responses determine the displayed
                        run status.
                      </p>
                    </div>
                  </div>
                </div>
              </section>
            </div>

            {(activity === "error" || activity === "success") && (
              <section id="run-results" className="panel mt-5 overflow-hidden">
                <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#30332b] px-5 py-4 sm:px-6">
                  <div>
                    <div className="eyebrow mb-1">Investigation output</div>
                    <h2 className="text-lg font-medium tracking-tight">
                      {activity === "error"
                        ? "Something needs attention"
                        : "Run details"}
                    </h2>
                  </div>
                  <div className="flex items-center gap-2">
                    {runId && (
                      <button
                        type="button"
                        onClick={refreshRun}
                        className="flex items-center gap-2 rounded-lg border border-[#414438] px-3 py-2 text-xs text-[#c4c6bb] transition hover:bg-[#24271d]"
                      >
                        <Activity size={14} />
                        Refresh saved run
                      </button>
                    )}
                    <span className="rounded-full border border-[#414438] px-3 py-1.5 text-xs capitalize text-[#c4c6bb]">
                      {activity === "error" ? "Error" : statusLabel}
                    </span>
                  </div>
                </div>

                {error && (
                  <div
                    role="alert"
                    className="m-5 flex gap-3 rounded-lg border border-[#633b38] bg-[#2b1b19] p-4 text-sm text-[#ffaaa5] sm:m-6"
                  >
                    <X size={17} className="mt-0.5 shrink-0" />
                    <p className="break-words">{error}</p>
                  </div>
                )}

                {activity === "success" && (
                  <div className="p-5 sm:p-6">
                    <div className="mb-5 flex gap-2 border-b border-[#30332b]">
                      <button
                        type="button"
                        onClick={() => setActiveTab("overview")}
                        className={`border-b-2 px-3 py-3 text-xs ${
                          activeTab === "overview"
                            ? "border-[#d7ff72] text-[#d7ff72]"
                            : "border-transparent text-[#85897b]"
                        }`}
                      >
                        Overview
                      </button>
                      <button
                        type="button"
                        onClick={() => setActiveTab("raw")}
                        className={`border-b-2 px-3 py-3 text-xs ${
                          activeTab === "raw"
                            ? "border-[#d7ff72] text-[#d7ff72]"
                            : "border-transparent text-[#85897b]"
                        }`}
                      >
                        Raw response
                      </button>
                    </div>

                    {activeTab === "overview" ? (
                      <div className="space-y-5">
                        {issue ? (
                          <div>
                            <p className="eyebrow mb-2">Source issue</p>
                            <h3 className="text-base font-medium">
                              {issue.title ??
                                `Issue #${issue.number ?? issueNumber}`}
                            </h3>
                            {issue.html_url && (
                              <a
                                href={issue.html_url}
                                target="_blank"
                                rel="noreferrer"
                                className="mt-2 inline-flex items-center gap-2 text-xs text-[#d7ff72] hover:underline"
                              >
                                Open issue on GitHub <ArrowUpRight size={13} />
                              </a>
                            )}
                            {issue.body && (
                              <p className="mt-3 whitespace-pre-wrap break-words text-sm leading-6 text-[#a9ac9f]">
                                {issue.body}
                              </p>
                            )}
                          </div>
                        ) : (
                          <p className="text-sm text-[#85897b]">
                            The workflow returned no structured issue object.
                          </p>
                        )}

                        {result ? (
                          <div>
                            <p className="eyebrow mb-2">Workflow result</p>
                            <pre className="mono overflow-x-auto whitespace-pre-wrap break-words rounded-lg border border-[#30332b] bg-[#111310] p-4 text-xs leading-6 text-[#c4c6bb]">
                              {displayValue(result)}
                            </pre>
                          </div>
                        ) : (
                          <div className="rounded-lg border border-dashed border-[#414438] p-4">
                            <p className="text-sm text-[#c4c6bb]">
                              No result payload was returned.
                            </p>
                            <p className="mt-1 text-xs leading-5 text-[#85897b]">
                              This may be an intermediate workflow state. A
                              patch or test report will only appear if the
                              backend actually provides one.
                            </p>
                          </div>
                        )}
                      </div>
                    ) : (
                      <pre className="mono overflow-x-auto whitespace-pre-wrap break-words rounded-lg border border-[#30332b] bg-[#111310] p-4 text-xs leading-6 text-[#c4c6bb]">
                        {displayValue(savedRun ?? response)}
                      </pre>
                    )}
                  </div>
                )}
              </section>
            )}

            <footer className="mt-10 flex flex-wrap items-center justify-between gap-3 border-t border-[#30332b] pt-5 text-[11px] text-[#73776b]">
              <span className="mono tracking-wide">
                PATCHPILOT / ENGINEERING SYSTEMS
              </span>
              <span className="flex items-center gap-2">
                <span className="h-1.5 w-1.5 rounded-full bg-[#d7ff72]" />
                Connected through the local API proxy
              </span>
            </footer>
          </div>
        </main>
      </div>
    </div>
  );
}

export default App;
