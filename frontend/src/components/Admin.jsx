import { useCallback, useEffect, useState } from "react";
import { motion } from "framer-motion";
import axios from "axios";
import { Download, Loader2, Lock, LogOut, MailCheck, MailX, Users, Inbox } from "lucide-react";
import { API } from "../config";

const TOKEN_KEY = "tdm_admin_token";

export default function Admin() {
  const [token, setToken] = useState(() => sessionStorage.getItem(TOKEN_KEY) || "");
  const [password, setPassword] = useState("");
  const [signups, setSignups] = useState(null);
  const [pressMessages, setPressMessages] = useState(null);
  const [tab, setTab] = useState("waitlist");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const load = useCallback(async (tok) => {
    try {
      const [{ data: signupsData }, { data: pressData }] = await Promise.all([
        axios.get(`${API}/admin/signups`, { headers: { Authorization: `Bearer ${tok}` } }),
        axios.get(`${API}/admin/press`, { headers: { Authorization: `Bearer ${tok}` } }),
      ]);
      setSignups(signupsData.signups);
      setPressMessages(pressData.messages);
      setError("");
    } catch {
      sessionStorage.removeItem(TOKEN_KEY);
      setToken("");
      setSignups(null);
      setPressMessages(null);
    }
  }, []);

  useEffect(() => {
    if (token) load(token);
  }, [token, load]);

  const login = async (e) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const { data } = await axios.post(`${API}/admin/login`, { password });
      sessionStorage.setItem(TOKEN_KEY, data.token);
      setToken(data.token);
    } catch {
      setError("Wrong passcode. The Loom does not open.");
    } finally {
      setLoading(false);
    }
  };

  const logout = async () => {
    const activeToken = token;
    sessionStorage.removeItem(TOKEN_KEY);
    setToken("");
    setSignups(null);
    setPressMessages(null);
    setPassword("");
    if (activeToken) {
      try {
        await axios.post(`${API}/admin/logout`, {}, {
          headers: { Authorization: `Bearer ${activeToken}` },
        });
      } catch {
        // Local logout remains effective if the server session has already expired.
      }
    }
  };

  const exportCsv = async () => {
    const { data } = await axios.get(`${API}/admin/export`, {
      headers: { Authorization: `Bearer ${token}` },
      responseType: "blob",
    });
    const url = URL.createObjectURL(data);
    const a = document.createElement("a");
    a.href = url;
    a.download = "worldloom-waitlist.csv";
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="grain min-h-screen bg-[#06070B] text-slate-100 px-6 md:px-16 py-24">
      <div className="mx-auto max-w-4xl">
        <a href="/" data-testid="admin-back-link" className="text-[11px] font-mono uppercase tracking-[0.25em] text-slate-500 hover:text-gold transition-colors duration-300">
          ← Back to the Loom
        </a>

        {!token ? (
          <motion.form
            onSubmit={login}
            initial={{ opacity: 0, y: 24 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.7, ease: [0.16, 1, 0.3, 1] }}
            className="glass-card mx-auto mt-16 max-w-md rounded-2xl p-10 text-center"
          >
            <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-full border border-gold/40 bg-gold/10">
              <Lock className="h-5 w-5 text-gold" />
            </div>
            <h1 className="mt-5 font-display text-2xl font-bold uppercase tracking-wide text-slate-50">
              Keeper's Gate
            </h1>
            <p className="mt-2 text-sm text-slate-400">Owner access only. Speak the passcode.</p>
            <input
              type="password"
              data-testid="admin-password-input"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Passcode"
              className="mt-6 w-full rounded-full border border-slate-700 bg-black/50 px-6 py-3.5 text-sm text-slate-100 placeholder:text-slate-600 outline-none focus:border-gold/60 transition-colors duration-300"
            />
            {error && <p data-testid="admin-login-error" className="mt-3 text-xs font-mono text-prism-crimson">{error}</p>}
            <button
              type="submit"
              data-testid="admin-login-btn"
              disabled={loading}
              className="btn-sheen mt-5 inline-flex w-full items-center justify-center gap-2 rounded-full bg-gold px-8 py-3.5 text-xs font-mono uppercase tracking-[0.2em] font-medium text-[#06070B] hover:bg-gold-hover disabled:opacity-60 transition-colors duration-300"
            >
              {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : "Enter the vault"}
            </button>
          </motion.form>
        ) : (
          <motion.div initial={{ opacity: 0, y: 24 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.7 }}>
            <div className="mt-10 flex flex-wrap items-center justify-between gap-4">
              <div>
                <h1 className="font-display text-3xl font-bold uppercase tracking-wide text-slate-50">
                  Weaver <span className="text-gold gold-glow">Registry</span>
                </h1>
                <p className="mt-2 flex items-center gap-2 text-sm text-slate-400">
                  <Users className="h-4 w-4 text-gold" />
                  <span data-testid="admin-signup-count">{signups ? signups.length : "…"} weavers in the loom</span>
                  <span className="mx-2 text-slate-700">·</span>
                  <Inbox className="h-4 w-4 text-gold" />
                  <span data-testid="admin-press-count">{pressMessages ? pressMessages.length : "…"} press messages</span>
                </p>
              </div>
              <div className="flex gap-3">
                <button
                  type="button"
                  data-testid="admin-export-btn"
                  onClick={exportCsv}
                  className="btn-sheen inline-flex items-center gap-2 rounded-full border border-gold/50 px-5 py-2.5 text-[11px] font-mono uppercase tracking-[0.2em] text-gold hover:bg-gold/10 transition-colors duration-300"
                >
                  <Download className="h-3.5 w-3.5" /> Export CSV
                </button>
                <button
                  type="button"
                  data-testid="admin-logout-btn"
                  onClick={logout}
                  className="inline-flex items-center gap-2 rounded-full border border-slate-700 px-5 py-2.5 text-[11px] font-mono uppercase tracking-[0.2em] text-slate-400 hover:border-gold/40 hover:text-gold transition-colors duration-300"
                >
                  <LogOut className="h-3.5 w-3.5" /> Leave
                </button>
              </div>
            </div>

            <div className="mt-8 flex gap-2">
              <button
                type="button"
                data-testid="admin-tab-waitlist"
                onClick={() => setTab("waitlist")}
                className={`rounded-full border px-5 py-2 text-[11px] font-mono uppercase tracking-[0.2em] transition-colors duration-300 ${tab === "waitlist" ? "border-gold/60 bg-gold/10 text-gold" : "border-slate-700 text-slate-400 hover:text-slate-200"}`}
              >
                Waitlist
              </button>
              <button
                type="button"
                data-testid="admin-tab-press"
                onClick={() => setTab("press")}
                className={`rounded-full border px-5 py-2 text-[11px] font-mono uppercase tracking-[0.2em] transition-colors duration-300 ${tab === "press" ? "border-gold/60 bg-gold/10 text-gold" : "border-slate-700 text-slate-400 hover:text-slate-200"}`}
              >
                Press
              </button>
            </div>

            {tab === "waitlist" && (
              !signups ? (
                <div className="mt-16 flex justify-center"><Loader2 className="h-6 w-6 animate-spin text-gold" /></div>
              ) : signups.length === 0 ? (
                <p className="mt-16 text-center text-sm text-slate-500">No threads woven yet.</p>
              ) : (
                <div data-testid="admin-signups-table" className="glass-card mt-8 overflow-hidden rounded-2xl">
                  <table className="w-full text-left text-sm">
                    <thead>
                      <tr className="border-b border-amber-400/15 text-[10px] font-mono uppercase tracking-[0.2em] text-slate-500">
                        <th className="px-5 py-4">Email</th>
                        <th className="px-5 py-4">Path</th>
                        <th className="px-5 py-4">Passcode</th>
                        <th className="px-5 py-4">Welcome email</th>
                        <th className="px-5 py-4">Devlog updates</th>
                        <th className="px-5 py-4">Woven at</th>
                      </tr>
                    </thead>
                    <tbody>
                      {signups.map((s) => (
                        <tr key={s.id} data-testid={`admin-row-${s.email}`} className="border-b border-slate-800/50 last:border-0 hover:bg-gold/[0.03] transition-colors duration-200">
                          <td className="px-5 py-3.5 text-slate-200">{s.email}</td>
                          <td className="px-5 py-3.5 capitalize text-slate-400">{s.role.replace("-", " ")}</td>
                          <td className="px-5 py-3.5 font-mono text-xs text-gold">{s.passcode}</td>
                          <td className="px-5 py-3.5">
                            {s.email_sent
                              ? <MailCheck className="h-4 w-4 text-prism-emerald" />
                              : <MailX className="h-4 w-4 text-slate-600" />}
                          </td>
                          <td className="px-5 py-3.5 text-xs">
                            <span className={s.devlog_updates ? "text-prism-emerald" : "text-slate-600"}>
                              {s.devlog_updates ? "Subscribed" : "Not subscribed"}
                            </span>
                          </td>
                          <td className="px-5 py-3.5 font-mono text-xs text-slate-500">
                            {new Date(s.created_at).toLocaleString()}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )
            )}

            {tab === "press" && (
              !pressMessages ? (
                <div className="mt-16 flex justify-center"><Loader2 className="h-6 w-6 animate-spin text-gold" /></div>
              ) : pressMessages.length === 0 ? (
                <p className="mt-16 text-center text-sm text-slate-500">No press messages yet.</p>
              ) : (
                <div data-testid="admin-press-table" className="glass-card mt-8 overflow-hidden rounded-2xl">
                  <table className="w-full text-left text-sm">
                    <thead>
                      <tr className="border-b border-amber-400/15 text-[10px] font-mono uppercase tracking-[0.2em] text-slate-500">
                        <th className="px-5 py-4">Name</th>
                        <th className="px-5 py-4">Outlet</th>
                        <th className="px-5 py-4">Email</th>
                        <th className="px-5 py-4">Message</th>
                        <th className="px-5 py-4">Received</th>
                      </tr>
                    </thead>
                    <tbody>
                      {pressMessages.map((m) => (
                        <tr key={m.id} data-testid={`admin-press-row-${m.id}`} className="border-b border-slate-800/50 last:border-0 hover:bg-gold/[0.03] transition-colors duration-200 align-top">
                          <td className="px-5 py-3.5 text-slate-200">{m.name}</td>
                          <td className="px-5 py-3.5 text-slate-400">{m.outlet || "—"}</td>
                          <td className="px-5 py-3.5 font-mono text-xs text-gold">{m.email}</td>
                          <td className="px-5 py-3.5 max-w-xs text-slate-300">{m.message}</td>
                          <td className="px-5 py-3.5 font-mono text-xs text-slate-500">
                            {new Date(m.created_at).toLocaleString()}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )
            )}
          </motion.div>
        )}
      </div>
    </div>
  );
}
