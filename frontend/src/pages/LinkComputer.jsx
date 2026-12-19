import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { toast } from "sonner";
import { MonitorSmartphone } from "lucide-react";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { api, errMsg } from "@/lib/api";

// Approval page for "Link this computer": the Windows app shows a short code and opens this page.
export default function LinkComputer() {
  const [params] = useSearchParams();
  const [code, setCode] = useState(params.get("code") || "");
  const [found, setFound] = useState(null);
  const [outcome, setOutcome] = useState(null); // "approved" | "refused"
  const [busy, setBusy] = useState(false);

  const look = async (value) => {
    setBusy(true);
    try {
      const { data } = await api.get(`/devices/link/${encodeURIComponent(value.trim())}`);
      setFound(data);
    } catch (e) {
      setFound(null);
      toast.error(errMsg(e, "Could not check that code"));
    } finally {
      setBusy(false);
    }
  };

  useEffect(() => {
    const given = params.get("code");
    if (given) look(given);
  }, [params]);

  const decide = async (approve) => {
    setBusy(true);
    try {
      await api.post(`/devices/link/${approve ? "approve" : "refuse"}`, { user_code: found.user_code });
      setOutcome(approve ? "approved" : "refused");
    } catch (e) {
      toast.error(errMsg(e, "Could not record your answer"));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="mx-auto max-w-3xl px-6 sm:px-10 py-14 space-y-8" data-testid="link-computer-page">
      <h1 className="font-heading text-4xl sm:text-5xl text-parchment flex items-center gap-3"><MonitorSmartphone size={30} className="text-gold" /> Link this computer</h1>
      {outcome ? (
        <section className="border border-line p-6 space-y-3" data-testid="link-computer-outcome" data-outcome={outcome}>
          <h2 className="font-heading text-lg text-gold">{outcome === "approved" ? "Approved" : "Refused"}</h2>
          <p className="text-sm text-ash">
            {outcome === "approved"
              ? `${found.device_name} is being linked to your account. Go back to WorldLoom on that computer; it finishes within a few seconds.`
              : "Nothing was linked."}
          </p>
          <Link to="/settings" className="inline-block text-sm text-gold hover:text-parchment transition-colors" data-testid="link-computer-settings-link">See your linked computers →</Link>
        </section>
      ) : found ? (
        <section className="border border-line p-6 space-y-4" data-testid="link-computer-review">
          <p className="tactical-label">Code {found.user_code}</p>
          <h2 className="font-heading text-2xl text-parchment" data-testid="link-computer-device-name">{found.device_name}</h2>
          {found.app_edition && <p className="text-xs text-dust">WorldLoom {found.app_edition}</p>}
          <p className="text-sm text-ash leading-relaxed">
            Approve only if you pressed “Link this computer” in WorldLoom on that computer just now and the code there matches.
            If someone sent you this code or this page, refuse.
          </p>
          <div className="flex gap-3">
            <Button disabled={busy} onClick={() => decide(true)} className="font-heading tracking-widest" data-testid="link-computer-approve-button">Approve</Button>
            <Button disabled={busy} variant="outline" onClick={() => decide(false)} className="border-line" data-testid="link-computer-refuse-button">Refuse</Button>
          </div>
        </section>
      ) : (
        <form onSubmit={(e) => { e.preventDefault(); look(code); }} className="border border-line p-6 space-y-4" data-testid="link-computer-code-form">
          <p className="text-sm text-ash">Type the code WorldLoom is showing on the computer you want to link.</p>
          <Input required value={code} onChange={(e) => setCode(e.target.value)} placeholder="ABCD-EFGH" autoComplete="off"
            className="h-11 max-w-xs bg-void/60 border-white/10 font-mono tracking-widest uppercase" data-testid="link-computer-code-input" />
          <Button type="submit" disabled={busy} className="font-heading tracking-widest" data-testid="link-computer-code-submit-button">{busy ? "Please wait…" : "Continue"}</Button>
        </form>
      )}
    </div>
  );
}
