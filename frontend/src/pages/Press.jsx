import { useState } from "react";
import { motion } from "framer-motion";
import axios from "axios";
import { Download, Loader2, Mail } from "lucide-react";
import { API } from "../config";
import { site } from "../siteConfig";

const FACT_SHEET_URL = "/press-kit/FACT_SHEET.md";
const LOGOS = [
  { name: "Studio badge (SVG, scales to any size)", file: "/press-kit/TIDEMarch-Studios-logo.svg" },
  { name: "Studio badge 2048", file: "/press-kit/TIDEMarch-Studios-logo-2048.png" },
  { name: "Studio badge 512", file: "/press-kit/TIDEMarch-Studios-logo-512.png" },
  { name: "Studio badge 192", file: "/press-kit/TIDEMarch-Studios-logo-192.png" },
  { name: "WorldLoom icon (SVG)", file: "/press-kit/WorldLoom-icon.svg" },
  { name: "WorldLoom icon 2048", file: "/press-kit/WorldLoom-icon-2048.png" },
  { name: "WorldLoom icon 512", file: "/press-kit/WorldLoom-icon-512.png" },
  { name: "Both marks, lettered (JPG)", file: "/press-kit/TIDEMarch-and-WorldLoom.jpg" },
];

export default function Press() {
  const [form, setForm] = useState({ name: "", outlet: "", email: "", message: "" });
  const [state, setState] = useState("idle");
  const [error, setError] = useState("");

  const submit = async (e) => {
    e.preventDefault();
    setError("");
    if (!form.name.trim() || !form.email.trim() || !form.message.trim()) {
      setError("Name, email and message are required.");
      return;
    }
    setState("loading");
    try {
      await axios.post(`${API}/press/contact`, form);
      setState("done");
    } catch (err) {
      setState("idle");
      setError(err?.response?.data?.detail || "Could not send. Try again in a moment.");
    }
  };

  return (
    <div className="grain min-h-screen bg-[#06070B] text-slate-100 px-6 md:px-16 py-24">
      <div className="mx-auto max-w-4xl">
        <a href="/" className="text-[11px] font-mono uppercase tracking-[0.25em] text-slate-500 hover:text-gold transition-colors duration-300">
          ← Back to the Loom
        </a>

        <h1 className="mt-8 font-display text-4xl md:text-5xl font-bold tracking-tight text-slate-50">
          Press
        </h1>
        <p className="mt-4 max-w-2xl text-sm md:text-base leading-relaxed text-slate-400">
          Logos, a fact sheet, screenshots and a way to reach the studio. Everything on this page
          is true of release 4.1.1 Pre-Alpha or of the approved Kickstarter.
        </p>

        {/* Logos */}
        <section className="mt-16" data-testid="press-logos">
          <h2 className="font-heading text-2xl font-semibold text-slate-50">Logos to download</h2>
          <div className="mt-6 grid gap-6 sm:grid-cols-2">
            <div className="glass-card rounded-2xl p-8 text-center">
              <img src="/press-kit/TIDEMarch-Studios-logo-512.png" alt="T!DEMarch Studios badge" className="mx-auto h-36 w-36 object-contain" />
              <p className="mt-4 text-sm text-slate-300">Studio badge</p>
            </div>
            <div className="glass-card rounded-2xl p-8 text-center">
              <img src="/press-kit/WorldLoom-icon-512.png" alt="WorldLoom icon" className="mx-auto h-36 w-36 object-contain" />
              <p className="mt-4 text-sm text-slate-300">WorldLoom icon</p>
            </div>
          </div>
          <div className="mt-4 grid gap-3 sm:grid-cols-2">
            {LOGOS.map((l) => (
              <a key={l.file} href={l.file} download data-testid={`press-download-${l.file.split("/").pop()}`}
                className="glass-card flex items-center justify-between gap-3 rounded-xl px-5 py-3 text-sm text-slate-200 hover:border-gold/40 transition-colors duration-300">
                <span>{l.name}</span>
                <Download className="h-4 w-4 shrink-0 text-gold" />
              </a>
            ))}
          </div>
          <a href={FACT_SHEET_URL} download className="mt-4 inline-flex items-center gap-2 text-sm text-gold hover:underline">
            <Download className="h-4 w-4" /> Download the fact sheet (Markdown)
          </a>
          <p className="mt-4 text-xs leading-relaxed text-slate-500">
            Use the marks as they are. Do not redraw, recolour or stretch them. The studio's name
            is written T!DEMarch Studios — capital T, D, E and M, then small letters.
          </p>
        </section>

        {/* Fact sheet */}
        <section className="mt-16" data-testid="press-fact-sheet">
          <h2 className="font-heading text-2xl font-semibold text-slate-50">Fact sheet</h2>
          <div className="glass-card mt-6 overflow-hidden rounded-2xl">
            <table className="w-full text-left text-sm">
              <tbody>
                {[
                  ["Game", "WorldLoom"],
                  ["Studio", "T!DEMarch Studios"],
                  ["Based in", "Saint John, New Brunswick, Canada"],
                  ["Engine", "The Fulcrum Engine, the studio's own"],
                  ["Kind of game", "A world simulation played as a story, in text"],
                  ["Stage", "Pre-Alpha. Not yet available to the public."],
                  ["Latest release", "4.1.1 Pre-Alpha, 17 December 2026"],
                  ["Being built for", "Windows, web and phone. The Windows app is the furthest along. No installer has been released."],
                  ["Kickstarter", "Launches Wednesday 27 January 2027 and runs 20 days. Goal CA$15,000, all or nothing."],
                ].map(([k, v]) => (
                  <tr key={k} className="border-b border-slate-800/50 last:border-0">
                    <td className="w-40 px-5 py-3 font-mono text-xs uppercase tracking-[0.15em] text-amber-400">{k}</td>
                    <td className="px-5 py-3 text-slate-200">{v}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>

        {/* Screenshots */}
        <section className="mt-16" data-testid="press-screenshots">
          <h2 className="font-heading text-2xl font-semibold text-slate-50">Screenshots</h2>
          <div className="glass-card mt-6 rounded-2xl border-dashed p-10 text-center">
            <p className="text-sm text-slate-400">Real captures of the build will live here.</p>
            <p className="mt-2 text-xs font-mono text-slate-600">Coming from the Kickstarter proof set. No mock-ups and no AI-made pictures shown as the game.</p>
          </div>
        </section>

        {/* Kickstarter */}
        <section className="mt-16" data-testid="press-kickstarter">
          <h2 className="font-heading text-2xl font-semibold text-slate-50">Kickstarter</h2>
          <div className="glass-card mt-6 rounded-2xl p-8 text-center">
            <p className="text-[10px] font-mono uppercase tracking-[0.3em] text-amber-400">Coming soon</p>
            <p className="mt-3 font-heading text-xl font-semibold text-slate-50">Launches Wednesday 27 January 2027</p>
            <p className="mt-2 text-sm text-slate-400">Twenty days, all or nothing, goal CA$15,000.</p>
          </div>
        </section>

        {/* Contact */}
        <section className="mt-16 pb-8" data-testid="press-contact">
          <h2 className="font-heading text-2xl font-semibold text-slate-50">Contact the studio</h2>
          {site.PRESS_CONTACT_MODE === "mailbox" ? (
            <p className="mt-4 text-sm text-slate-300">
              Write to us at <a href="mailto:press@tidemarch.com" className="text-gold hover:underline">press@tidemarch.com</a>.
            </p>
          ) : (
            <div className="glass-card mt-6 rounded-2xl p-8">
              {state === "done" ? (
                <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} className="text-center">
                  <Mail className="mx-auto h-8 w-8 text-gold" />
                  <p className="mt-4 font-heading text-lg font-semibold text-slate-50">Message received</p>
                  <p className="mt-2 text-sm text-slate-400">We read every note and answer as we can. Your address is used only to reply.</p>
                </motion.div>
              ) : (
                <form onSubmit={submit} className="grid gap-4 sm:grid-cols-2">
                  <input
                    data-testid="press-name"
                    value={form.name}
                    onChange={(e) => setForm({ ...form, name: e.target.value })}
                    placeholder="Your name"
                    className="rounded-full border border-slate-700 bg-black/50 px-5 py-3 text-sm text-slate-100 placeholder:text-slate-600 outline-none focus:border-gold/60 transition-colors duration-300"
                  />
                  <input
                    data-testid="press-outlet"
                    value={form.outlet}
                    onChange={(e) => setForm({ ...form, outlet: e.target.value })}
                    placeholder="Outlet (optional)"
                    className="rounded-full border border-slate-700 bg-black/50 px-5 py-3 text-sm text-slate-100 placeholder:text-slate-600 outline-none focus:border-gold/60 transition-colors duration-300"
                  />
                  <input
                    data-testid="press-email"
                    type="email"
                    value={form.email}
                    onChange={(e) => setForm({ ...form, email: e.target.value })}
                    placeholder="Email"
                    className="rounded-full border border-slate-700 bg-black/50 px-5 py-3 text-sm text-slate-100 placeholder:text-slate-600 outline-none focus:border-gold/60 transition-colors duration-300"
                  />
                  <div className="sm:col-span-2">
                    <textarea
                      data-testid="press-message"
                      value={form.message}
                      onChange={(e) => setForm({ ...form, message: e.target.value })}
                      placeholder="Your message"
                      rows={5}
                      className="w-full rounded-2xl border border-slate-700 bg-black/50 px-5 py-3 text-sm text-slate-100 placeholder:text-slate-600 outline-none focus:border-gold/60 transition-colors duration-300"
                    />
                  </div>
                  {error && <p data-testid="press-error" className="sm:col-span-2 text-xs font-mono text-prism-crimson">{error}</p>}
                  <button
                    type="submit"
                    data-testid="press-submit"
                    disabled={state === "loading"}
                    className="btn-sheen sm:col-span-2 inline-flex items-center justify-center gap-2 rounded-full bg-gold px-8 py-3.5 text-xs font-mono uppercase tracking-[0.2em] font-medium text-[#06070B] hover:bg-gold-hover disabled:opacity-60 transition-colors duration-300"
                  >
                    {state === "loading" ? <Loader2 className="h-4 w-4 animate-spin" /> : "Send message"}
                  </button>
                </form>
              )}
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
