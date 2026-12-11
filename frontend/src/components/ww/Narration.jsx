import { useEffect, useRef, useState } from "react";
import { toast } from "sonner";
import { Feather, RotateCcw } from "lucide-react";
import { Switch } from "@/components/ui/switch";
import { api, errMsg } from "@/lib/api";

const narrate = (cid, rid) => api.post(`/ww/campaigns/${cid}/results/${rid}/narrate`, {}, { timeout: 150000 });

// Narrates each newly recorded result once; results already on screen are left alone. Play is never blocked.
export const useAutoNarrate = (cid, results, loaded, on, onChange) => {
  const seen = useRef(null);
  useEffect(() => {
    if (!loaded) return;
    const ids = results.map((r) => r.request_id);
    if (seen.current === null) { seen.current = new Set(ids); return; }
    const fresh = results.filter((r) => !seen.current.has(r.request_id) && !r.narration && !r.narration_status);
    ids.forEach((id) => seen.current.add(id));
    if (!on || !fresh.length) return;
    (async () => {
      for (const r of fresh) { try { await narrate(cid, r.request_id); } catch { /* the engine text stays */ } }
      onChange();
    })();
  }, [cid, results, loaded, on, onChange]);
};

export const AutoNarrateToggle = ({ on, setOn }) => (
  <label className="flex items-center gap-3 text-xs text-dust cursor-pointer" data-testid="auto-narrate-toggle-label">
    <Switch checked={on} onCheckedChange={setOn} data-testid="auto-narrate-toggle" />
    <Feather size={13} className={on ? "text-arcane" : ""} /> Narrate new results (AI)
  </label>
);

// The AI narration, or the notice that explains why the engine text alone is shown.
export const NarrationBlock = ({ cid, r, onChange }) => {
  const [busy, setBusy] = useState(false);
  const run = async () => {
    setBusy(true);
    try { await narrate(cid, r.request_id); onChange(); } catch (e) { toast.error(errMsg(e)); } finally { setBusy(false); }
  };
  if (r.narration) {
    return (
      <div className="bg-surface/40 border border-line p-4" data-testid={`feed-narration-${r.request_id}`}>
        <p className="tactical-label !text-arcane mb-1">AI narration · not engine fact</p>
        <p className="font-prose text-lg text-ash whitespace-pre-line">{r.narration}</p>
      </div>
    );
  }
  const label = r.narration_status ? "Try narration again" : "Narrate (AI)";
  return (
    <div className="space-y-2">
      {r.narration_notice && <p className="text-xs text-dust border-l-2 border-arcane/50 pl-3" data-testid={`feed-narration-notice-${r.request_id}`}>{r.narration_notice}</p>}
      <button onClick={run} disabled={busy} data-testid={r.narration_status ? `feed-narrate-retry-${r.request_id}` : `feed-narrate-${r.request_id}`}
        className="inline-flex items-center gap-1.5 text-xs text-dust hover:text-gold disabled:opacity-50 transition-colors">
        {r.narration_status ? <RotateCcw size={12} /> : <Feather size={12} />} {busy ? "Working…" : label}
      </button>
    </div>
  );
};
