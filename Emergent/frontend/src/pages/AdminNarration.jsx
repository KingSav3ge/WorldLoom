import { useCallback, useEffect, useState } from "react";
import { Navigate } from "react-router-dom";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Switch } from "@/components/ui/switch";
import { api, errMsg } from "@/lib/api";
import { useAuth } from "@/context/AuthContext";
import { SustainedPlayPanel } from "@/components/SustainedPlayPanel";
import { VoiceCastPanel } from "@/components/VoiceCastPanel";
import { EngineUpdatePanel } from "@/components/EngineUpdate";

const Field = ({ label, k, v, set, step = "1" }) => (
  <label className="block space-y-1.5"><span className="tactical-label">{label}</span>
    <Input type="number" min="0" step={step} value={v[k] ?? ""} onChange={(e) => set({ ...v, [k]: e.target.value })} className="bg-tome border-line w-40" data-testid={`narration-${k.replace(/_/g, "-")}-input`} /></label>
);

const Hook = ({ label, k, v, set }) => (
  <label className="flex items-center gap-3 text-sm text-ash"><Switch checked={!!v[k]} onCheckedChange={(x) => set({ ...v, [k]: x })} data-testid={`narration-${k.replace(/_/g, "-")}-switch`} />{label}</label>
);

const Settings = ({ s, setS, save, busy }) => (
  <section className="space-y-5 border border-line p-6" data-testid="narration-settings">
    <h2 className="font-heading text-lg text-gold">Daily budget</h2>
    <div className="flex flex-wrap gap-6">
      <Field label="Free daily cap (narrations)" k="free_daily_cap" v={s} set={setS} />
      <Field label="Narrator Plan daily cap" k="plan_daily_cap" v={s} set={setS} />
      <Field label="Global daily spend limit (USD)" k="daily_spend_limit_usd" v={s} set={setS} step="0.01" />
    </div>
    <h2 className="font-heading text-lg text-gold pt-2">Test hooks · presentation only</h2>
    <div className="space-y-3">
      <Hook label="Force a narration provider failure" k="test_force_provider_failure" v={s} set={setS} />
      <Hook label="Force the daily limit for everyone" k="test_force_limit" v={s} set={setS} />
      <label className="block space-y-1.5"><span className="tactical-label">Replace the narrator's reply with (tests the grounding check)</span>
        <textarea value={s.test_narration_override || ""} onChange={(e) => setS({ ...s, test_narration_override: e.target.value })} rows={2} className="w-full bg-tome border border-line p-2 text-sm text-parchment" data-testid="narration-test-override-input" /></label>
    </div>
    <Button onClick={save} disabled={busy} className="bg-gold text-void hover:bg-parchment" data-testid="narration-settings-save">Save settings</Button>
  </section>
);

const Usage = ({ u }) => (
  <section className="space-y-3 border border-line p-6" data-testid="narration-usage">
    <h2 className="font-heading text-lg text-gold">Today ({u.day})</h2>
    <p className="text-sm text-ash" data-testid="narration-usage-spend">Spend ${u.spend_usd.toFixed(4)} · {u.calls_total} model calls</p>
    <div className="max-h-72 overflow-auto border border-line divide-y divide-line text-xs font-mono">
      {u.calls.map((c) => (
        <div key={c.call_id} className="grid grid-cols-[7rem_6rem_9rem_1fr_5rem_5rem] gap-2 px-3 py-1.5 text-ash" data-testid={`narration-call-${c.call_id}`}>
          <span>{c.created_at.slice(11, 19)}</span><span>{c.purpose}</span><span className="truncate">{c.model}</span>
          <span className="truncate">{c.user_id}</span><span>{c.input_tokens}/{c.output_tokens}</span><span>{c.outcome === "ok" ? `$${c.cost_usd.toFixed(5)}` : c.outcome}</span>
        </div>
      ))}
    </div>
  </section>
);

const Eval = ({ run, start }) => (
  <section className="space-y-3 border border-line p-6" data-testid="narration-eval">
    <h2 className="font-heading text-lg text-gold">Evaluation set (30 recorded results)</h2>
    <Button onClick={start} variant="outline" className="border-line" data-testid="narration-eval-run">Run evaluation</Button>
    {run?.run_id && <p className="text-sm text-ash" data-testid="narration-eval-status">
      {run.status === "running" ? `Running… ${run.done}/${run.total}` : `${run.passed}/${run.total} passed · ${run.pass_rate}% (target ${run.target}%) · $${run.cost_usd}`}</p>}
    {run?.status === "done" && (run.results || []).filter((r) => !r.passed).map((r) => <p key={r.id} className="text-xs text-dust">{r.id}: {r.reasons.join("; ")}</p>)}
  </section>
);

export default function AdminNarration() {
  const { user } = useAuth();
  const [s, setS] = useState(null);
  const [u, setU] = useState(null);
  const [run, setRun] = useState(null);
  const [busy, setBusy] = useState(false);
  const load = useCallback(async () => {
    const [a, b, c] = await Promise.all([api.get("/admin/narration/settings"), api.get("/admin/narration/usage"), api.get("/admin/narration/eval/latest")]);
    setS(a.data); setU(b.data); setRun(c.data);
  }, []);
  useEffect(() => { if (user?.role === "admin") load().catch((e) => toast.error(errMsg(e))); }, [user, load]);
  useEffect(() => {
    if (run?.status !== "running") return undefined;
    const t = setInterval(() => api.get("/admin/narration/eval/latest").then((r) => setRun(r.data)).catch(() => {}), 5000);
    return () => clearInterval(t);
  }, [run?.status]);
  if (user && user.role !== "admin") return <Navigate to="/library" replace />;
  const save = async () => {
    setBusy(true);
    try {
      const body = { ...s, free_daily_cap: Number(s.free_daily_cap), plan_daily_cap: Number(s.plan_daily_cap), daily_spend_limit_usd: Number(s.daily_spend_limit_usd) };
      const { data } = await api.put("/admin/narration/settings", body); setS(data); toast.success("Narration settings saved");
    } catch (e) { toast.error(errMsg(e)); } finally { setBusy(false); }
  };
  const start = async () => {
    try { const { data } = await api.post("/admin/narration/eval"); if (!data.started) toast(data.detail); load(); } catch (e) { toast.error(errMsg(e)); }
  };
  return (
    <div className="mx-auto max-w-5xl px-6 sm:px-10 py-14 space-y-8" data-testid="admin-narration-page">
      <h1 className="font-heading text-4xl sm:text-5xl text-parchment">Narration</h1>
      <p className="text-sm text-dust max-w-2xl">Narration only restyles committed engine results. Limits, failures and the grounding check never block play: players then see the engine text.</p>
      {s && <Settings s={s} setS={setS} save={save} busy={busy} />}
      {u && <Usage u={u} />}
      <Eval run={run} start={start} />
      <VoiceCastPanel />
      <EngineUpdatePanel />
      <SustainedPlayPanel />
    </div>
  );
}
