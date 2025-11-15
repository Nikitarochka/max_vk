import { API_BASE, BOT_TOKEN } from "./config";
import type {
  Assignment,
  AssignmentPayload,
  AssignmentStatusPayload,
  ImpactStory,
  PulseResponse,
  Task,
  User,
  UserPayload,
} from "./types";

const headers = {
  "Content-Type": "application/json",
  "X-MAX-BOT-TOKEN": BOT_TOKEN,
};

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      ...headers,
      ...(init?.headers as Record<string, string>),
    },
  });
  if (!response.ok) {
    const message = await response.text();
    throw new Error(message || "api request failed");
  }
  return response.json();
}

export const api = {
  createUser(payload: UserPayload) {
    return request<User>("/users/", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },
  fetchPulse(userId: number) {
    return request<PulseResponse>(`/pulse/${userId}`);
  },
  fetchImpactFeed() {
    return request<{ stories: ImpactStory[] }>("/pulse/impact/feed");
  },
  fetchTasks() {
    return request<Task[]>("/tasks/");
  },
  fetchAssignments(userId: number) {
    return request<Assignment[]>(`/assignments/user/${userId}`);
  },
  createAssignment(payload: AssignmentPayload) {
    return request<Assignment>("/assignments/", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },
  updateAssignment(assignmentId: number, payload: AssignmentStatusPayload) {
    return request<Assignment>(`/assignments/${assignmentId}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  },
};
