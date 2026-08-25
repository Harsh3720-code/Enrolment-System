import axios from "axios";

export const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

const api = axios.create({ baseURL: API_URL });

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("token");
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

export const auth = {
  register: (email, password, full_name) => api.post("/auth/register", { email, password, full_name }),
  login: (email, password) => {
    const form = new URLSearchParams();
    form.set("username", email);
    form.set("password", password);
    return api.post("/auth/login", form, { headers: { "Content-Type": "application/x-www-form-urlencoded" } });
  },
  me: () => api.get("/auth/me"),
};

export const programs = {
  list: () => api.get("/programs"),
  get: (id) => api.get(`/programs/${id}`),
};

export const applications = {
  create: (payload) => api.post("/applications", payload),
  mine: () => api.get("/applications/me"),
  get: (id) => api.get(`/applications/${id}`),
  update: (id, payload) => api.patch(`/applications/${id}`, payload),
  submit: (id) => api.post(`/applications/${id}/submit`),
  uploadDocument: (id, docType, file) => {
    const form = new FormData();
    form.append("doc_type", docType);
    form.append("file", file);
    return api.post(`/applications/${id}/documents`, form, { headers: { "Content-Type": "multipart/form-data" } });
  },
  documents: (id) => api.get(`/applications/${id}/documents`),
  createPayment: (id) => api.post(`/applications/${id}/payments`),
  payments: (id) => api.get(`/applications/${id}/payments`),
  confirmPayment: (paymentId) => api.post(`/payments/${paymentId}/confirm`),
};

export const admin = {
  listApplications: (params) => api.get("/admin/applications", { params }),
  getApplication: (id) => api.get(`/admin/applications/${id}`),
  runAgent: (id) => api.post(`/admin/applications/${id}/run-agent`),
  decide: (id, decision, reason) => api.post(`/admin/applications/${id}/decision`, { decision, reason }),
  stats: () => api.get("/admin/stats"),
  notifications: () => api.get("/admin/notifications"),
  verifyDocument: (docId, status, notes) => api.patch(`/documents/${docId}/verify`, { status, notes }),
};

export const agent = {
  chat: (message, applicationId) => api.post("/agent/chat", { message, application_id: applicationId }),
};

export default api;
