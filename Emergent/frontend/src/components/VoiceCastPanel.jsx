import { useEffect, useState } from "react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Switch } from "@/components/ui/switch";
import { api, errMsg } from "@/lib/api";

const ROLES = [["elin", "Elin"], ["oren", "Oren"], ["narrator", "Narrator (narration and engine results)"], ["default", "Everyone else"]];

// Admin: the fixed OpenAI voice for each engine-attributed speaker, plus a test hook that makes TTS fail.
export const VoiceCastPanel = () => {
  const [c, setC] = useState(null);
  useEffect(() => { api.get("/voice/cast").then((r) => setC(r.data)).catch((e) => toast.error(errMsg(e))); }, []);
  if (!c) return null;
  const save = async () => {
    try { const { data } = await api.put("/admin/voice/cast", { ...c.cast, force_tts_failure: !!c.force_tts_failure }); setC(data); toast.success("Voices saved"); }
    catch (e) { toast.error(errMsg(e)); }
  };
  return (
    <section className="space-y-5 border border-line p-6" data-testid="voice-cast-panel">
      <h2 className="font-heading text-lg text-gold">Voices</h2>
      <p className="text-xs text-dust">The speaker comes only from the engine's attribution. Lines without one use the narrator.</p>
      <div className="flex flex-wrap gap-6">
        {ROLES.map(([k, label]) => (
          <label key={k} className="block space-y-1.5"><span className="tactical-label">{label}</span>
            <select value={c.cast[k]} onChange={(e) => setC({ ...c, cast: { ...c.cast, [k]: e.target.value } })}
              className="h-10 bg-tome border border-line px-2 text-sm text-parchment block" data-testid={`voice-cast-${k}-select`}>
              {c.voices.map((v) => <option key={v} value={v}>{v}</option>)}
            </select></label>
        ))}
      </div>
      <label className="flex items-center gap-3 text-sm text-ash"><Switch checked={!!c.force_tts_failure} onCheckedChange={(x) => setC({ ...c, force_tts_failure: x })} data-testid="voice-force-failure-switch" />Test hook: make every read-aloud fail</label>
      <Button onClick={save} className="bg-gold text-void hover:bg-parchment" data-testid="voice-cast-save">Save voices</Button>
    </section>
  );
};
