import { useEffect, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import axios from "axios";
import { Check, Loader2, Ticket } from "lucide-react";
import { API } from "../config";

const ROLES = [
  { id: "archivist", label: "Archivist", desc: "Lore-keeper of the Weft" },
  { id: "catalyst", label: "Catalyst", desc: "Agent of divergence" },
  { id: "weft-walker", label: "Weft-Walker", desc: "Traveler between threads" },
];

const EMAIL_RE = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;

export const Waitlist = () => {
  const [email, setEmail] = useState("");
  const [role, setRole] = useState("weft-walker");
  const [devlogUpdates, setDevlogUpdates] = useState(false);
  const [state, setState] = useState("idle"); // idle | loading | done
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);

  useEffect(() => {
    const saved = sessionStorage.getItem("worldloom_waitlist");
    if (saved) {
      try {
        setResult(JSON.parse(saved));
        setState("done");
      } catch { /* ignore */ }
    }
  }, []);

  const submit = async (e) => {
    e.preventDefault();
    setError("");
    if (!EMAIL_RE.test(email.trim())) {
      setError("Enter a valid email to receive your passcode.");
      return;
    }
    setState("loading");
    try {
      const { data } = await axios.post(`${API}/waitlist`, { email: email.trim(), role, devlog_updates: devlogUpdates });
      setResult(data);
      setState("done");
      sessionStorage.setItem("worldloom_waitlist", JSON.stringify(data));
    } catch (err) {
      setState("idle");
      setError(err?.response?.data?.detail?.[0]?.msg || "The loom is busy — try again in a moment.");
    }
  };

  return (
    <section id="waitlist" className="relative px-6 md:px-16 py-24 md:py-36">
      <div className="pointer-events-none absolute left-1/2 top-1/2 -z-10 h-[70vh] w-[70vh] -translate-x-1/2 -translate-y-1/2 rounded-full bg-gold/[0.07] blur-[140px]" />
      <div className="mx-auto max-w-3xl">
        <motion.div
          initial={{ opacity: 0, y: 32 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true, margin: "-80px" }}
          transition={{ duration: 0.9, ease: [0.16, 1, 0.3, 1] }}
          className="glass-card relative overflow-hidden rounded-3xl p-8 md:p-14 shadow-[0_0_80px_-20px_rgba(245,196,81,0.25)]"
        >
          <div className="absolute -top-32 left-1/2 h-64 w-64 -translate-x-1/2 rounded-full bg-gold/15 blur-[90px]" />

          <p className="relative text-center text-[11px] font-mono uppercase tracking-[0.35em] text-amber-400">
            WorldLoom — Priority Access Terminal
          </p>
          <h2 className="relative mt-5 text-center font-display text-3xl sm:text-4xl font-bold uppercase tracking-tight text-slate-50">
            Claim your <span className="text-gold gold-glow">thread</span>
          </h2>
          <p className="relative mx-auto mt-4 max-w-md text-center text-sm leading-relaxed text-slate-400">
            Join the waitlist and be among the first to step through when the Loom opens.
            Choose the path your thread will take.
          </p>

          <AnimatePresence mode="wait">
            {state === "done" && result ? (
              <motion.div
                key="success"
                data-testid="waitlist-success-card"
                initial={{ opacity: 0, y: 16, scale: 0.98 }}
                animate={{ opacity: 1, y: 0, scale: 1 }}
                transition={{ duration: 0.6, ease: [0.16, 1, 0.3, 1] }}
                className="relative mt-10 rounded-2xl border border-gold/40 bg-black/50 p-8 text-center"
              >
                <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-full border border-gold/50 bg-gold/10">
                  <Check className="h-5 w-5 text-gold" />
                </div>
                <h3 className="mt-4 font-heading text-xl font-semibold text-slate-50">
                  {result.already_registered ? "Your thread is already woven" : "Your thread is woven in"}
                </h3>
                {result.already_registered ? (
                  <p className="mt-3 text-sm leading-relaxed text-slate-400">
                    If this address is already registered, use the Weaver Pass from your original confirmation. If you no longer have it, contact the studio through the press page.
                  </p>
                ) : (
                  <>
                    <p className="mt-2 text-sm text-slate-400">
                      {result.entry.email} — {ROLES.find((r) => r.id === result.entry.role)?.label}
                    </p>
                    <div
                      data-testid="waitlist-passcode-badge"
                      className="mx-auto mt-6 inline-flex items-center gap-3 rounded-full border border-gold/40 bg-gold/5 px-6 py-3"
                    >
                      <Ticket className="h-4 w-4 text-gold" />
                      <span className="font-mono text-sm tracking-[0.25em] text-gold">
                        WEAVER PASS // {result.entry.passcode}
                      </span>
                    </div>
                  </>
                )}
                <p className="mt-4 text-[11px] font-mono tracking-[0.2em] text-slate-600">
                  {result.count} weavers in the loom
                </p>
                <p data-testid="waitlist-email-status" className="mt-2 text-[11px] font-mono tracking-[0.15em] text-slate-500">
                  {result.already_registered
                    ? "— Your original confirmation contains your Weaver Pass —"
                    : result.email_sent
                      ? "— Your Weaver Pass is flying to your inbox —"
                      : "— Confirmation email will follow once the mail loom is lit —"}
                </p>
              </motion.div>
            ) : (
              <motion.form
                key="form"
                onSubmit={submit}
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                exit={{ opacity: 0, y: -12 }}
                className="relative mt-10"
              >
                <div data-testid="waitlist-role-select" className="grid grid-cols-3 gap-2 md:gap-3">
                  {ROLES.map((r) => (
                    <button
                      key={r.id}
                      type="button"
                      data-testid={`waitlist-role-${r.id}`}
                      onClick={() => setRole(r.id)}
                      aria-pressed={role === r.id}
                      className={`rounded-xl border px-3 py-4 text-center transition-colors duration-300 ${
                        role === r.id
                          ? "border-gold/60 bg-gold/10"
                          : "border-slate-700/60 hover:border-gold/30"
                      }`}
                    >
                      <span className={`block text-xs md:text-sm font-heading font-semibold ${role === r.id ? "text-gold" : "text-slate-200"}`}>
                        {r.label}
                      </span>
                      <span className="mt-1 block text-[10px] text-slate-500">{r.desc}</span>
                    </button>
                  ))}
                </div>

                <label className="mt-5 flex items-start gap-3 text-xs leading-relaxed text-slate-400">
                  <input
                    type="checkbox"
                    checked={devlogUpdates}
                    onChange={(e) => setDevlogUpdates(e.target.checked)}
                    className="mt-0.5 accent-amber-400"
                  />
                  <span>Send me occasional WorldLoom development updates and release notes by email. I can unsubscribe at any time.</span>
                </label>
                <div className="mt-5 flex flex-col gap-3 sm:flex-row">
                  <label htmlFor="waitlist-email" className="sr-only">Email address</label>
                  <input
                    id="waitlist-email"
                    type="email"
                    autoComplete="email"
                    required
                    maxLength={254}
                    data-testid="waitlist-email-input"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="you@therealm.com"
                    className="h-13 flex-1 rounded-full border border-slate-700 bg-black/50 px-6 py-3.5 text-sm text-slate-100 placeholder:text-slate-600 outline-none focus:border-gold/60 transition-colors duration-300"
                  />
                  <button
                    type="submit"
                    data-testid="waitlist-submit-btn"
                    disabled={state === "loading"}
                    className="btn-sheen inline-flex items-center justify-center gap-2 rounded-full bg-gold px-8 py-3.5 text-xs font-mono uppercase tracking-[0.2em] font-medium text-[#06070B] hover:bg-gold-hover disabled:opacity-60 transition-colors duration-300"
                  >
                    {state === "loading" ? <Loader2 className="h-4 w-4 animate-spin" /> : "Join the waitlist"}
                  </button>
                </div>
                {error && (
                  <p data-testid="waitlist-error" className="mt-3 text-center text-xs font-mono text-prism-crimson">
                    {error}
                  </p>
                )}
              </motion.form>
            )}
          </AnimatePresence>
        </motion.div>
      </div>
    </section>
  );
};
