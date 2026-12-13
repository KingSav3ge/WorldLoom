import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { CheckCircle2, Circle, Compass, X } from "lucide-react";
import { toast } from "sonner";
import { api, errMsg } from "@/lib/api";

export const useGuide = (cid, isRise) => useQuery({
  queryKey: ["ww-guide", cid], enabled: !!isRise, staleTime: Infinity, refetchOnWindowFocus: false,
  queryFn: () => api.get(`/ww/campaigns/${cid}/guide`).then((r) => r.data),
});

const Checklist = ({ steps, nextId }) => (
  <ol className="space-y-2" data-testid="guide-checklist">
    {steps.map((s) => (
      <li key={s.id} className={`flex items-center gap-2 text-sm ${s.done ? "text-dust line-through" : s.id === nextId ? "text-parchment" : "text-ash"}`}
        data-testid={`guide-step-${s.id}`} data-done={s.done ? "true" : "false"}>
        {s.done ? <CheckCircle2 size={15} className="text-gold" /> : <Circle size={15} className={s.id === nextId ? "text-gold" : "text-line"} />}
        {s.label}
      </li>
    ))}
  </ol>
);

const Tip = ({ next }) => (
  <div className="border-l-2 border-gold pl-3 space-y-1" data-testid="guide-tip-card">
    <p className="tactical-label">Next · {next.label}</p>
    <p className="font-prose text-base text-parchment" data-testid="guide-tip-text">{next.tip}</p>
    {!next.highlight && <p className="text-xs text-dust" data-testid="guide-tip-no-action">The engine does not list a matching action right now.</p>}
  </div>
);

// Checklist, tip and Skip beside Play. Steps tick from the engine's committed records (see backend guide.py).
export const GuidePanel = ({ cid, guide }) => {
  const qc = useQueryClient();
  const [closed, setClosed] = useState(false);
  if (!guide?.show || closed) return null;
  const skip = async () => {
    try { await api.post("/ww/guide/skip"); qc.setQueryData(["ww-guide", cid], { show: false }); toast("Guide hidden. Replay it any time in Settings."); }
    catch (e) { toast.error(errMsg(e)); }
  };
  if (guide.complete) return (
    <aside className="bg-tome gold-frame p-5 space-y-3 animate-in fade-in" data-testid="guide-complete">
      <p className="font-heading text-lg text-gold flex items-center gap-2"><CheckCircle2 size={18} /> First day complete</p>
      <Checklist steps={guide.steps} />
      <button onClick={() => { setClosed(true); qc.setQueryData(["ww-guide", cid], { show: false }); }} className="text-xs text-dust hover:text-gold" data-testid="guide-complete-close">Close</button>
    </aside>
  );
  return (
    <aside className="bg-tome gold-frame p-5 space-y-4 animate-in fade-in slide-in-from-right-2" data-testid="guide-panel">
      <div className="flex items-start gap-2">
        <Compass size={16} className="text-gold mt-0.5" />
        <p className="font-heading text-base text-parchment flex-1">Your first day</p>
        <button onClick={skip} className="inline-flex items-center gap-1 text-xs text-dust hover:text-gold transition-colors" data-testid="guide-skip-button"><X size={13} /> Skip</button>
      </div>
      <Checklist steps={guide.steps} nextId={guide.next?.id} />
      {guide.next && <Tip next={guide.next} />}
    </aside>
  );
};
