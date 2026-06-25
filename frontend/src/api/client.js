import axios from "axios";

// Same-origin in dev (via Vite proxy) and in prod (Django serves the SPA),
// so a relative baseURL is all we need.
const client = axios.create({
  baseURL: "/api",
  withCredentials: true,
  xsrfCookieName: "csrftoken",
  xsrfHeaderName: "X-CSRFToken",
});

// Ensure the CSRF cookie exists before any unsafe request.
export async function ensureCsrf() {
  await client.get("/auth/csrf/");
}

export const api = {
  getConfig: () => client.get("/config/").then((r) => r.data),

  // auth
  me: () => client.get("/auth/me/").then((r) => r.data),
  login: (username, password) =>
    client.post("/auth/login/", { username, password }).then((r) => r.data),
  logout: () => client.post("/auth/logout/").then((r) => r.data),

  // products
  listProducts: () => client.get("/products/").then((r) => r.data),
  createProduct: (data) => client.post("/products/", data).then((r) => r.data),
  updateProduct: (id, data) =>
    client.put(`/products/${id}/`, data).then((r) => r.data),
  deleteProduct: (id) => client.delete(`/products/${id}/`),

  // chat
  listConversations: () =>
    client.get("/conversations/").then((r) => r.data),
  listMessages: (room) =>
    client.get(`/conversations/${encodeURIComponent(room)}/messages/`).then((r) => r.data),

  // uploads (used by the chat widget)
  upload: (file) => {
    const form = new FormData();
    form.append("file", file);
    return client.post("/uploads/", form).then((r) => r.data);
  },
};

export default client;