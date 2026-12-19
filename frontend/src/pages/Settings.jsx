import { useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { Compass, Home, LogOut, MonitorSmartphone } from "lucide-react";
import { Button } from "@/components/ui/button";
import { api, errMsg } from "@/lib/api";
import { useAuth } from "@/context/AuthContext";

const CLIENT = { web: "Web browser", studio: "Studio site", mobile: "Phone app", windows: "Windows app" };
const day = (iso) => (iso ? new Date(iso).toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" }) : "—");

const STATUS = { not_started: "Not started yet", active: "On", skipped: "Skipped", complete: "Completed" };

export default function Settings() {
  const qc = useQueryClient();
  const { signOut } = useAuth();
  const { data: sessions } = useQuery({ queryKey: ["signtide-sessions"], queryFn: () => api.get("/signtide/sessions").then((r) => r.data.sessions) });
  const { data: computers } = useQuery({ queryKey: ["signtide-devices"], queryFn: () => api.get("/devices").then((r) => r.data.devices) });
  const signOutEverywhere = async () => {
    try {
      await api.post("/signtide/signout-everywhere");
      await signOut();
    } catch (e) { toast.error(errMsg(e)); }
  };
  const unlink = async (d) => {
    try {
      await api.delete(`/devices/${d.device_id}`);
      qc.invalidateQueries({ queryKey: ["signtide-devices"] });
      toast.success(`${d.name} is unlinked. It will ask to be linked again the next time it is online.`);
    } catch (e) { toast.error(errMsg(e)); }
  };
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
      <section className="border border-line p-6 space-y-4" data-testid="settings-sessions">
        <h2 className="font-heading text-base md:text-lg text-gold flex items-center gap-2"><LogOut size={16} /> Where you are signed in</h2>
        {sessions?.length ? (
          <ul className="divide-y divide-line text-sm" data-testid="settings-sessions-list">
            {sessions.map((s) => (
              <li key={s.session_id} className="py-2 flex flex-wrap justify-between gap-x-4" data-testid={`settings-session-${s.session_id}`}>
                <span className="text-parchment">{CLIENT[s.client] || s.client}{s.current ? " · this one" : ""}</span>
                <span className="text-xs text-dust">last used {day(s.last_used_at)} · signed in {day(s.created_at)}</span>
              </li>
            ))}
          </ul>
        ) : <p className="text-sm text-ash" data-testid="settings-sessions-empty">{sessions ? "No other sign-ins are recorded." : "…"}</p>}
        <p className="text-xs text-dust">Signing out everywhere also signs you out here. Linked computers stay linked.</p>
        <Button onClick={signOutEverywhere} variant="outline" className="border-line" data-testid="settings-signout-everywhere-button">Sign out everywhere</Button>
      </section>
      <section className="border border-line p-6 space-y-4" data-testid="settings-computers">
        <h2 className="font-heading text-base md:text-lg text-gold flex items-center gap-2"><MonitorSmartphone size={16} /> Linked computers</h2>
        <p className="text-sm text-ash">Computers running the WorldLoom Windows app on this account. A linked computer plays without internet.</p>
        {computers?.length ? (
          <ul className="divide-y divide-line text-sm" data-testid="settings-computers-list">
            {computers.map((d) => (
              <li key={d.device_id} className="py-2 flex flex-wrap items-center justify-between gap-x-4 gap-y-2" data-testid={`settings-computer-${d.device_id}`}>
                <span>
                  <span className="text-parchment">{d.name}</span>
                  <span className="block text-xs text-dust">linked {day(d.linked_at)} · last online {day(d.last_seen_at)}</span>
                </span>
                <Button onClick={() => unlink(d)} variant="outline" size="sm" className="border-line" data-testid={`settings-computer-unlink-${d.device_id}`}>Unlink</Button>
              </li>
            ))}
          </ul>
        ) : <p className="text-sm text-ash" data-testid="settings-computers-empty">{computers ? "No computer is linked yet." : "…"}</p>}
      </section>
    </div>
  );
}
