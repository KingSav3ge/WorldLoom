import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { ArrowLeft, RotateCw } from "lucide-react";
import { Button } from "@/components/ui/button";
import { api } from "@/lib/api";
import { elapsedLabel } from "@/lib/ww";

// Everyone in GET /ww/campaigns/{cid}/people comes from this player's own engine records; text is shown word for word.
const KIND = { introduction: "Introduction", testimony: "Told you", receipt_line: "Said", receipt_mention: "Mentioned",
  communication: "Said to you", you_said: "You said", household: "Household" };
const nameOf = (p) => p.name || p.id.replace(/[-_]+/g, " ").toLowerCase().replace(/^./, (c) => c.toUpperCase());
const when = (x) => (x.at_start ? "At the start" : x.at_seconds != null ? `At ${elapsedLabel(x.at_seconds)}` : "Time not recorded");

const Tags = ({ p, testid }) => (p.you || p.household ? (
  <span className="flex gap-2 mt-1" data-testid={testid}>
    {p.you && <span className="text-[10px] uppercase tracking-widest border border-gold/60 text-gold px-1.5 py-0.5">You</span>}
    {p.household && <span className="text-[10px] uppercase tracking-widest border border-line text-ash px-1.5 py-0.5">Household</span>}
  </span>
) : null);

const Row = ({ k, v, testid }) => (
  <div className="flex flex-wrap justify-between gap-x-3 text-sm py-1 min-w-0">
    <dt className="text-dust">{k}</dt><dd className="text-parchment text-right break-words min-w-0" data-testid={testid}>{v}</dd>
  </div>
);

const PersonCard = ({ p, onOpen }) => (
  <button type="button" onClick={onOpen} data-testid={`people-person-${p.id}`}
    className="text-left w-full border border-line p-4 bg-tome/40 hover:border-gold/60 transition-colors min-w-0">
    <p className="font-heading text-lg text-parchment" data-testid={`people-person-${p.id}-name`}>{nameOf(p)}</p>
    <Tags p={p} testid={`people-person-${p.id}-tags`} />
    <dl className="mt-2">
      <Row k="First met" v={`${p.first_met.how} · ${when(p.first_met)}`} testid={`people-person-${p.id}-first-met`} />
      <Row k="Lines to you" v={p.line_count} testid={`people-person-${p.id}-lines`} />
      <Row k="Relationship" v={p.relationship} testid={`people-person-${p.id}-relationship`} />
    </dl>
  </button>
);

const PersonDetail = ({ p, onBack }) => (
  <div className="space-y-4" data-testid="people-detail">
    <button type="button" onClick={onBack} className="text-sm text-gold flex items-center gap-1" data-testid="people-back-button"><ArrowLeft size={14} /> All people</button>
    <h3 className="font-heading text-2xl text-parchment" data-testid="people-detail-name">{nameOf(p)}</h3>
    <Tags p={p} testid="people-detail-tags" />
    <dl className="border border-line p-4">
      <Row k="First met" v={`${p.first_met.how} · ${when(p.first_met)}`} testid="people-detail-first-met" />
      <Row k="Lines to you" v={p.line_count} testid="people-detail-lines" />
      <Row k="Relationship" v={p.relationship} testid="people-detail-relationship" />
    </dl>
    <h4 className="tactical-label">Lines and mentions, oldest first</h4>
    <ol className="space-y-3" data-testid="people-detail-entries">
      {p.entries.filter((e) => e.text).map((e, i) => (
        <li key={i} className="border-l-2 border-line pl-4" data-testid={`people-entry-${i}`}>
          <p className="text-xs uppercase tracking-widest text-dust">{KIND[e.kind]} · {when(e)}</p>
          <p className="font-prose text-base text-parchment leading-relaxed whitespace-pre-line" data-testid={`people-entry-${i}-text`}>{e.text}</p>
        </li>
      ))}
      {!p.entries.some((e) => e.text) && <p className="text-sm text-dust" data-testid="people-detail-no-lines">The engine records no lines from this person yet.</p>}
    </ol>
  </div>
);

export const PeopleTab = ({ cid }) => {
  const [open, setOpen] = useState(null);
  const { data, isError, isLoading, refetch, isFetching } = useQuery({ queryKey: ["ww-people", cid], queryFn: () => api.get(`/ww/campaigns/${cid}/people`).then((r) => r.data), retry: false });
  const person = open && data?.people.find((p) => p.id === open);
  return (
    <section className="space-y-5 min-w-0" data-testid="people-tab">
      <p className="text-sm text-ash border-l-2 border-gold/60 pl-3" data-testid="people-note">WorldLoom shows only what your character has seen or been told.</p>
      {isLoading && <p className="tactical-label" data-testid="people-loading">Loading people…</p>}
      {isError && (
        <div className="border border-line p-5 space-y-3" data-testid="people-error">
          <p className="text-crimson text-sm">People couldn&apos;t be loaded. Try again.</p>
          <Button onClick={() => refetch()} disabled={isFetching} variant="outline" className="border-line" data-testid="people-retry-button"><RotateCw size={14} className="mr-2" />Retry</Button>
        </div>
      )}
      {data && !data.people.length && <p className="text-parchment" data-testid="people-empty">You haven&apos;t met anyone yet.</p>}
      {person ? <PersonDetail p={person} onBack={() => setOpen(null)} /> : data?.people.length > 0 && (
        <div className="grid gap-3 sm:grid-cols-2" data-testid="people-list">
          {data.people.map((p) => <PersonCard key={p.id} p={p} onOpen={() => setOpen(p.id)} />)}
        </div>
      )}
    </section>
  );
};
