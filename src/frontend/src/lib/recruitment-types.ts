export type Interview = {
  id: string;
  application_id?: string;
  round: number;
  scheduled_at: string;
  duration_minutes: number;
  location_or_link: string | null;
  interviewers: string[];
  result: "pending" | "pass" | "fail" | "no_show";
  feedback: string | null;
  updated_at: string;
  calendar_revision?: number;
};
export type InterviewListItem = Interview & {
  application_id: string;
  candidate_name: string;
  job_id: string;
  job_title: string;
  owner_id: string;
  owner_name: string;
  scorecard_count: number;
  calendar_meeting_url: string | null;
  has_conflict: boolean;
};
export type InterviewListResponse = {
  items: InterviewListItem[];
  total: number;
  conflict_count: number;
};
export type Offer = {
  id: string;
  salary: number | null;
  start_date: string | null;
  status: "draft" | "sent" | "accepted" | "declined";
  sent_at: string | null;
  notes: string | null;
  updated_at: string;
};
export type Placement = {
  id: string;
  start_date: string;
  fee_amount: number | null;
  guarantee_until: string | null;
  status: "active" | "left_in_guarantee" | "completed";
  updated_at: string;
};
export type PlacementListItem = Placement & {
  application_id: string;
  candidate_name: string;
  job_id: string;
  job_title: string;
  hiring_unit_id: string;
  hiring_unit_name: string;
  owner_id: string;
  owner_name: string;
  offer_salary: number | null;
  guarantee_days_left: number | null;
  guarantee_alert: "expiring" | "expired" | null;
};
export type PlacementSummary = {
  total_count: number;
  active_count: number;
  completed_count: number;
  left_in_guarantee_count: number;
  expiring_soon_count: number;
  total_fee_amount: number;
  known_fee_count: number;
  missing_fee_count: number;
};
export type PlacementListResponse = {
  items: PlacementListItem[];
  total: number;
  summary: PlacementSummary;
};
export type RecruitmentRecords = {
  interviews: Interview[];
  offers: Offer[];
  placement: Placement | null;
};
