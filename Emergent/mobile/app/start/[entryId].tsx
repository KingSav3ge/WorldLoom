import { useEffect, useMemo, useState } from "react";
import { Pressable, ScrollView, Text, View } from "react-native";
import { useLocalSearchParams, useRouter } from "expo-router";
import { useQuery } from "@tanstack/react-query";
import { Feather } from "@react-native-vector-icons/feather";
import { KeyboardAwareScrollView, KeyboardStickyView } from "react-native-keyboard-controller";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { api, errMsg, newRid, readLocal, writeLocal } from "@/src/api";
import { useToast } from "@/src/components/toast";
import { Body, Btn, Check, Choice, ErrorBlock, Field, Heading, Label, Loading, Prose, ScreenHeader, Sheet } from "@/src/components/ui";
import { Mode, MODES, ModePicker, PendingBox, Section, StepBar } from "@/src/components/setup";
import { makeStyles, SkinProvider, useTheme } from "@/src/theme";

const PENDING = "ww-create-pending";
type Person = { id: string; name: string; eligible?: boolean; eligibility_reason?: string; identity?: { role?: string } };
type Opening = { id: string; title: string; description?: string; actor_id?: string };
type Options = {
  entry: { id: string; year: number; title: string; description: string; campaign_title: string; opening_date?: string };
  as_of?: { label?: string }; selection_digest: string; default_scenario_id?: string; character_creation_allowed?: boolean;
  characters?: Person[]; playable_openings?: Opening[]; existing_character_openings?: Opening[];
};
type Readiness = { status: string; action_count?: number; process_start_count?: number; action_titles?: string[]; general_freeform_resolution?: boolean };

export default function StartSetupScreen() {
  return <SkinProvider skin="manuscript"><StartSetup /></SkinProvider>;
}

function StartSetup() {
  const s = useStyles();
  const { colors } = useTheme();
  const insets = useSafeAreaInsets();
  const router = useRouter();
  const toast = useToast();
  const { entryId } = useLocalSearchParams<{ entryId: string }>();
  const q = useQuery({ queryKey: ["ww-options", entryId], queryFn: () => api<Options>(`/ww/starts/${entryId}/options`), retry: 1 });
  const o = q.data;
  const [mode, setMode] = useState<Mode | null>(null);
  const [step, setStep] = useState(0);
  const [f, setF] = useState({ kind: "new", name: "", species: "human", background: "", opening: "", actor: "", campaign: "", origin: "", family: "", aspiration: "" });
  const [review, setReview] = useState<any>(null);
  const [busy, setBusy] = useState(false);
  const [pending, setPending] = useState<any>(null);
  const [picker, setPicker] = useState(false);
  const [ack, setAck] = useState(false);
  const set = (k: keyof typeof f) => (v: string) => setF((p) => ({ ...p, [k]: v }));

  useEffect(() => { readLocal(PENDING).then(setPending); }, []);
  const eligible = useMemo(() => (o?.characters || []).filter((c) => c.eligible), [o]);
  const openings = f.kind === "new" ? (o?.playable_openings || []) : (o?.existing_character_openings || []).filter((x) => x.actor_id === f.actor);
  useEffect(() => {
    if (o && !f.opening && o.playable_openings?.length) setF((p) => ({ ...p, opening: o.playable_openings![0].id, actor: eligible[0]?.id || "" }));
  }, [o]); // eslint-disable-line react-hooks/exhaustive-deps

  if (q.isError) return <View style={s.root}><ScreenHeader title="Start" /><View style={{ padding: 20 }}><ErrorBlock text={errMsg(q.error)} onRetry={() => q.refetch()} testID="start-error" /></View></View>;
  if (!o) return <View style={s.root}><ScreenHeader title="Start" /><Loading text="Asking the engine for this start…" /></View>;

  const who = f.kind === "new" ? f.name.trim() : eligible.find((c) => c.id === f.actor)?.name;
  const character = () => {
    if (f.kind === "existing") return { kind: "existing", actor_id: f.actor, ...(f.opening ? { opening_id: f.opening } : {}) };
    const c: any = { kind: "new", name: f.name.trim(), species: f.species.trim() || "human", background: f.background, ...(f.opening ? { opening_id: f.opening } : {}) };
    if (mode === "detailed") {
      if (f.origin.trim()) c.identity = { origin: f.origin.trim() };
      if (f.family.trim()) c.life_path = { family: f.family.trim() };
      if (f.aspiration.trim()) c.career = { aspiration: f.aspiration.trim() };
    }
    return c;
  };

  const check = async () => {
    if (!who) return toast("Choose who you will play first", "error");
    setBusy(true);
    const ch = character();
    const params = {
      selection_digest: o.selection_digest, starting_scenario_id: o.default_scenario_id || "individual", character_kind: ch.kind,
      ...(ch.kind === "new" ? { species: ch.species } : { actor_id: ch.actor_id }), ...(ch.opening_id ? { opening_id: ch.opening_id } : {}),
    };
    try {
      const readiness = await api<Readiness>(`/ww/starts/${entryId}/preview`, { params });
      setAck(false);
      setReview({ readiness, character: ch, who, name: (f.campaign.trim() || `${who} · ${o.entry.year}`).slice(0, 100), opening: openings.find((x) => x.id === f.opening) });
    } catch (e) { toast(errMsg(e), "error"); } finally { setBusy(false); }
  };

  const create = async (payload: any) => {
    setBusy(true);
    await writeLocal(PENDING, payload); setPending(payload);
    try {
      const data = await api<{ campaign_id: string; host_status?: string }>(`/ww/starts/${payload.entry_id}/create`, { method: "POST", body: payload, timeout: 90000 });
      await writeLocal(PENDING, null); setPending(null); setReview(null);
      if (data.host_status === "trashed") { toast("That request already made a campaign, now in Trash"); return router.replace("/campaigns"); }
      router.replace(`/play/${data.campaign_id}`);
    } catch (e: any) {
      if (e?.status && e.status < 500) { await writeLocal(PENDING, null); setPending(null); }
      toast(e?.status && e.status < 500 ? errMsg(e) : "No reply from the engine. Your request is kept; retry it.", "error");
      setReview(null);
    } finally { setBusy(false); }
  };
  const confirm = () => create({
    entry_id: entryId, name: review.name, starting_scenario_id: o.default_scenario_id || "individual",
    selection_digest: o.selection_digest, character: review.character, request_id: newRid(), creation_mode: mode,
  });

  const person = eligible.find((c) => c.id === f.actor);
  const kindField = (
    <View style={{ gap: 10 }}>
      {o.character_creation_allowed && <Choice active={f.kind === "new"} onPress={() => setF({ ...f, kind: "new", opening: o.playable_openings?.[0]?.id || "" })} testID="start-kind-new" title="Create your own person" body="A new individual. Your background is testimony, not proof." />}
      {eligible.length > 0 && <Choice active={f.kind === "existing"} onPress={() => setF({ ...f, kind: "existing", actor: f.actor || eligible[0].id, opening: "" })} testID="start-kind-existing" title="Play a recorded person" body="Keeps their recorded identity. Only offered contexts add playable actions." />}
      {f.kind === "existing" && (
        <Pressable onPress={() => setPicker(true)} style={s.select} testID="start-existing-select">
          <View style={{ flex: 1 }}>
            <Label style={{ fontSize: 10 }}>Recorded person</Label>
            <Text style={s.selectText}>{person?.name || "Choose…"}</Text>
          </View>
          <Feather name="chevron-down" size={18} color={colors.brandPrimary} />
        </Pressable>
      )}
    </View>
  );
  const identityField = f.kind === "new" ? (
    <View style={{ gap: 16 }}>
      <Field label="Name" value={f.name} onChangeText={set("name")} placeholder="e.g. Will atte Wode" autoCapitalize="words" testID="start-name-input" />
      {mode !== "quick" && <Field label="Species" value={f.species} onChangeText={set("species")} testID="start-species-input" />}
      {mode !== "quick" && <Field label="Background (testimony)" hint="The world hears this as your account. It grants no skills, goods or rank." value={f.background} onChangeText={set("background")} multiline testID="start-background-input" />}
      {mode === "detailed" && ([["origin", "Identity & origin"], ["family", "Family"], ["aspiration", "Career aspiration"]] as const).map(([k, l]) => (
        <Field key={k} label={l} value={f[k]} onChangeText={set(k)} testID={`start-${k}-input`} />
      ))}
    </View>
  ) : <Body muted>{person?.eligibility_reason || "Recorded identity is preserved."}</Body>;
  const openingField = (
    <View style={{ gap: 10 }} testID="start-opening-list">
      {openings.map((x) => <Choice key={x.id} active={f.opening === x.id} onPress={() => setF({ ...f, opening: x.id })} testID={`start-opening-${x.id}`} title={x.title} body={x.description} />)}
      <Choice active={!f.opening} onPress={() => setF({ ...f, opening: "" })} testID="start-opening-none" title="Reference only" body="No authored situation. You can record intent, but no listed actions are added." />
    </View>
  );
  const nameField = <Field label="Campaign name" value={f.campaign} onChangeText={set("campaign")} placeholder={`${who || "Your story"} · ${o.entry.year}`} testID="start-campaign-input" />;
  const steps: [string, React.ReactNode][] = [["Who you play", kindField], ["Identity", identityField], ["How to begin", openingField], ["Name the campaign", nameField]];

  let body: React.ReactNode;
  let footer: React.ReactNode = null;
  const reviewBtn = <Btn title={busy ? "Asking the engine…" : "Review this start"} onPress={check} loading={busy} disabled={!who} testID="start-review-button" full />;
  if (pending) {
    body = <PendingBox title="A start request is waiting for confirmation" busy={busy} onRetry={() => create(pending)} onDiscard={() => { writeLocal(PENDING, null); setPending(null); }} testID="start-pending" />;
  } else if (!mode) {
    body = <ModePicker onPick={setMode} />;
  } else if (mode === "quick") {
    body = <View style={{ gap: 24 }} testID="creation-quick">{f.kind === "new" ? identityField : kindField}{openings.length > 0 && <Section title="How to begin">{openingField}</Section>}</View>;
    footer = reviewBtn;
  } else if (mode === "guided") {
    const [title, field] = steps[step];
    body = <View style={{ gap: 20 }} testID="creation-guided"><StepBar step={step} total={steps.length} title={title} />{field}</View>;
    footer = (
      <View style={{ flexDirection: "row", gap: 10 }}>
        <Btn title="Back" variant="outline" icon="arrow-left" disabled={step === 0} onPress={() => setStep(step - 1)} testID="guided-back-button" />
        <View style={{ flex: 1 }}>
          {step < steps.length - 1
            ? <Btn title="Next" disabled={step === 1 && !who} onPress={() => setStep(step + 1)} testID="guided-next-button" full />
            : reviewBtn}
        </View>
      </View>
    );
  } else {
    body = <View style={{ gap: 28 }} testID="creation-detailed">{steps.map(([t, fld]) => <Section key={t} title={t}>{fld}</Section>)}</View>;
    footer = reviewBtn;
  }

  const r: Readiness | undefined = review?.readiness;
  const slice = r?.status === "supported_slice";
  return (
    <View style={s.root} testID="start-setup-screen">
      <ScreenHeader eyebrow={o.entry.campaign_title.split(":")[0]} title={`${o.entry.year}: ${o.entry.title}`}
        right={mode && !pending ? <Pressable onPress={() => { setMode(null); setStep(0); }} style={s.modeTag} testID="creation-mode-change"><Text style={s.modeTagText}>{MODES.find((m) => m.id === mode)?.label}</Text><Feather name="repeat" size={12} color={colors.brandPrimary} /></Pressable> : null} />
      <KeyboardAwareScrollView bottomOffset={footer ? 96 : 24} keyboardShouldPersistTaps="handled" contentContainerStyle={[s.scroll, { paddingBottom: footer ? 120 + insets.bottom : 32 + insets.bottom }]}>
        <View style={{ gap: 8 }}>
          <Label>{o.as_of?.label || o.entry.opening_date}</Label>
          <Heading size={28}>{o.entry.year}: {o.entry.title}</Heading>
          <Prose muted>{o.entry.description}</Prose>
        </View>
        {body}
      </KeyboardAwareScrollView>
      {footer && (
        <KeyboardStickyView offset={{ opened: insets.bottom }} style={[s.footer, { paddingBottom: insets.bottom + 12 }]}>{footer}</KeyboardStickyView>
      )}

      <Sheet visible={picker} onClose={() => setPicker(false)} testID="start-person-sheet">
        <Label>Recorded people you may play</Label>
        <ScrollView style={{ marginTop: 12 }} contentContainerStyle={{ gap: 8, paddingBottom: 8 }}>
          {eligible.map((c) => (
            <Choice key={c.id} active={f.actor === c.id} title={c.name} body={c.identity?.role} testID={`start-person-${c.id}`}
              onPress={() => { setF({ ...f, actor: c.id, opening: "" }); setPicker(false); }} />
          ))}
        </ScrollView>
      </Sheet>

      <Sheet visible={!!review} onClose={() => !busy && setReview(null)} testID="start-review">
        {review && r && (
          <ScrollView contentContainerStyle={{ gap: 14, paddingBottom: 4 }}>
            <Label>Start-mode review · from the engine</Label>
            <Heading size={24} testID="start-review-name">{review.name}</Heading>
            <View style={s.dl}>
              {[["Starting point", `${o.entry.year} · ${o.entry.title}`], ["Character", `${review.who} (${review.character.kind === "new" ? "new person" : "recorded person"})`], ["Opening", review.opening?.title || "Reference only"]].map(([k, v]) => (
                <View key={k} style={s.dlRow}><Text style={s.dt}>{k}</Text><Text style={s.dd}>{v}</Text></View>
              ))}
            </View>
            <View style={[s.readiness, { borderColor: slice ? colors.success : colors.brandLine }]} testID="start-review-readiness">
              <Text style={s.readyTitle}>{slice ? "Supported local slice" : "Declaration / reference only"}</Text>
              {slice ? (
                <>
                  <Body muted>{r.action_count} listed actions and {r.process_start_count} process starts are offered. Each is an attempt the engine checks when you confirm it.</Body>
                  {(r.action_titles || []).map((t) => <Text key={t} style={s.bullet}>•  {t}</Text>)}
                </>
              ) : <Body muted>This start offers no executable actions. You can record exact intent; it stays unresolved and no time passes.</Body>}
              {r.general_freeform_resolution === false && <Text style={s.small}>Freeform writing is recorded as intent, never resolved by AI.</Text>}
            </View>
            {!!review.character.background && <Body muted><Text style={{ color: colors.brandPrimary }}>Testimony  </Text>{review.character.background}</Body>}
            {!slice && <Check on={ack} onToggle={() => setAck(!ack)} label="I understand this start is reference / declaration only." testID="start-review-declaration-confirm" />}
            <Btn title={busy ? "Starting…" : "Confirm and begin"} onPress={confirm} loading={busy} disabled={!slice && !ack} testID="start-confirm-button" full />
            <Btn title="Back to choices" variant="ghost" disabled={busy} onPress={() => setReview(null)} testID="start-review-back" full />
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
  modeTag: { flexDirection: "row", alignItems: "center", gap: 6, height: 36, paddingHorizontal: 10, borderWidth: 1, borderColor: c.brandLine, borderRadius: 2, marginRight: 10 },
  modeTagText: { fontFamily: f.mono, fontSize: 10, letterSpacing: 1.2, textTransform: "uppercase", color: c.brandPrimary },
  select: { flexDirection: "row", alignItems: "center", minHeight: 56, paddingHorizontal: 14, borderWidth: 1, borderColor: c.border, borderRadius: 4, backgroundColor: c.surfaceTertiary },
  selectText: { fontFamily: f.uiMedium, fontSize: 16, color: c.onSurface, marginTop: 2 },
  dl: { gap: 8, borderTopWidth: 1, borderBottomWidth: 1, borderColor: c.divider, paddingVertical: 12 },
  dlRow: { flexDirection: "row", gap: 12 },
  dt: { width: 104, fontFamily: f.ui, fontSize: 13, color: c.muted },
  dd: { flex: 1, fontFamily: f.uiMedium, fontSize: 14, color: c.onSurface },
  readiness: { borderWidth: 1, borderRadius: 4, padding: 14, gap: 8 },
  readyTitle: { fontFamily: f.heading, fontSize: 18, color: c.onSurface },
  bullet: { fontFamily: f.ui, fontSize: 14, color: c.onSurface, lineHeight: 20 },
  small: { fontFamily: f.ui, fontSize: 12, color: c.muted },
}));
