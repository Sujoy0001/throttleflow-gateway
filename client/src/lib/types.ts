export type AnalyticsSummary = {
  window_minutes: number;
  total_requests: number;
  avg_rps: number;
  throttled: number;
  errors: number;
  error_rate: number;
  p50_ms: number;
  p95_ms: number;
  p99_ms: number;
};

export type AnalyticsPoint = {
  bucket: string;
  rps: number;
  throttled: number;
  errors: number;
  p95_ms: number;
  p99_ms: number;
};

export type ApiKey = {
  id: string;
  client_name: string;
  key_prefix: string;
  rate_limit_per_minute: number;
  rate_limit_per_hour: number | null;
  is_active: boolean;
  created_at: string;
};

export type CreatedApiKey = ApiKey & {
  api_key: string;
};
