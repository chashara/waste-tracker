import { getToken, setToken } from "./auth";

const API_URL = (import.meta.env.VITE_API_URL || "http://localhost:8000").replace(/\/$/, "");

function errorMessage(data) {
  const detail = data?.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail) && detail.length > 0) {
    // Validation errors: [{ loc: [...], msg: "..." }]
    return detail.map((d) => d.msg).join(". ");
  }
  return "Something went wrong. Please try again.";
}

function authHeaders() {
  const token = getToken();
  return token ? { Authorization: `Bearer ${token}` } : {};
}

async function request(path, options = {}) {
  const { headers, ...rest } = options;
  let res;
  try {
    res = await fetch(`${API_URL}${path}`, {
      ...rest,
      headers: { "Content-Type": "application/json", ...authHeaders(), ...headers },
    });
  } catch {
    throw new Error("Couldn't reach the server. It may be waking up, so please try again in a moment.");
  }

  if (res.status === 204) return null;

  const data = await res.json().catch(() => null);
  if (!res.ok) {
    // An expired or invalid login: forget it, so the screen asks for the password again
    if (res.status === 401 && getToken()) setToken("");
    throw new Error(errorMessage(data));
  }
  return data;
}

// Turns { a: 1, b: "", c: undefined } into "a=1", skipping empty values
function toQuery(params = {}) {
  return new URLSearchParams(
    Object.entries(params).filter(([, value]) => value !== undefined && value !== null && value !== "")
  ).toString();
}

export const getRestaurants = () => request("/api/restaurants");
export const getIngredients = () => request("/api/ingredients");
export const getReasons = () => request("/api/reasons");
export const createReason = (name) =>
  request("/api/reasons", { method: "POST", body: JSON.stringify({ name }) });

export const deleteReason = (name) => request(`/api/reasons?${toQuery({ name })}`, { method: "DELETE" });

export const createWaste = (payload) =>
  request("/api/waste", { method: "POST", body: JSON.stringify(payload) });

export const deleteWaste = (id) => request(`/api/waste/${id}`, { method: "DELETE" });

export const getWaste = (params) => request(`/api/waste?${toQuery(params)}`);

// Dashboard
export const getSummary = (params) => request(`/api/stats/summary?${toQuery(params)}`);
export const getRestaurantStats = (params) => request(`/api/stats/restaurants?${toQuery(params)}`);
export const getIngredientStats = (params) => request(`/api/stats/ingredients?${toQuery(params)}`);
export const getReasonStats = (params) => request(`/api/stats/reasons?${toQuery(params)}`);
export const getTrend = (params) => request(`/api/stats/trend?${toQuery(params)}`);

// Admin
export async function login(password) {
  const { token } = await request("/api/auth/login", { method: "POST", body: JSON.stringify({ password }) });
  setToken(token);
}

export const logout = () => setToken("");

export const createIngredient = (payload) =>
  request("/api/ingredients", { method: "POST", body: JSON.stringify(payload) });

export const updateIngredient = (id, payload) =>
  request(`/api/ingredients/${id}`, { method: "PATCH", body: JSON.stringify(payload) });

export const deleteIngredient = (id) => request(`/api/ingredients/${id}`, { method: "DELETE" });

// The export needs the login token, so a plain link won't do: fetch the file, then save it

async function downloadFile(path, params, filename) {
  let res;
  try {
    res = await fetch(`${API_URL}${path}?${toQuery(params)}`, { headers: authHeaders() });
  } catch {
    throw new Error("Couldn't reach the server.");
  }
  if (!res.ok) {
    if (res.status === 401 && getToken()) setToken("");
    const data = await res.json().catch(() => null);
    throw new Error(errorMessage(data));
  }
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link); // some browsers ignore a click on a link that isn't in the page
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 10000); // revoking right away can cancel the download
}

export const downloadWasteCsv = (params) => downloadFile("/api/export/waste.csv", params, "waste-export.csv");
export const downloadWastePdf = (params) => downloadFile("/api/export/waste.pdf", params, "waste-report.pdf");

export const deleteAllWaste = () => request("/api/admin/waste?confirm=DELETE", { method: "DELETE" });