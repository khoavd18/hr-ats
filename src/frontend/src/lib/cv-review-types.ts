import type { ProfileFile } from "@/lib/profile-types";

export type ReviewReason = "identity" | "privacy" | "unreadable" | "processing";
export type ReviewItem = {
  id: string;
  original_filename: string | null;
  mime_type: string;
  size_bytes: number;
  created_at: string;
  job_id: string | null;
  job_title: string | null;
  source: string;
  reason: ReviewReason;
  status: ProfileFile["status"];
  review_revision: number;
};
export type IdentityCheck = {
  identity_match: {
    id: string;
    full_name: string | null;
    email: string | null;
    phone: string | null;
  } | null;
  identity_blocked: boolean;
};
export type ReviewDetail = ReviewItem &
  IdentityCheck & {
    extracted_text: string | null;
    review_text: string | null;
  };
export type ReviewList = { items: ReviewItem[]; total: number; page: number; page_size: number };
