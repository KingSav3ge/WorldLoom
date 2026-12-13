import { useEffect, useState } from "react";
import { ScrollView, Text, View } from "react-native";
import { useRouter } from "expo-router";
import { KeyboardAwareScrollView, KeyboardStickyView } from "react-native-keyboard-controller";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { api, errMsg, newRid, readLocal, writeLocal } from "@/src/api";
import { useToast } from "@/src/components/toast";
import { Body, Btn, Check, Choice, Field, Heading, Label, Prose, ScreenHeader, Sheet, Switchy } from "@/src/components/ui";
import { Mode, ModePicker, PendingBox, Section, StepBar } from "@/src/components/setup";
import { makeStyles, SkinProvider } from "@/src/theme";

const PENDING = "ww-rise-pending";
const DEFAULTS = {
  name: "", founder_name: "", household_name: "", settlement_name: "Fernhold", region_name: "Greywater Reach", date_label: "Spring, Year 1",
  company: "solo", permission: "seek", supplies: "basic", offer_profile: "", needs_profile: "",
};
type D = typeof DEFAULTS;
const SELECTS: Record<string, [string, string][]> = {
  company: [["solo", "Solo founder"], ["sibling", "Founder and adult sibling Rowan"], ["two_households", "Founder and an independent Mira household"]],
  permission: [["seek", "Seek a grant during play"], ["held", "Arrive with an accepted limited grant"]],
  supplies: [["basic", "Basic · 12 grain, 6 timber, 1 axe"], ["stocked", "Stocked · 20 grain, 9 timber, 1 axe"]],
  offer_profile: [["", "No stock offers"], ["founder-household-offer-v1", "Allow reviewed household offer attempts"]],
};

export default function RiseScreen() {
  return <SkinProvider skin="settlement"><RiseSetup /></SkinProvider>;
}

function RiseSetup() {
  const s = useStyles();
  const insets = useSafeAreaInsets();
  const router = useRouter();
  const toast = useToast();
  const [mode, setMode] = useState<Mode | null>(null);
  const [step, setStep] = useState(0);
  const [d, setD] = useState<D>(DEFAULTS);
  const [review, setReview] = useState<any>(null);
  const [busy, setBusy] = useState(false);
  const [pending, setPending] = useState<any>(null);
  const [ok, setOk] = useState(false);
  useEffect(() => { readLocal(PENDING).then(setPending); }, []);
  const set = (k: keyof D) => (v: string) => setD((p) => ({ ...p, [k]: v }));

  const preview = async () => {
    const f = d.founder_name.trim();
    if (!f) return toast("Name your founder first", "error");
    const v = { ...d, household_name: d.household_name.trim() || `${f} household`, name: d.name.trim() || `The Rise of ${f}` };
    const { name, ...choices }: any = { ...v, template_id: "R00" };
    if (!choices.offer_profile) delete choices.offer_profile;
    if (!choices.needs_profile) delete choices.needs_profile;
    setBusy(true);
    try { const data = await api("/ww/rise/preview", { method: "POST", body: { choices } }); setOk(false); setReview({ ...data, name }); }
    catch (e) { toast(errMsg(e), "error"); } finally { setBusy(false); }
  };
  const create = async (payload: any) => {
    setBusy(true); await writeLocal(PENDING, payload); setPending(payload);
    try {
      const data = await api<{ campaign_id: string }>("/ww/rise/create", { method: "POST", body: payload, timeout: 90000 });
      await writeLocal(PENDING, null); setPending(null); setReview(null);
      router.replace(`/play/${data.campaign_id}`);
    } catch (e: any) {
      if (e?.status && e.status < 500) { await writeLocal(PENDING, null); setPending(null); }
      toast(e?.status && e.status < 500 ? errMsg(e) : "No reply from the engine. Your request is kept; retry it.", "error");
      setReview(null);
    } finally { setBusy(false); }
  };

  const input = (k: keyof D, label: string, ph?: string) => (
    <Field key={k} label={label} value={d[k]} onChangeText={set(k)} placeholder={ph} maxLength={k === "name" ? 100 : 80} testID={`rise-${k.replace(/_/g, "-")}-input`} />
  );
  const select = (k: keyof D, label: string) => (
    <View key={k} style={{ gap: 8 }} testID={`rise-${k.replace(/_/g, "-")}-select`}>
      <Label>{label}</Label>
      {SELECTS[k].map(([v, t]) => <Choice key={v || "none"} active={d[k] === v} title={t} onPress={() => set(k)(v)} testID={`rise-${k.replace(/_/g, "-")}-${v || "none"}`} />)}
    </View>
  );
  const needsOn = d.needs_profile === "rise-needs-2";
  const needs = (
    <View key="needs" style={s.needs} testID="rise-needs-toggle-row">
      <View style={{ flex: 1, gap: 4 }}>
        <Text style={s.needsTitle}>Ordinary needs</Text>
        <Text style={s.small}>Unfed people cannot work until fed; four hours of work requires rest; Steward Elin may lend grain after a shortfall in return for footpath upkeep. Overdue upkeep suspends shelter building.</Text>
      </View>
      <Switchy on={needsOn} onToggle={() => set("needs_profile")(needsOn ? "" : "rise-needs-2")} testID="rise-needs-switch" />
    </View>
  );
  const groups: [string, React.ReactNode[]][] = [
    ["Founder & household", [input("founder_name", "Founder name", "e.g. Ada"), input("household_name", "Household name", "e.g. Ada's household")]],
    ["Place & date", [input("settlement_name", "Settlement name"), input("region_name", "Fictional region"), input("date_label", "Fictional opening date")]],
    ["Company & permission", [select("company", "Starting company"), select("permission", "Founding permission")]],
    ["Means & optional rules", [select("supplies", "Founder-household supplies"), select("offer_profile", "Household offers"), needs, input("name", "Campaign name", "The Rise of …")]],
  ];
  const reviewBtn = <Btn title={busy ? "Asking the engine…" : "Review starting facts"} onPress={preview} loading={busy} disabled={!d.founder_name.trim()} testID="rise-review-button" full />;

  let body: React.ReactNode; let footer: React.ReactNode = null;
  if (pending && !review) body = <PendingBox title="A founding request is waiting for confirmation" busy={busy} onRetry={() => create(pending)} onDiscard={() => { writeLocal(PENDING, null); setPending(null); }} testID="rise-pending" />;
  else if (!mode) body = <ModePicker onPick={setMode} />;
  else if (mode === "quick") {
    body = <View style={{ gap: 20 }} testID="creation-quick">{input("founder_name", "Founder name", "e.g. Ada")}{needs}<Body muted>Solo founder, basic supplies, seeking permission in play. You review every fact before starting.</Body></View>;
    footer = reviewBtn;
  } else if (mode === "guided") {
    const [title, fields] = groups[step];
    body = <View style={{ gap: 20 }} testID="creation-guided"><StepBar step={step} total={groups.length} title={title} /><View style={{ gap: 18 }}>{fields}</View></View>;
    footer = (
      <View style={{ flexDirection: "row", gap: 10 }}>
        <Btn title="Back" variant="outline" icon="arrow-left" disabled={step === 0} onPress={() => setStep(step - 1)} testID="guided-back-button" />
        <View style={{ flex: 1 }}>{step < groups.length - 1 ? <Btn title="Next" disabled={step === 0 && !d.founder_name.trim()} onPress={() => setStep(step + 1)} testID="guided-next-button" full /> : reviewBtn}</View>
      </View>
    );
  } else {
    body = <View style={{ gap: 28 }} testID="creation-detailed">{groups.map(([t, fs]) => <Section key={t} title={t}><View style={{ gap: 16 }}>{fs}</View></Section>)}</View>;
    footer = reviewBtn;
  }

  const r = review;
  return (
    <View style={s.root} testID="rise-setup-screen">
      <ScreenHeader eyebrow="The Rise of… You" title="A place to begin" />
      <KeyboardAwareScrollView bottomOffset={footer ? 96 : 24} keyboardShouldPersistTaps="handled" contentContainerStyle={[s.scroll, { paddingBottom: footer ? 120 + insets.bottom : 32 + insets.bottom }]}>
        <View style={{ gap: 8 }}>
          <Label>Fictional start · Greywater Reach</Label>
          <Heading size={28}>A place to begin</Heading>
          <Prose muted>Choose your founder and starting means. Nothing is saved until you review and confirm. Other households keep their own goods and choices.</Prose>
        </View>
        {body}
      </KeyboardAwareScrollView>
      {footer && <KeyboardStickyView offset={{ opened: insets.bottom }} style={[s.footer, { paddingBottom: insets.bottom + 12 }]}>{footer}</KeyboardStickyView>}

      <Sheet visible={!!review} onClose={() => !busy && setReview(null)} testID="rise-review">
        {r && (
          <ScrollView contentContainerStyle={{ gap: 12, paddingBottom: 4 }}>
            <Label>Review your start · engine facts</Label>
            <Heading size={24} testID="rise-review-name">{r.name}</Heading>
            <Body muted>{r.choices.founder_name} / {r.choices.household_name} · future settlement {r.choices.settlement_name} · {r.choices.region_name}, {r.choices.date_label}</Body>
            <Text style={s.h}>Company and control</Text>
            {(r.company || []).map((p: string) => <Text key={p} style={s.bullet}>•  {p}</Text>)}
            <Body muted>{r.control}</Body>
            <Text style={s.h}>Permission and means</Text>
            <Body muted>{r.permission}</Body>
            <Body muted>{r.terms}</Body>
            <Body muted testID="rise-review-stocks">Your household owns {r.founder_household_stocks?.grain} grain portions, {r.founder_household_stocks?.timber} prepared timber bundles and one serviceable axe.</Body>
            <Body muted>{r.neighbors}</Body>
            {r.offer_setup && <><Text style={s.h}>Household offers</Text><Body muted>{r.offer_setup.scope}</Body><Body muted>{r.offer_setup.notice}</Body></>}
            {r.needs_setup && (
              <View testID="rise-review-needs" style={{ gap: 6 }}>
                <Text style={s.h}>Ordinary needs</Text>
                <Body muted>{r.needs_setup.summary}</Body>
                {(r.needs_setup.limits || []).map((t: string) => <Text key={t} style={s.bullet}>•  {t}</Text>)}
              </View>
            )}
            <Text style={s.h}>Selected fictional procedures</Text>
            {r.model && <Body muted>A walk takes {r.model.travel_seconds} s. A shelter needs {r.model.shelter_seconds} s of one person’s work and {r.model.shelter_timber} timber bundles and gives {r.model.shelter_places} places. Every {r.model.provision_interval_seconds} s each member needs {r.model.grain_per_person} grain portion; {r.model.protected_seed_grain} portions are protected seed.</Body>}
            <Body muted>{r.continuation}</Body>
            <Check on={ok} onToggle={() => setOk(!ok)} label="I confirm these starting facts, relationships and fictional procedures." testID="rise-confirm-checkbox" />
            <Btn title={busy ? "Founding…" : "Start founding story"} onPress={() => create({ name: r.name, choices: r.choices, review_digest: r.review_digest, request_id: newRid(), creation_mode: mode })}
              loading={busy} disabled={!ok} testID="rise-create-button" full />
            <Btn title="Back to choices" variant="ghost" disabled={busy} onPress={() => setReview(null)} testID="rise-review-back" full />
          </ScrollView>
        )}
      </Sheet>
    </View>
  );
}

const useStyles = makeStyles((c, f) => ({
  root: { flex: 1, backgroundColor: c.surface },
  scroll: { padding: 20, gap: 28 },
  footer: { position: "absolute", left: 0, right: 0, bottom: 0, paddingHorizontal: 20, paddingTop: 12, backgroundColor: c.surface, borderTopWidth: 1, borderTopColor: c.divider },
  needs: { flexDirection: "row", alignItems: "center", gap: 14, padding: 14, borderWidth: 1, borderColor: c.border, borderRadius: 4, backgroundColor: c.surfaceSecondary },
  needsTitle: { fontFamily: f.uiMedium, fontSize: 15, color: c.onSurface },
  small: { fontFamily: f.ui, fontSize: 12, lineHeight: 17, color: c.muted },
  h: { fontFamily: f.heading, fontSize: 17, color: c.onSurface, marginTop: 6 },
  bullet: { fontFamily: f.ui, fontSize: 14, lineHeight: 20, color: c.onSurface },
}));
