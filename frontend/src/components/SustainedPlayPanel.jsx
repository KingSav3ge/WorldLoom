import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { api, errMsg } from "@/lib/api";

const Assertion = ({ name, a }) => (
  <div className="text-sm" data-testid={`journey-assertion-${name}`}>
    <span className={a.passed ? "text-gold" : "text-crimson"}>{a.passed ? "PASS" : "FAIL"}</span> <span className="text-ash">{name.replace(/_/g, " ")}</span>
    {a.failures.slice(0, 3).map((f, i) => (
      <p key={i} className="text-xs text-dust pl-4" data-testid={`journey-failure-${name}-${i}`}>Step {f.step} [{f.game}] {f.action}: {f.detail}. Engine: “{String(f.engine_text).slice(0, 160)}”</p>
    ))}
  </div>
);

// Admin: run the sustained-play journey (engine-listed actions only, deterministic) and show the latest report.
export const SustainedPlayPanel = () => {
  const [data, setData] = useState(null);
  const load = useCallback(() => api.get("/ww/admin/sustained-play/latest").then((r) => setData(r.data)).catch((e) => toast.error(errMsg(e))), []);
  useEffect(() => { load(); }, [load]);
  useEffect(() => {
    if (!data?.running) return undefined;
    const t = setInterval(load, 4000);
    return () => clearInterval(t);
  }, [data?.running, load]);
  const start = async () => {
    try { const { data: d } = await api.post("/ww/admin/sustained-play"); if (!d.started) toast(d.detail); load(); } catch (e) { toast.error(errMsg(e)); }
  };
  const r = data?.report;
  return (
    <section className="space-y-3 border border-line p-6" data-testid="journey-panel">
      <h2 className="font-heading text-lg text-gold">Sustained-play journey</h2>
      <p className="text-xs text-dust">Rise rise-needs-3 for 3 in-game days, a save and reload, then 1415 for 20 turns, all through the engine. Also runs after each engine refresh.</p>
      <Button onClick={start} disabled={data?.running} variant="outline" className="border-line" data-testid="journey-run">{data?.running ? "Running…" : "Run journey"}</Button>
      {r && (
        <div className="space-y-2" data-testid="journey-latest">
          <p className="text-sm text-parchment" data-testid="journey-result">{r.passed ? "Passed" : "Failed"} · engine {r.engine?.edition} · {r.summary.steps} steps · {r.summary.rise_in_game_hours} in-game hours · {r.summary.hyw_turns} 1415 turns · {r.runtime_minutes} min · {r.finished_at?.slice(0, 19).replace("T", " ")} ({r.trigger}{r.tampered ? ", tampered" : ""})</p>
          {Object.entries(r.assertions).map(([k, a]) => <Assertion key={k} name={k} a={a} />)}
          {Object.entries(r.engine_findings || {}).map(([k, f]) => (
            <p key={k} className="text-xs text-arcane" data-testid={`journey-finding-${k}`}>Engine finding · {k} ({f.count}×): step {f.first.step} {f.first.action}: {f.first.detail}</p>
          ))}
          <p className="text-xs text-dust">Report: test_reports/{r.report_file}</p>
        </div>
      )}
    </section>
  );
};
