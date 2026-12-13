import { useEffect, useRef, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { Download, RefreshCw } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Switch } from "@/components/ui/switch";
import { api, errMsg } from "@/lib/api";

// Admin only: the daily read of main's VERSION.json (GitHub connection, read-only) and the safe "Update now".
const KEY = ["engine-update"];
export const useEngineUpdate = (enabled) => useQuery({
  queryKey: KEY, enabled, queryFn: () => api.get("/ww/admin/engine-update").then((r) => r.data),
  refetchInterval: (q) => (q.state.data?.updating ? 3000 : 60000),
});

const resultText = (u) => (u?.status === "succeeded" ? `Now running WorldLoom ${u.to_edition}`
  : u?.status === "failed" ? `Update failed; still running WorldLoom ${u.from_edition}.` : null);

const useUpdateNow = () => {
  const qc = useQueryClient();
  const [sending, setSending] = useState(false);
  const run = async () => {
    if (sending) return;
    setSending(true);
    const previous = qc.getQueryData(KEY);
    qc.setQueryData(KEY, (d) => d && { ...d, updating: true, update: { ...d.update, status: "running", finished_at: null, reason: null } });
    try {
      const { data } = await api.post("/ww/admin/engine-update/update");
      qc.setQueryData(KEY, data);  // the new attempt's own state at once, not the previous result
      if (data.started) qc.invalidateQueries({ queryKey: KEY });
      if (!data.started) toast(data.detail);
    } catch (e) { qc.setQueryData(KEY, previous); toast.error(errMsg(e)); } finally { setSending(false); }
  };
  return { run, sending };
};

const UpdateButton = ({ d, testid }) => {
  const { run, sending } = useUpdateNow();
  const busy = sending || d.updating;
  return (
    <Button onClick={run} disabled={busy} className="bg-gold text-void hover:bg-parchment" data-testid={testid}>
      <Download size={14} className="mr-2" />{busy ? "Updating…" : "Update now"}
    </Button>
  );
};

const UpdateResult = ({ u, testid }) => (resultText(u) ? (
  <p className={`text-sm ${u.status === "succeeded" ? "text-gold" : "text-crimson"}`} data-testid={testid}>
    {resultText(u)}{u.status === "failed" && u.reason ? ` Reason: ${u.reason}` : ""}
  </p>
) : null);

export const EngineUpdateBanner = ({ isAdmin }) => {
  const { data: d } = useEngineUpdate(isAdmin);
  const [seen, setSeen] = useState(null);
  const wasUpdating = useRef(false);
  useEffect(() => {
    if (!d) return;
    if (wasUpdating.current && !d.updating) setSeen(d.update);
    wasUpdating.current = d.updating;
  }, [d]);
  if (!isAdmin || !d || (!d.banner?.show && !d.updating && !seen)) return null;
  return (
    <div className="relative z-20 border-b border-gold/50 bg-tome" data-testid="engine-update-banner">
      <div className="mx-auto max-w-7xl px-6 sm:px-10 py-3 flex flex-wrap items-center gap-x-4 gap-y-2">
        {(d.banner?.show || d.updating) && <p className="text-sm text-parchment" data-testid="engine-update-banner-text">{d.banner?.text || `Updating WorldLoom (running ${d.running_edition})`}</p>}
        {(d.banner?.show || d.updating) && <UpdateButton d={d} testid="engine-update-banner-button" />}
        {!d.updating && seen && <UpdateResult u={seen} testid="engine-update-banner-result" />}
        {!d.updating && seen && <button type="button" className="ml-auto text-xs text-dust hover:text-parchment" onClick={() => setSeen(null)} data-testid="engine-update-banner-dismiss">Dismiss</button>}
      </div>
    </div>
  );
};

const CHECK = { up_to_date: "Up to date", update_available: "Update available", failed: "Check failed" };

const Hooks = ({ hooks, onSave }) => {
  const [h, setH] = useState({ fake_main_edition: hooks.fake_main_edition || "", force_fail: !!hooks.force_fail, fake_expired: !!hooks.fake_expired });
  return (
    <div className="space-y-3 border-t border-line pt-4" data-testid="engine-update-hooks">
      <h3 className="tactical-label">Test hooks · admin only</h3>
      <label className="block space-y-1.5"><span className="text-sm text-ash">Pretend main is this edition (empty = off)</span>
        <Input value={h.fake_main_edition} onChange={(e) => setH({ ...h, fake_main_edition: e.target.value })} placeholder="e.g. 3.5.9.10" className="bg-tome border-line w-48" data-testid="engine-update-hook-fake-edition-input" /></label>
      <label className="flex items-center gap-3 text-sm text-ash"><Switch checked={h.force_fail} onCheckedChange={(x) => setH({ ...h, force_fail: x })} data-testid="engine-update-hook-force-fail-switch" />Force the update to fail</label>
      <label className="flex items-center gap-3 text-sm text-ash"><Switch checked={h.fake_expired} onCheckedChange={(x) => setH({ ...h, fake_expired: x })} data-testid="engine-update-hook-expired-switch" />Make the GitHub connection look expired</label>
      <Button onClick={() => onSave(h)} variant="outline" className="border-line" data-testid="engine-update-hooks-save">Save hooks</Button>
    </div>
  );
};

export const EngineUpdatePanel = () => {
  const qc = useQueryClient();
  const { data: d } = useEngineUpdate(true);
  const [checking, setChecking] = useState(false);
  const checkNow = async () => {
    setChecking(true);
    try { qc.setQueryData(KEY, (await api.post("/ww/admin/engine-update/check")).data); } catch (e) { toast.error(errMsg(e)); } finally { setChecking(false); }
  };
  const saveHooks = async (h) => {
    try { qc.setQueryData(KEY, (await api.put("/ww/admin/engine-update/hooks", h)).data); toast.success("Test hooks saved"); } catch (e) { toast.error(errMsg(e)); }
  };
  if (!d) return null;
  const c = d.check;
  return (
    <section className="space-y-4 border border-line p-6" data-testid="engine-update-panel">
      <h2 className="font-heading text-lg text-gold">Engine updates</h2>
      <p className="text-xs text-dust">Once a day the app reads main&apos;s VERSION.json on KingSav3ge/WorldLoom through the GitHub connection (read-only). Update now runs the safe refresh: trial start, same-campaign check, swap; the running engine stays on any failure.</p>
      <dl className="text-sm space-y-1">
        <div className="flex gap-3"><dt className="text-dust w-36">Running</dt><dd className="text-parchment" data-testid="engine-update-running">WorldLoom {d.running_edition}</dd></div>
        <div className="flex gap-3"><dt className="text-dust w-36">Last check</dt><dd className="text-parchment" data-testid="engine-update-last-check">{c ? `${c.checked_at.slice(0, 19).replace("T", " ")} UTC · ${c.trigger}` : "Not checked yet"}</dd></div>
        <div className="flex gap-3"><dt className="text-dust w-36">Result</dt><dd className={c?.status === "failed" ? "text-crimson" : "text-parchment"} data-testid="engine-update-check-status">
          {c ? `${CHECK[c.status]}${c.main_edition ? ` · main is WorldLoom ${c.main_edition}` : ""}${c.reason ? ` · ${c.reason}` : ""}` : "—"}</dd></div>
      </dl>
      <div className="flex flex-wrap gap-3 items-center">
        <Button onClick={checkNow} disabled={checking} variant="outline" className="border-line" data-testid="engine-update-check-button"><RefreshCw size={14} className="mr-2" />{checking ? "Checking…" : "Check now"}</Button>
        {(d.banner?.show || d.updating) && <UpdateButton d={d} testid="engine-update-panel-button" />}
      </div>
      {!d.updating && d.update?.finished_at && (
        <div className="space-y-1" data-testid="engine-update-last-update">
          <p className="text-xs text-dust">Last update · {d.update.finished_at.slice(0, 19).replace("T", " ")} UTC</p>
          <UpdateResult u={d.update} testid="engine-update-last-result" />
        </div>
      )}
      <Hooks key={JSON.stringify(d.hooks)} hooks={d.hooks} onSave={saveHooks} />
    </section>
  );
};
