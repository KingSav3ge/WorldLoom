import { Link } from "react-router-dom";
import { ScrollText } from "lucide-react";
import { PortraitPanel } from "@/components/PortraitPanel";
import { ShareDialog } from "@/components/ShareDialog";
import { elapsedLabel } from "@/lib/ww";

// Oren's offer, due time and any lapse exactly as the engine's latest inspection records them; nothing is computed here.
const OrenNotes = ({ receipts }) => {
  const last = Math.max(...receipts.map((x) => x.recorded_at ?? -1));
  const lines = receipts.filter((x) => (x.recorded_at ?? -1) === last && /Oren/.test(x.text || ""));
  if (!lines.length) return null;
  return (
    <div data-testid="side-oren"><p className="tactical-label mb-2">Oren · engine inspection</p>
      {lines.map((x, i) => <p key={i} className="text-sm text-ash leading-relaxed mb-2" data-testid={`side-oren-text-${i}`}>{x.text}</p>)}</div>
  );
};

const Row = ({ k, v, testid }) => (v ? <div className="flex justify-between gap-3 text-sm border-b border-line/60 py-1.5"><span className="text-dust">{k}</span><span className="text-parchment text-right" data-testid={testid}>{v}</span></div> : null);

export const SidePanel = ({ cid, meta, view, onPortrait }) => {
  const s = view.settlement;
  const civil = view.campaign_time?.civil;
  const loc = view.character?.current?.location?.value || s?.location;
  return (
    <aside className="space-y-6 lg:sticky lg:top-24" data-testid="play-side-panel">
      <PortraitPanel cid={cid} portraitUrl={meta.portrait_url} onChange={onPortrait} />
      <div>
        <p className="tactical-label mb-2">Character · from the engine</p>
        <Row k="Name" v={view.character?.name} testid="side-character-name" />
        <Row k="Species" v={view.character?.species} />
        <Row k="Place" v={view.scene?.title || loc} testid="side-place" />
        <Row k="Civil checkpoint" v={civil?.date && `${civil.date} (${civil.calendar})`} />
        <Row k="Elapsed" v={s ? elapsedLabel(s.elapsed_seconds) : view.elapsed_time && elapsedLabel(view.elapsed_time.seconds)} testid="side-elapsed" />
      </div>
      {(view.inventory || []).length > 0 && (
        <div data-testid="side-inventory"><p className="tactical-label mb-2">Inventory you can inspect</p>
          {view.inventory.map((it, i) => <Row key={i} k={it.material.replace(/_/g, " ")} v={String(it.quantity)} />)}</div>
      )}
      {s && (
        <div data-testid="side-settlement"><p className="tactical-label mb-2">{s.household_name} · supplies</p>
          {s.inventory ? s.inventory.map((it) => <Row key={it.material} k={it.material} v={`${it.quantity} (${it.available} free)`} />) : <p className="text-xs text-dust">Your stores are elsewhere. Return to inspect them.</p>}
          {s.camp && <Row k="Camp" v={`${s.camp.residents} residents · ${s.camp.shelter_places} shelter places`} />}
          {s.provision && <Row k="Last provision" v={`${s.provision.delivered}/${s.provision.demand} · deficit ${s.provision.deficit} · at ${elapsedLabel(s.provision.at)}`} testid="side-last-provision" />}
          <p className="text-xs text-dust mt-2">People here: {(s.people || []).join(", ")}</p>
        </div>
      )}
      {s?.receipts?.length > 0 && <OrenNotes receipts={s.receipts} />}
      <div className="flex flex-col gap-3">
        <Link to={`/chronicle/${cid}`} className="inline-flex items-center gap-2 text-sm text-ash hover:text-gold" data-testid="play-chronicle-link"><ScrollText size={14} /> Open the Chronicle</Link>
        <ShareDialog pid={cid} title={meta?.name} />
      </div>
    </aside>
  );
};
