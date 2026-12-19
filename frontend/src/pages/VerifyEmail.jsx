import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { MailCheck } from "lucide-react";
import { api } from "@/lib/api";
import { SiteFooter } from "@/components/LegalLinks";

const TEXT = {
  working: ["Confirming your email…", ""],
  done: ["Your email is confirmed", "You can sign in to WorldLoom now."],
  failed: ["This link no longer works", "It may have been used already, or a newer one was sent. Sign in to have a new link sent."],
};

export default function VerifyEmail() {
  const [state, setState] = useState("working");
  const sent = useRef(false);

  useEffect(() => {
    if (sent.current) return; // the link works once
    sent.current = true;
    const token = new URLSearchParams(window.location.search).get("token");
    window.history.replaceState(null, "", window.location.pathname); // keep the token out of history
    if (!token) { setState("failed"); return; }
    api.post("/signtide/email/verify", { token }).then(() => setState("done")).catch(() => setState("failed"));
  }, []);

  const [title, text] = TEXT[state];
  return (
    <div className="min-h-screen bg-void grain flex flex-col">
      <main className="relative z-10 flex-1 mx-auto w-full max-w-3xl px-6 sm:px-10 py-24 space-y-8" data-testid="verify-email-page">
        <p className="tactical-label">Your account</p>
        <MailCheck size={28} className="text-gold" />
        <h1 className="font-heading text-4xl sm:text-5xl text-parchment leading-tight" data-testid="verify-email-heading" data-state={state}>{title}</h1>
        {text && <p className="text-ash text-base leading-relaxed max-w-xl" data-testid="verify-email-text">{text}</p>}
        {state !== "working" && (
          <Link to="/login" className="inline-block text-sm text-gold hover:text-parchment transition-colors" data-testid="verify-email-signin-link">Go to sign in →</Link>
        )}
      </main>
      <SiteFooter />
    </div>
  );
}
