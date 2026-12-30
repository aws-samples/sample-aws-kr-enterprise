import { getIdToken, signOut } from "./auth";

const API_BASE = process.env.REACT_APP_API_URL || "/api";

// Authenticated fetch for the REST API. Do not use for S3 presigned URLs.
async function request(path, options = {}) {
  const token = await getIdToken();
  if (!token) { signOut(); throw new Error("로그인이 필요합니다."); }
  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers: { "Content-Type": "application/json", ...(options.headers || {}), Authorization: token },
  });
  if (res.status === 401) { signOut(); throw new Error("세션이 만료되었습니다. 다시 로그인하세요."); }
  const ct = res.headers.get("content-type") || "";
  // CloudFront rewrites API 403/404 to index.html (HTTP 200), so a non-JSON body means the request was rejected.
  if (!ct.includes("json")) throw new Error("요청이 거부되었거나 찾을 수 없습니다 (권한 또는 경로 확인).");
  const body = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(body.error || body.message || res.statusText || `HTTP ${res.status}`);
  return body;
}

export const api = {
  // Workloads
  listWorkloads: () => request("/workloads"),
  getWorkload: (id) => request(`/workloads/${id}`),
  createWorkload: (data) => request("/workloads", { method: "POST", body: JSON.stringify(data) }),
  updateWorkload: (id, data) => request(`/workloads/${id}`, { method: "PUT", body: JSON.stringify(data) }),
  deleteWorkload: (id) => request(`/workloads/${id}`, { method: "DELETE" }),
  getUploadUrl: (id, filename, contentType) =>
    request(`/workloads/${id}/upload-url`, { method: "POST", body: JSON.stringify({ filename, content_type: contentType }) }),
  listDocuments: (id) => request(`/workloads/${id}/documents`),
  deleteDocument: (id, key) => request(`/workloads/${id}/documents`, { method: "DELETE", body: JSON.stringify({ key }) }),
  syncKb: (id) => request(`/workloads/${id}/sync`, { method: "POST" }),

  // Reports
  listReports: () => request("/reports"),
  getReport: (id) => request(`/reports/${id}`),
  deleteReport: (id) => request(`/reports/${id}`, { method: "DELETE" }),
  approveAction: (id, actionId) => request(`/reports/${id}/approve`, { method: "POST", body: JSON.stringify({ action_id: actionId }) }),

  // Status & Chat
  getStatus: () => request("/status"),
  chat: (message, sessionId) => request("/chat", { method: "POST", body: JSON.stringify({ message, session_id: sessionId }) }),
};
