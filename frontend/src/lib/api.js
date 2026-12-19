import axios from "axios";

export const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;

// S!gnT!de: the session lives in httpOnly cookies, so no token is kept where page scripts can read it.
export const api = axios.create({ baseURL: `${BACKEND_URL}/api`, withCredentials: true });

// Earlier builds kept the token here.
localStorage.removeItem("irgs_token");

let refreshing = null;
const refreshSession = () => {
  if (!refreshing) {
    const call = () => axios.post(`${BACKEND_URL}/api/signtide/token/refresh`, {}, { withCredentials: true });
    // A refresh token works once, so tabs take turns: two tabs sending the same one would end the session.
    refreshing = (navigator.locks ? navigator.locks.request("signtide-refresh", call) : call())
      .finally(() => { refreshing = null; });
  }
  return refreshing;
};

api.interceptors.response.use(null, async (error) => {
  const { config, response } = error;
  const signingIn = /^\/(auth\/(login|register|google)|signtide\/)/.test(config?.url || "");
  if (response?.status !== 401 || !config || config._retried || signingIn) throw error;
  config._retried = true;
  try { await refreshSession(); } catch { throw error; }
  return api(config);
});

export const fileUrl = (path) => (path ? `${BACKEND_URL}${path}` : null);

export const fmtDate = (date, calendar) => {
  if (!date) return "";
  if (calendar === "roman") return `${date.replace(/^0+/, "")} BCE`;
  if (calendar === "eldoria") return `Day ${parseInt(date.split("-").pop(), 10)} of the vigil`;
  const m = date.match(/^(\d{4})-(\d{2})-(\d{2})$/);
  if (!m) return date;
  const months = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
  return `${parseInt(m[3], 10)} ${months[parseInt(m[2], 10) - 1] || ""} ${parseInt(m[1], 10)}`;
};

export const errMsg = (e, fallback = "Something went wrong") => {
  const d = e?.response?.data?.detail;
  if (typeof d === "string") return d;
  if (Array.isArray(d)) return d.map((x) => x.msg).join(", ");
  return fallback;
};
