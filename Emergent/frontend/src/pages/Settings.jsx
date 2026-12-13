import { useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { Compass, Home } from "lucide-react";
import { Button } from "@/components/ui/button";
import { api, errMsg } from "@/lib/api";

const STATUS = { not_started: "Not started yet", active: "On", skipped: "Skipped", complete: "Completed" };

export default function Settings() {
  const qc = useQueryClient();
  const { data: g } = useQuery({ queryKey: ["guide-state"], queryFn: () => api.get("/ww/guide").then((r) => r.data) });
  const replay = async () => {
    try {
      const { data } = await api.post("/ww/guide/replay");
      qc.setQueryData(["guide-state"], data);
      qc.invalidateQueries({ queryKey: ["ww-guide"] });
      toast.success("The guide will show in the next Rise game you open.");
    } catch (e) { toast.error(errMsg(e)); }
  };
  const replayTour = async () => {
    try {
      const { data } = await api.post("/ww/household-tour/replay");
      qc.setQueryData(["household-tour"], data);
      toast.success("The tour will start the next time you open the Household tab.");
    } catch (e) { toast.error(errMsg(e)); }
  };
  return (
    <div className="mx-auto max-w-3xl px-6 sm:px-10 py-14 space-y-8" data-testid="settings-page">
      <h1 className="font-heading text-4xl sm:text-5xl text-parchment">Settings</h1>
      <section className="border border-line p-6 space-y-4" data-testid="settings-guide">
        <h2 className="font-heading text-base md:text-lg text-gold flex items-center gap-2"><Compass size={16} /> Guided first day in Rise</h2>
        <p className="text-sm text-ash">A checklist and tips for founding your camp, building shelter and getting food.</p>
        <p className="text-xs text-dust" data-testid="settings-guide-status">Status: {STATUS[g?.status] || "…"}{g?.replay ? " · shows in your next Rise game" : ""}</p>
        <Button onClick={replay} variant="outline" className="border-line" data-testid="settings-replay-guide-button">Replay guide</Button>
      </section>
      <section className="border border-line p-6 space-y-4" data-testid="settings-household-tour">
        <h2 className="font-heading text-base md:text-lg text-gold flex items-center gap-2"><Home size={16} /> Household tour</h2>
        <p className="text-sm text-ash">A short walk through needs, the ledger and provisions on the Household tab.</p>
        <Button onClick={replayTour} variant="outline" className="border-line" data-testid="settings-replay-tour-button">Replay tour</Button>
      </section>
    </div>
  );
}
