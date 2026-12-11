import { elapsedLabel } from "@/lib/ww";

// Every value here is a field of the engine's view or a line of engine text, shown as given (REQ-100).
const COMING = "Coming with the next engine update";
// Selects (does not interpret) receipts that state needs or debts; the text is shown word for word.
const NEEDS_TEXT = /work minutes since rest|You owe |still owe|suspended until/;

const Section = ({ title, testid, children }) => (
  <section className="border border-line p-4 sm:p-5 space-y-3 min-w-0" data-testid={testid}>
    <h3 className="tactical-label">{title}</h3>
    {children}
  </section>
);

const Field = ({ k, v, testid }) => (
  <div className="flex flex-wrap justify-between gap-x-3 gap-y-0.5 text-sm border-b border-line/60 py-1.5 min-w-0">
    <dt className="text-dust">{k}</dt><dd className="text-parchment text-right break-words min-w-0" data-testid={testid}>{v ?? "—"}</dd>
  </div>
);

const Empty = ({ children, testid }) => <p className="text-sm text-dust" data-testid={testid}>{children}</p>;

const Stores = ({ s }) => (
  <Section title="Stores" testid="household-stores">
    {s.inventory == null ? <Empty testid="household-stores-away">Stores are visible when you are at your stores.</Empty> : (
      <div className="grid gap-3 sm:grid-cols-2">
        {s.inventory.map((it) => (
          <dl key={it.material} className="bg-tome/60 border border-line/60 p-3" data-testid={`household-store-${it.material}`}>
            <p className="font-heading text-parchment mb-1">{it.material.replace(/_/g, " ")}</p>
            <Field k="Quantity" v={it.quantity} testid={`household-store-${it.material}-quantity`} />
            <Field k="Unit" v={it.unit} testid={`household-store-${it.material}-unit`} />
            <Field k="Available" v={it.available} testid={`household-store-${it.material}-available`} />
            <Field k="Reserved for work" v={it.reserved_for_work} testid={`household-store-${it.material}-reserved`} />
            <Field k="Protected seed" v={it.protected_seed} testid={`household-store-${it.material}-seed`} />
          </dl>
        ))}
      </div>
    )}
    {s.seed_reserve != null && <dl><Field k="Seed reserve" v={s.seed_reserve} testid="household-seed-reserve" /></dl>}
  </Section>
);

const Work = ({ projects }) => (
  <Section title="Work in progress" testid="household-work">
    {!projects?.length ? <Empty testid="household-work-empty">No work in progress here.</Empty> : projects.map((p, i) => (
      <dl key={i} data-testid={`household-project-${i}`}>
        <Field k="Kind" v={p.kind} testid={`household-project-${i}-kind`} />
        <Field k="Worker" v={p.worker} testid={`household-project-${i}-worker`} />
        <Field k="Status" v={p.status} testid={`household-project-${i}-status`} />
        <Field k="Worked / required" v={`${p.worked_seconds} / ${p.required_seconds} seconds`} testid={`household-project-${i}-progress`} />
      </dl>
    ))}
  </Section>
);

const Needs = ({ receipts }) => {
  const lines = (receipts || []).filter((x) => NEEDS_TEXT.test(x.text || ""));
  const last = lines.length ? Math.max(...lines.map((x) => x.recorded_at ?? -1)) : null;
  const latest = lines.filter((x) => (x.recorded_at ?? -1) === last);
  return (
    <Section title="Needs · engine text" testid="household-needs">
      {!latest.length ? <Empty testid="household-needs-empty">No needs line from the engine yet.</Empty>
        : latest.map((x, i) => <p key={i} className="font-prose text-base text-parchment leading-relaxed" data-testid={`household-needs-line-${i}`}>{x.text}</p>)}
    </Section>
  );
};

const RiseHousehold = ({ s }) => (
  <>
    <Section title="Household and people" testid="household-people">
      <dl><Field k="Household" v={s.household_name} testid="household-name" /></dl>
      <p className="text-sm text-ash" data-testid="household-people-list">People here: {(s.people || []).join(", ") || "—"}</p>
    </Section>
    <Section title="Camp and shelter" testid="household-camp">
      {!s.camp ? <Empty testid="household-camp-none">No camp is visible from here.</Empty> : (
        <dl>
          <Field k="Camp" v={s.camp.name} testid="household-camp-name" />
          <Field k="Residents" v={s.camp.residents} testid="household-camp-residents" />
          <Field k="Present" v={s.camp.present} testid="household-camp-present" />
          <Field k="Shelter places" v={s.camp.shelter_places} testid="household-camp-shelter" />
          <Field k="Shelter shortfall" v={s.camp.shelter_shortfall} testid="household-camp-shortfall" />
        </dl>
      )}
    </Section>
    <Stores s={s} />
    <Work projects={s.projects} />
    <Section title="Latest provision" testid="household-provision">
      {!s.provision ? <Empty testid="household-provision-none">No provision is visible from here.</Empty> : (
        <dl>
          <Field k="Delivered" v={s.provision.delivered} testid="household-provision-delivered" />
          <Field k="Demand" v={s.provision.demand} testid="household-provision-demand" />
          <Field k="Deficit" v={s.provision.deficit} testid="household-provision-deficit" />
        </dl>
      )}
    </Section>
    <Needs receipts={s.receipts} />
  </>
);

const CharacterHousehold = ({ view }) => {
  const cur = view.character?.current || {};
  return (
    <>
      <Section title="Character" testid="household-character">
        <dl>
          <Field k="Name" v={view.character?.name} testid="household-character-name" />
          <Field k="Place" v={view.scene?.title || cur.location?.value || cur.location} testid="household-character-place" />
          <Field k="Activity" v={cur.current_activity?.value} testid="household-character-activity" />
          <Field k="Elapsed" v={view.elapsed_time ? elapsedLabel(view.elapsed_time.seconds) : null} testid="household-character-elapsed" />
          {view.campaign_time?.civil?.date && <Field k="Civil date" v={`${view.campaign_time.civil.date} (${view.campaign_time.civil.calendar})`} testid="household-character-date" />}
        </dl>
      </Section>
      <Section title="Inventory you can inspect" testid="household-inventory">
        {!(view.inventory || []).length ? <Empty testid="household-inventory-empty">The engine lists nothing you can inspect.</Empty> : (
          <dl>{view.inventory.map((it, i) => <Field key={i} k={it.material.replace(/_/g, " ")} v={it.quantity} testid={`household-inventory-${it.material}`} />)}</dl>
        )}
      </Section>
    </>
  );
};

export const HouseholdTab = ({ view, failed }) => {
  if (failed || !view) return <p className="text-crimson text-sm border border-line p-5" data-testid="household-unavailable">Household unavailable right now</p>;
  return (
    <div className="grid gap-4 md:grid-cols-2 min-w-0" data-testid="household-tab">
      {view.settlement ? <RiseHousehold s={view.settlement} /> : <CharacterHousehold view={view} />}
      {["Health", "Stats & skills", "Ledger", "Animals"].map((t) => (
        <Section key={t} title={t} testid={`household-coming-${t.split(" ")[0].toLowerCase()}`}><Empty>{COMING}</Empty></Section>
      ))}
    </div>
  );
};
