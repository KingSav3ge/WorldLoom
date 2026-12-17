import { useState } from "react";
import { useSearchParams } from "react-router-dom";
import axios from "axios";
import { API } from "../config";

export default function Unsubscribe() {
  const [params] = useSearchParams();
  const token = params.get("token") || "";
  const [status, setStatus] = useState("ready");
  const [message, setMessage] = useState("");

  const unsubscribe = async () => {
    if (!token || status === "loading") return;
    setStatus("loading");
    try {
      const { data } = await axios.post(`${API}/devlog/unsubscribe`, { token });
      setMessage(data.message);
      setStatus("done");
    } catch (error) {
      setMessage(error?.response?.data?.detail || "This unsubscribe link is invalid or has already been used.");
      setStatus("error");
    }
  };

  return (
    <main className="grain flex min-h-screen items-center justify-center bg-[#06070B] px-6 text-slate-100">
      <section className="glass-card w-full max-w-xl rounded-3xl border border-gold/20 p-8 text-center md:p-12">
        <p className="font-mono text-xs uppercase tracking-[0.3em] text-amber-400">T!DEMarch Studios</p>
        <h1 className="mt-5 font-display text-2xl font-bold uppercase">Devlog email preferences</h1>
        {status === "ready" ? (
          <>
            <p className="mt-4 text-sm leading-relaxed text-slate-400">Confirm that you want to stop receiving WorldLoom development updates and release notes by email.</p>
            <button type="button" onClick={unsubscribe} disabled={!token} className="mt-8 rounded-full bg-gold px-8 py-3 text-xs font-mono uppercase tracking-widest text-[#06070B] disabled:opacity-50">Unsubscribe</button>
          </>
        ) : (
          <p role="status" className="mt-6 text-sm leading-relaxed text-slate-300">{status === "loading" ? "Updating your email preferences…" : message}</p>
        )}
        {status === "error" && <p className="mt-4 text-xs text-slate-500">If you have already unsubscribed, no further action is needed.</p>}
        <a href="/" className="mt-8 inline-block text-xs text-gold underline underline-offset-4">Return to the studio</a>
      </section>
    </main>
  );
}
