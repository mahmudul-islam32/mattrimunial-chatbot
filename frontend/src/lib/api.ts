const AUTH = process.env.NEXT_PUBLIC_AUTH_URL ?? "http://localhost:8001";
const PROFILE = process.env.NEXT_PUBLIC_PROFILE_URL ?? "http://localhost:8002";
const MATCHING = process.env.NEXT_PUBLIC_MATCHING_URL ?? "http://localhost:8004";

const LOCALE_STORAGE_KEY = "mattrimunial_locale";

export function getLocale(): string {
  if (typeof window === "undefined") return "en";
  const stored = localStorage.getItem(LOCALE_STORAGE_KEY);
  return stored === "bn" ? "bn" : "en";
}

function localeHeaders(): Record<string, string> {
  return { "X-Locale": getLocale() };
}

export function getToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("access_token");
}

export function setToken(token: string) {
  localStorage.setItem("access_token", token);
}

export function clearToken() {
  localStorage.removeItem("access_token");
}

function authHeaders(): HeadersInit {
  const t = getToken();
  const h: Record<string, string> = { ...localeHeaders() };
  if (t) h.Authorization = `Bearer ${t}`;
  return h;
}

export async function registerUser(email: string, password: string) {
  const r = await fetch(`${AUTH}/register`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password }),
  });
  if (!r.ok) throw new Error((await r.text()) || "Registration failed");
  return r.json() as Promise<{ id: number; email: string }>;
}

export async function loginUser(email: string, password: string) {
  const body = new URLSearchParams();
  body.set("username", email);
  body.set("password", password);
  const r = await fetch(`${AUTH}/token`, {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body: body.toString(),
  });
  if (!r.ok) throw new Error("Invalid email or password");
  const data = (await r.json()) as { access_token: string };
  setToken(data.access_token);
  return data;
}

export type AuthMe = {
  id: number;
  email: string;
  is_verified: boolean;
  is_admin: boolean;
};

export async function fetchAuthMe(): Promise<AuthMe> {
  const r = await fetch(`${AUTH}/me`, { headers: authHeaders() });
  if (!r.ok) throw new Error(await r.text());
  return r.json() as Promise<AuthMe>;
}

export type AdminUserRow = {
  id: number;
  email: string;
  is_verified: boolean;
  is_admin: boolean;
  created_at: string | null;
};

export async function adminListUsers(): Promise<AdminUserRow[]> {
  const r = await fetch(`${AUTH}/admin/users`, { headers: authHeaders() });
  if (!r.ok) throw new Error(await r.text());
  return r.json() as Promise<AdminUserRow[]>;
}

export async function adminGetUser(userId: number): Promise<AuthMe> {
  const r = await fetch(`${AUTH}/admin/users/${userId}`, { headers: authHeaders() });
  if (!r.ok) throw new Error(await r.text());
  return r.json() as Promise<AuthMe>;
}

export async function adminSetVerified(userId: number, verified: boolean): Promise<AuthMe> {
  const r = await fetch(`${AUTH}/admin/users/${userId}/verify`, {
    method: "PATCH",
    headers: { ...authHeaders(), "Content-Type": "application/json" },
    body: JSON.stringify({ verified }),
  });
  if (!r.ok) throw new Error(await r.text());
  return r.json() as Promise<AuthMe>;
}

export async function adminDeleteUser(userId: number): Promise<{ deleted: boolean; user_id: number }> {
  const r = await fetch(`${AUTH}/admin/users/${userId}`, {
    method: "DELETE",
    headers: authHeaders(),
  });
  if (!r.ok) throw new Error(await r.text());
  return r.json() as Promise<{ deleted: boolean; user_id: number }>;
}

export async function adminPatchProfileRecord(
  userId: number,
  body: {
    gender?: string | null;
    religion?: string | null;
    district?: string | null;
    education?: string | null;
    occupation?: string | null;
    age_or_dob?: string | null;
    bio_raw_text?: string | null;
    chat_biodata?: Record<string, string> | null;
    reindex_rag?: boolean;
  },
): Promise<AdminProfileRecord> {
  const r = await fetch(`${PROFILE}/admin/users/${userId}/record`, {
    method: "PATCH",
    headers: { ...authHeaders(), "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!r.ok) throw new Error(await r.text());
  return r.json() as Promise<AdminProfileRecord>;
}

export type AdminProfileRecord = {
  user_id: number;
  has_profile: boolean;
  gender: string | null;
  religion: string | null;
  district: string | null;
  education: string | null;
  occupation: string | null;
  age_or_dob: string | null;
  extra: Record<string, unknown>;
  chat_biodata?: Record<string, string> | null;
  chat_biodata_display?: BiodataAnswerDisplay[];
  contact_email?: string | null;
  chat_session_id?: number | null;
  biodata_filename: string | null;
  biodata_stored_name: string | null;
  biodata_mime: string | null;
  bio_raw_text: string;
  updated_at: string | null;
  has_biodata_file: boolean;
  biodata_kind: "pdf" | "txt" | "none";
};

export async function adminGetProfileRecord(userId: number): Promise<AdminProfileRecord> {
  const r = await fetch(`${PROFILE}/admin/users/${userId}/record`, { headers: authHeaders() });
  if (!r.ok) throw new Error(await r.text());
  return r.json() as Promise<AdminProfileRecord>;
}

export async function fetchAdminBiodataBlob(userId: number): Promise<Blob> {
  const r = await fetch(`${PROFILE}/admin/users/${userId}/biodata-file`, { headers: authHeaders() });
  if (r.status === 404) {
    throw new Error("Biodata file not found on server");
  }
  if (!r.ok) throw new Error(await r.text());
  return r.blob();
}

export async function fetchProfileMe() {
  const r = await fetch(`${PROFILE}/profiles/me`, { headers: authHeaders() });
  if (!r.ok) throw new Error(await r.text());
  return r.json() as Promise<{
    profile: Record<string, unknown>;
    bio_preview: string;
    biodata_filename: string | null;
    missing_fields: string[];
    onboarding_step: number;
  }>;
}

export async function uploadBiodata(file: File) {
  const fd = new FormData();
  fd.append("file", file);
  const r = await fetch(`${PROFILE}/biodata/upload`, {
    method: "POST",
    headers: authHeaders(),
    body: fd,
  });
  if (!r.ok) throw new Error(await r.text());
  return r.json() as Promise<{
    missing_fields: string[];
    onboarding_step: number;
    chars_extracted: number;
  }>;
}

export async function submitAnswers(answers: Record<string, string>) {
  const r = await fetch(`${PROFILE}/onboarding/answers`, {
    method: "POST",
    headers: { ...authHeaders(), "Content-Type": "application/json" },
    body: JSON.stringify({ answers }),
  });
  if (!r.ok) throw new Error(await r.text());
  return r.json() as Promise<{ missing_fields: string[]; ready_for_matching: boolean }>;
}

export async function fetchMatches() {
  const r = await fetch(`${MATCHING}/matches`, { headers: authHeaders() });
  if (!r.ok) throw new Error(await r.text());
  return r.json() as Promise<
    Array<{
      user_id: number;
      rag_score: number;
      religion: string | null;
      district: string | null;
      education: string | null;
      occupation: string | null;
      snippet: string;
    }>
  >;
}

const CHAT_TOKEN_LS = "matrimonial_chat_token";
const CHAT_SESSION_LS = "matrimonial_chat_session_id";

export function getChatToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem(CHAT_TOKEN_LS);
}

export function setChatCredentials(token: string, sessionId: number) {
  localStorage.setItem(CHAT_TOKEN_LS, token);
  localStorage.setItem(CHAT_SESSION_LS, String(sessionId));
}

export function clearChatCredentials() {
  localStorage.removeItem(CHAT_TOKEN_LS);
  localStorage.removeItem(CHAT_SESSION_LS);
}

export type MatchHighlight = {
  key: string;
  label: string;
  value: string;
};

export type MatchPersonal = {
  highlights: MatchHighlight[];
  contact_email?: string | null;
};

export type ChatMatchCard = {
  user_id: number;
  rag_score: number;
  religion: string | null;
  district: string | null;
  education: string | null;
  occupation: string | null;
  age_or_dob?: string | null;
  gender?: string | null;
  /** User-uploaded photo URL when set in profile extra_json. */
  avatar_url?: string | null;
  highlights?: MatchHighlight[];
  personal?: MatchPersonal | null;
  viewer_verified?: boolean;
  /** @deprecated Raw biodata snippets are no longer returned. */
  snippet?: string;
};

export type ChatMessage = {
  id: number;
  role: string;
  content: string;
  meta: { type?: string; cards?: ChatMatchCard[] } | null;
  created_at: string;
};

export type ChatSessionCurrent = {
  session_id: number;
  locale: string;
  completed: boolean;
  contact_email: string | null;
  email_user_id: number | null;
  is_verified: boolean;
  save_data_opt_in: boolean | null;
  basic_step: number;
  prereq_step: number;
  question_total: number;
  messages: ChatMessage[];
};

export type EmailUserRow = {
  id: number;
  email: string;
  is_verified: boolean;
  auth_user_id: number | null;
  save_data_opt_in: boolean | null;
  session_count: number;
  answered_count: number;
  question_total: number;
  gender: string | null;
  religion: string | null;
  district: string | null;
  education: string | null;
  occupation: string | null;
  age_or_dob: string | null;
  bio_raw_text: string;
  answers: Record<string, string>;
  created_at: string | null;
  updated_at: string | null;
};

export async function adminListEmailUsers(params?: {
  q?: string;
  verified?: boolean;
}): Promise<EmailUserRow[]> {
  const sp = new URLSearchParams();
  if (params?.q) sp.set("q", params.q);
  if (params?.verified !== undefined) sp.set("verified", String(params.verified));
  const q = sp.toString();
  const r = await fetch(`${PROFILE}/admin/email-users${q ? `?${q}` : ""}`, { headers: authHeaders() });
  if (!r.ok) throw new Error(await r.text());
  return r.json() as Promise<EmailUserRow[]>;
}

export async function adminGetEmailUser(emailUserId: number): Promise<
  EmailUserRow & { answers_display: BiodataAnswerDisplay[] }
> {
  const r = await fetch(`${PROFILE}/admin/email-users/${emailUserId}`, { headers: authHeaders() });
  if (!r.ok) throw new Error(await r.text());
  return r.json() as Promise<EmailUserRow & { answers_display: BiodataAnswerDisplay[] }>;
}

export async function adminSetEmailUserVerified(
  emailUserId: number,
  verified: boolean,
): Promise<EmailUserRow> {
  const r = await fetch(`${PROFILE}/admin/email-users/${emailUserId}/verify`, {
    method: "PATCH",
    headers: { ...authHeaders(), "Content-Type": "application/json" },
    body: JSON.stringify({ verified }),
  });
  if (!r.ok) throw new Error(await r.text());
  return r.json() as Promise<EmailUserRow>;
}

export async function adminPatchEmailUser(
  emailUserId: number,
  body: {
    is_verified?: boolean;
    save_data_opt_in?: boolean | null;
    gender?: string | null;
    religion?: string | null;
    district?: string | null;
    education?: string | null;
    occupation?: string | null;
    age_or_dob?: string | null;
    bio_raw_text?: string | null;
    answers?: Record<string, string>;
    reindex_rag?: boolean;
  },
): Promise<EmailUserRow & { answers_display: BiodataAnswerDisplay[] }> {
  const r = await fetch(`${PROFILE}/admin/email-users/${emailUserId}`, {
    method: "PATCH",
    headers: { ...authHeaders(), "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!r.ok) throw new Error(await r.text());
  return r.json() as Promise<EmailUserRow & { answers_display: BiodataAnswerDisplay[] }>;
}

export async function adminDeleteEmailUser(
  emailUserId: number,
): Promise<{ deleted: boolean; email_user_id: number }> {
  const r = await fetch(`${PROFILE}/admin/email-users/${emailUserId}`, {
    method: "DELETE",
    headers: authHeaders(),
  });
  if (!r.ok) throw new Error(await r.text());
  return r.json() as Promise<{ deleted: boolean; email_user_id: number }>;
}

export type BiodataAnswerDisplay = {
  key: string;
  section: string;
  question: string;
  answer: string;
};

function chatHeaders(chatToken: string): HeadersInit {
  return { ...authHeaders(), "X-Chat-Token": chatToken };
}

/** Anonymous allowed; sends Bearer when logged in to link session to account. */
export async function createChatSession(): Promise<{ session_id: number; chat_token: string; messages: ChatMessage[] }> {
  const r = await fetch(`${PROFILE}/chat/sessions`, {
    method: "POST",
    headers: authHeaders(),
  });
  if (!r.ok) throw new Error(await r.text());
  return r.json() as Promise<{ session_id: number; chat_token: string; messages: ChatMessage[] }>;
}

export async function fetchChatSession(chatToken: string): Promise<ChatSessionCurrent> {
  const r = await fetch(`${PROFILE}/chat/sessions/current`, { headers: chatHeaders(chatToken) });
  if (!r.ok) throw new Error(await r.text());
  return r.json() as Promise<ChatSessionCurrent>;
}

export async function postChatMessage(chatToken: string, content: string): Promise<{ messages: ChatMessage[] }> {
  const r = await fetch(`${PROFILE}/chat/sessions/current/messages`, {
    method: "POST",
    headers: { ...chatHeaders(chatToken), "Content-Type": "application/json" },
    body: JSON.stringify({ content }),
  });
  if (!r.ok) throw new Error(await r.text());
  return r.json() as Promise<{ messages: ChatMessage[] }>;
}

export async function postConnectionRequest(
  chatToken: string,
  targetUserId: number,
  note?: string,
): Promise<{ id: number; status: string; target_user_id: number }> {
  const r = await fetch(`${PROFILE}/chat/connection-requests`, {
    method: "POST",
    headers: { ...chatHeaders(chatToken), "Content-Type": "application/json" },
    body: JSON.stringify({ target_user_id: targetUserId, note: note || null }),
  });
  if (!r.ok) throw new Error(await r.text());
  return r.json() as Promise<{ id: number; status: string; target_user_id: number }>;
}

export type AdminConnectionRequestRow = {
  id: number;
  session_id: number;
  session_user_id: number | null;
  session_answers: Record<string, unknown>;
  target_user_id: number;
  note: string | null;
  status: string;
  admin_note: string | null;
  created_at: string | null;
};

export async function adminListConnectionRequests(status?: string): Promise<AdminConnectionRequestRow[]> {
  const q = status ? `?status=${encodeURIComponent(status)}` : "";
  const r = await fetch(`${PROFILE}/admin/chat/connection-requests${q}`, { headers: authHeaders() });
  if (!r.ok) throw new Error(await r.text());
  return r.json() as Promise<AdminConnectionRequestRow[]>;
}

export async function adminPatchConnectionRequest(
  requestId: number,
  body: { status: string; admin_note?: string | null },
): Promise<{ id: number; status: string; admin_note: string | null }> {
  const r = await fetch(`${PROFILE}/admin/chat/connection-requests/${requestId}`, {
    method: "PATCH",
    headers: { ...authHeaders(), "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!r.ok) throw new Error(await r.text());
  return r.json() as Promise<{ id: number; status: string; admin_note: string | null }>;
}

export async function adminGetChatSession(sessionId: number): Promise<{
  session_id: number;
  user_id: number | null;
  email_user_id: number | null;
  contact_email: string | null;
  save_data_opt_in: boolean | null;
  completed: boolean | null;
  answers: Record<string, unknown>;
  answers_display: BiodataAnswerDisplay[];
  question_total: number;
  profile_chat_biodata: Record<string, string> | null;
  messages: ChatMessage[];
}> {
  const r = await fetch(`${PROFILE}/admin/chat/sessions/${sessionId}/messages`, { headers: authHeaders() });
  if (!r.ok) throw new Error(await r.text());
  return r.json() as Promise<{
    session_id: number;
    user_id: number | null;
    email_user_id: number | null;
    contact_email: string | null;
    save_data_opt_in: boolean | null;
    completed: boolean | null;
    answers: Record<string, unknown>;
    answers_display: BiodataAnswerDisplay[];
    question_total: number;
    profile_chat_biodata: Record<string, string> | null;
    messages: ChatMessage[];
  }>;
}

export type AdminChatSessionRow = {
  session_id: number;
  user_id: number | null;
  contact_email: string | null;
  save_data_opt_in: boolean | null;
  completed: boolean;
  answered_count: number;
  question_total: number;
  intro_name: string | null;
  created_at: string | null;
  updated_at: string | null;
};

export async function adminListChatSessions(params?: {
  q?: string;
  completed?: boolean;
  user_id?: number;
}): Promise<AdminChatSessionRow[]> {
  const sp = new URLSearchParams();
  if (params?.q) sp.set("q", params.q);
  if (params?.completed !== undefined) sp.set("completed", String(params.completed));
  if (params?.user_id !== undefined) sp.set("user_id", String(params.user_id));
  const q = sp.toString();
  const r = await fetch(`${PROFILE}/admin/chat/sessions${q ? `?${q}` : ""}`, { headers: authHeaders() });
  if (!r.ok) throw new Error(await r.text());
  return r.json() as Promise<AdminChatSessionRow[]>;
}

export async function adminPatchChatSession(
  sessionId: number,
  body: {
    contact_email?: string | null;
    user_id?: number | null;
    answers?: Record<string, string>;
    completed?: boolean;
    sync_to_profile?: boolean;
  },
): Promise<AdminChatSessionRow & { synced_user_id?: number | null }> {
  const r = await fetch(`${PROFILE}/admin/chat/sessions/${sessionId}`, {
    method: "PATCH",
    headers: { ...authHeaders(), "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!r.ok) throw new Error(await r.text());
  return r.json() as Promise<AdminChatSessionRow & { synced_user_id?: number | null }>;
}

export async function adminSyncChatSessionToProfile(
  sessionId: number,
  targetUserId?: number,
): Promise<{ synced_user_id: number; session_id: number }> {
  const q = targetUserId !== undefined ? `?target_user_id=${targetUserId}` : "";
  const r = await fetch(`${PROFILE}/admin/chat/sessions/${sessionId}/sync-profile${q}`, {
    method: "POST",
    headers: authHeaders(),
  });
  if (!r.ok) throw new Error(await r.text());
  return r.json() as Promise<{ synced_user_id: number; session_id: number }>;
}

export async function adminDeleteChatSession(sessionId: number): Promise<{ deleted: boolean; session_id: number }> {
  const r = await fetch(`${PROFILE}/admin/chat/sessions/${sessionId}`, {
    method: "DELETE",
    headers: authHeaders(),
  });
  if (!r.ok) throw new Error(await r.text());
  return r.json() as Promise<{ deleted: boolean; session_id: number }>;
}
