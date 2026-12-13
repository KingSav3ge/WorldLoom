import { elapsedLabel } from "@/lib/ww";

// Every value here is a field of the engine's view, of its household sheet (fulcrum-household-1) or a
// line of engine text, shown as given (REQ-100). The app works out nothing: no totals and no need states.
const NO_SHEET = "The engine publishes no household sheet for this campaign.";
const words = (v) => (v == null ? v : String(v).replace(/_/g, " "));
const yesNo = (v) => (v == null ? null : v ? "Yes" : "No");
const span = (v) => (v == null ? null : elapsedLabel(v));
const amount = (x) => (x ? [x.quantity, x.unit, words(x.material)].filter((v) => v != null).join(" ") : null);
const shown = (v) => (v == null ? null : typeof v === "object" ? JSON.stringify(v) : typeof v === "boolean" ? yesNo(v) : String(v));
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
        <Field k="Worked / required" v={`${span(p.worked_seconds)} / ${span(p.required_seconds)}`} testid={`household-project-${i}-progress`} />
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

// One block per household member, straight from the sheet. Empty facts (age, job) are left out.
const Members = ({ members }) => (!members?.length ? <Empty testid="household-members-empty">The engine lists no one in this household.</Empty> : (
  <div className="space-y-3" data-testid="household-members">
    {members.map((m) => (
      <dl key={m.id} className="bg-tome/60 border border-line/60 p-3" data-testid={`household-member-${m.id}`}>
        <p className="font-heading text-parchment mb-1">{m.name}{m.player ? " · you" : ""}</p>
        <Field k="Here" v={yesNo(m.here)} testid={`household-member-${m.id}-here`} />
        {m.age != null && <Field k="Age" v={m.age} testid={`household-member-${m.id}-age`} />}
        {m.job != null && <Field k="Job" v={words(m.job)} testid={`household-member-${m.id}-job`} />}
        {m.needs && (
          <>
            <Field k="Hungry" v={yesNo(m.needs.hungry)} testid={`household-member-${m.id}-hungry`} />
            <Field k="Tired" v={yesNo(m.needs.tired)} testid={`household-member-${m.id}-tired`} />
            <Field k="Soaked" v={yesNo(m.needs.soaked)} testid={`household-member-${m.id}-soaked`} />
            {m.needs.soaked_seconds_left > 0 && <Field k="Soaked for another" v={span(m.needs.soaked_seconds_left)} testid={`household-member-${m.id}-soaked-left`} />}
            <Field k="Work since rest" v={span(m.needs.work_seconds_since_rest)} testid={`household-member-${m.id}-work`} />
            <Field k="Work limit before rest" v={span(m.needs.work_seconds_limit)} testid={`household-member-${m.id}-work-limit`} />
          </>
        )}
      </dl>
    ))}
  </div>
));

// Health and Stats & skills: the engine's own note when the campaign has no such rules, else each member's record as given.
const MemberRecords = ({ title, testid, section, members, keys }) => (
  <Section title={title} testid={testid}>
    {section && (section.note || !section.available) && <Empty testid={`${testid}-note`}>{section.note || "Not available yet in this campaign."}</Empty>}
    {section?.available && (members || []).map((m) => keys.map((key) => m[key] && typeof m[key] === "object" && (
      <dl key={`${m.id}-${key}`} data-testid={`${testid}-${m.id}-${key}`}>
        <p className="font-heading text-parchment mb-1">{m.name} · {key}</p>
        {Object.entries(m[key]).map(([k, v]) => <Field key={k} k={words(k)} v={shown(v)} />)}
      </dl>
    )))}
  </Section>
);

const Ledger = ({ sheet }) => {
  const l = sheet.ledger || {}, entries = l.entries || [];
  return (
    <Section title="Ledger" testid="household-ledger">
      {sheet.sections?.ledger?.note && <Empty testid="household-ledger-note">{sheet.sections.ledger.note}</Empty>}
      {l.money != null && <dl><Field k="Money" v={shown(l.money)} testid="household-ledger-money" /></dl>}
      <h4 className="text-xs uppercase tracking-widest text-dust pt-1">Debts</h4>
      {!(l.debts || []).length ? <Empty testid="household-debts-empty">The engine records no debts.</Empty> : l.debts.map((d) => (
        <dl key={d.id} className="bg-tome/60 border border-line/60 p-3" data-testid={`household-debt-${d.id}`}>
          <p className="font-heading text-parchment mb-1">{d.to_name} · {words(d.kind)}</p>
          <Field k="For" v={amount(d.for)} />
          <Field k="Status" v={words(d.status)} testid={`household-debt-${d.id}-status`} />
          <Field k="Work owed" v={span(d.owed_seconds)} />
          <Field k="Work done" v={span(d.done_seconds)} />
          <Field k="Work left" v={span(d.left_seconds)} testid={`household-debt-${d.id}-left`} />
          <Field k="Since" v={span(d.since_seconds)} />
          {d.due_seconds != null && <Field k="Due at" v={span(d.due_seconds)} />}
        </dl>
      ))}
      <h4 className="text-xs uppercase tracking-widest text-dust pt-1">Goods in and out</h4>
      {!entries.length ? <Empty testid="household-entries-empty">The engine records no movements yet.</Empty> : (
        <ul className="divide-y divide-line/60 text-sm max-h-80 overflow-y-auto" data-testid="household-entries">
          {entries.map((e) => (
            <li key={e.id} className="py-1.5 flex flex-wrap justify-between gap-x-3 min-w-0" data-testid={`household-entry-${e.id}`}>
              <span className="text-parchment break-words min-w-0">{words(e.direction)} · {amount(e)}{e.with_name ? ` · ${e.with_name}` : ""}{e.why ? ` · ${e.why}` : ""}</span>
              <span className="text-dust">at {span(e.at_seconds)}</span>
            </li>
          ))}
        </ul>
      )}
      {l.entries_total != null && <p className="text-xs text-dust" data-testid="household-entries-total">Movements listed: {entries.length} of {l.entries_total} recorded.</p>}
    </Section>
  );
};

const Animals = ({ sheet }) => (
  <Section title="Animals" testid="household-animals">
    {sheet.sections?.animals && (sheet.sections.animals.note || !sheet.sections.animals.available) && <Empty testid="household-animals-note">{sheet.sections.animals.note || "Not available yet in this campaign."}</Empty>}
    {sheet.sections?.animals?.available && (!(sheet.animals || []).length ? <Empty testid="household-animals-empty">The household keeps no animals.</Empty>
      : sheet.animals.map((a, i) => <dl key={a.id ?? i} data-testid={`household-animal-${i}`}>{Object.entries(a).map(([k, v]) => <Field key={k} k={words(k)} v={shown(v)} />)}</dl>))}
  </Section>
);

const RiseHousehold = ({ s, sheet }) => (
  <>
    <Section title="Household and people" testid="household-people">
      <dl>
        <Field k="Household" v={sheet?.name ?? s.household_name} testid="household-name" />
        {sheet && <Field k="Time played" v={span(sheet.elapsed_seconds)} testid="household-elapsed" />}
      </dl>
      {sheet ? <Members members={sheet.members} /> : <p className="text-sm text-ash" data-testid="household-people-list">People here: {(s.people || []).join(", ") || "—"}</p>}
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
          {s.provision.at != null && <Field k="At" v={span(s.provision.at)} testid="household-provision-at" />}
        </dl>
      )}
    </Section>
    {!sheet && <Needs receipts={s.receipts} />}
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

// `household` is the engine's sheet from GET /api/ww/campaigns/{cid} (null for campaigns that publish none, e.g. 1415).
export const HouseholdTab = ({ view, household, failed }) => {
  if (failed || !view) return <p className="text-crimson text-sm border border-line p-5" data-testid="household-unavailable">Household unavailable right now</p>;
  const sheet = household?.schema === "fulcrum-household-1" ? household : null;
  return (
    <div className="grid gap-4 md:grid-cols-2 min-w-0" data-testid="household-tab">
      {view.settlement ? <RiseHousehold s={view.settlement} sheet={sheet} /> : <CharacterHousehold view={view} />}
      {sheet ? (
        <>
          <Ledger sheet={sheet} />
          <MemberRecords title="Health" testid="household-health" section={sheet.sections?.health} members={sheet.members} keys={["health"]} />
          <MemberRecords title="Stats & skills" testid="household-skills" section={sheet.sections?.skills} members={sheet.members} keys={["stats", "skills"]} />
          <Animals sheet={sheet} />
        </>
      ) : <Section title="Health, skills, ledger and animals" testid="household-no-sheet"><Empty>{NO_SHEET}</Empty></Section>}
    </div>
  );
};
