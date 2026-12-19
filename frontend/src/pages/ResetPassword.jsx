import { useState } from "react";
import { Link } from "react-router-dom";
import { KeyRound } from "lucide-react";
import { toast } from "sonner";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { api, errMsg } from "@/lib/api";
import { SiteFooter } from "@/components/LegalLinks";

export default function ResetPassword() {
  const [token] = useState(() => {
    const t = new URLSearchParams(window.location.search).get("token") || "";
    window.history.replaceState(null, "", window.location.pathname); // keep the token out of history
    return t;
  });
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [done, setDone] = useState(false);

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    try {
      await api.post("/signtide/password/reset", { token, new_password: password });
      setDone(true);
    } catch (err) {
      toast.error(errMsg(err, "Could not change the password"));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="min-h-screen bg-void grain flex flex-col">
      <main className="relative z-10 flex-1 mx-auto w-full max-w-3xl px-6 sm:px-10 py-24 space-y-8" data-testid="reset-password-page">
        <p className="tactical-label">Your account</p>
        <KeyRound size={28} className="text-gold" />
        <h1 className="font-heading text-4xl sm:text-5xl text-parchment leading-tight" data-testid="reset-password-heading">
          {done ? "Your password is changed" : token ? "Choose a new password" : "This link no longer works"}
        </h1>
        {done && <p className="text-ash text-base leading-relaxed max-w-xl" data-testid="reset-password-done-text">Every device was signed out. Sign in again with the new password.</p>}
        {!done && !token && <p className="text-ash text-base leading-relaxed max-w-xl">Ask for a new one from the sign-in page.</p>}
        {!done && token && (
          <form onSubmit={submit} className="space-y-4 max-w-sm" data-testid="reset-password-form">
            <Input type="password" required minLength={8} autoComplete="new-password" placeholder="New password"
              value={password} onChange={(e) => setPassword(e.target.value)} className="h-11 bg-void/60 border-white/10" data-testid="reset-password-input" />
            <p className="text-xs text-dust" data-testid="reset-password-rule">At least 10 characters with a number and a symbol, or 8 with two numbers and two symbols.</p>
            <Button type="submit" disabled={busy} className="w-full h-11 font-heading tracking-widest" data-testid="reset-password-submit-button">
              {busy ? "Please wait…" : "Change password"}
            </Button>
          </form>
        )}
        <Link to="/login" className="inline-block text-sm text-gold hover:text-parchment transition-colors" data-testid="reset-password-signin-link">Go to sign in →</Link>
      </main>
      <SiteFooter />
    </div>
  );
}
