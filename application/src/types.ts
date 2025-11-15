export type UserPayload = {
  max_user_id: string;
  display_name: string;
  city: string;
  availability_minutes: number;
  preferred_modes: string[];
  focus_tags: string[];
  motivation?: string;
};

export type User = UserPayload & {
  id: number;
  created_at: string;
};

export type Task = {
  id: string;
  title: string;
  summary: string;
  description: string;
  category: string;
  mode: string;
  duration_minutes: number;
  impact_score: number;
  fund_name: string;
  fund_url: string;
  trust_level: string;
  location_city: string;
  location_lat?: number;
  location_lon?: number;
  tags: string[];
  proof_type: string;
  capacity_total: number;
  capacity_progress: number;
  story_snippet: string;
  is_remote: boolean;
};

export type PulseTask = {
  task: Task;
  affinity_score: number;
  reason: string;
};

export type PulseSummary = {
  actions_due_this_week: number;
  minutes_commitment: number;
  potential_points: number;
};

export type PulseResponse = {
  user: User;
  recommended: PulseTask[];
  quick_actions: string[];
  summary: PulseSummary;
};

export type ImpactStory = {
  title: string;
  excerpt: string;
  fund_name: string;
  media_url?: string;
};

export type AssignmentPayload = {
  user_id: number;
  task_id: string;
};

export type AssignmentStatusPayload = {
  status: string;
  proof_url?: string | null;
  impact_note?: string | null;
};

export type Assignment = AssignmentPayload & {
  id: number;
  status: string;
  proof_url?: string | null;
  impact_note?: string | null;
  created_at: string;
};
