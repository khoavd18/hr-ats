export type AiTaskKind = "parse_cv" | "score_cv" | "report_narrative";
export type ConnectionTarget = "smtp" | "imap" | "zalo";
export type ConnectionCheckStatus = "ok" | "disabled" | "error";

export type ConnectionCheckResult = {
  target: ConnectionTarget;
  status: ConnectionCheckStatus;
  code: string;
  auth_mode: string;
  duration_ms: number;
  checked_at: string;
};

export type OperationsStatus = {
  window_days: number;
  generated_at: string;
  pricing_configured: boolean;
  queues: {
    available: boolean;
    ai: number | null;
    email: number | null;
    default: number | null;
  };
  cv_pipeline: {
    pending: number;
    running: number;
    needs_review: number;
    done_in_window: number;
    failed_in_window: number;
    failure_rate: number | null;
  };
  email_pipeline: {
    queued: number;
    sent_in_window: number;
    failed_in_window: number;
  };
  webhooks: {
    pending: number;
    delivered_in_window: number;
    failed_in_window: number;
  };
  ai_summary: {
    total_calls: number;
    ok_calls: number;
    failed_calls: number;
    total_input_tokens: number;
    total_output_tokens: number;
    avg_duration_ms: number | null;
    estimated_cost_usd: number | null;
  };
  ai_by_model: {
    task: AiTaskKind;
    provider: string;
    model: string;
    calls: number;
    failed_calls: number;
    input_tokens: number;
    output_tokens: number;
    avg_duration_ms: number | null;
    estimated_cost_usd: number | null;
  }[];
  ai_by_job: {
    job_id: string;
    job_title: string;
    calls: number;
    input_tokens: number;
    output_tokens: number;
    estimated_cost_usd: number | null;
  }[];
};
