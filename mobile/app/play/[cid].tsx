import { useCallback, useEffect, useRef, useState } from "react";
import { AppState, Platform, Pressable, RefreshControl, ScrollView, Text, View } from "react-native";
import { useLocalSearchParams, useRouter } from "expo-router";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Feather } from "@react-native-vector-icons/feather";
import { KeyboardAvoidingView } from "react-native-keyboard-controller";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { api, errMsg, newRid, readLocal, writeLocal } from "@/src/api";
import { useToast } from "@/src/components/toast";
import { Btn, ErrorBlock, IconBtn, Label, Loading, ScreenHeader } from "@/src/components/ui";
import { Composer } from "@/src/components/play/Composer";
import { CommunicationPanel, ProcessPanel } from "@/src/components/play/Panels";
import { Review, ReviewSheet } from "@/src/components/play/ReviewSheet";
import { Result, StoryFeed } from "@/src/components/play/StoryFeed";
import { makeStyles, SkinProvider, useTheme } from "@/src/theme";

const DONE = ["completed_successfully", "completed_unsuccessfully", "declared_not_resolved"];
type CampaignOut = { meta: any; view: any };

export default function PlayScreen() {
  const { cid } = useLocalSearchParams<{ cid: string }>();
  const q = useQuery({ queryKey: ["ww-campaign", cid], queryFn: () => api<CampaignOut>(`/ww/campaigns/${cid}`) });
  return (
    <SkinProvider skin={q.data?.meta?.theme}>
      <Play cid={cid} q={q} />
    </SkinProvider>
  );
}

function Play({ cid, q }: { cid: string; q: ReturnType<typeof useQuery<CampaignOut>> }) {
  const s = useStyles();
  const { colors } = useTheme();
  const insets = useSafeAreaInsets();
  const router = useRouter();
  const toast = useToast();
  const qc = useQueryClient();
  const draftKey = `ww-draft-${cid}`, pendingKey = `ww-pending-${cid}`;
  const res = useQuery({ queryKey: ["ww-results", cid], queryFn: () => api<Result[]>(`/ww/campaigns/${cid}/results`) });
  const results = res.data || [];
  const [draft, setDraftState] = useState("");
  const [capId, setCapId] = useState("");
  const [review, setReview] = useState<Review>(null);
  const [busy, setBusy] = useState(false);
  const [pending, setPending] = useState<any>(null);
  const scroll = useRef<any>(null);

  useEffect(() => {
    readLocal<{ text: string }>(draftKey).then((d) => d?.text && setDraftState(d.text));
    readLocal(pendingKey).then(setPending);
  }, [draftKey, pendingKey]);
  const setDraft = (t: string) => { setDraftState(t); writeLocal(draftKey, t ? { text: t } : null); };

  // Play-time heartbeat while the app is open on this screen (used for refunds, as on the web app).
  useEffect(() => {
    const beat = () => { if (AppState.currentState === "active") api("/ww/heartbeat", { method: "POST" }).catch(() => {}); };
    beat();
    const t = setInterval(beat, 60000);
    return () => clearInterval(t);
  }, []);

  // Open at the newest part of the story.
  const hasResults = results.length > 0;
  useEffect(() => {
    if (hasResults && q.data) setTimeout(() => scroll.current?.scrollToEnd({ animated: false }), 300);
  }, [hasResults, !!q.data]); // eslint-disable-line react-hooks/exhaustive-deps

  const refresh = useCallback(() => { q.refetch(); res.refetch(); qc.invalidateQueries({ queryKey: ["ww-campaigns"] }); }, [q, res, qc]);
  const scrollEnd = () => setTimeout(() => scroll.current?.scrollToEnd({ animated: true }), 250);

  if (q.isError) return <View style={s.root}><ScreenHeader title="Campaign" /><View style={{ padding: 20 }}><ErrorBlock text={errMsg(q.error)} onRetry={() => q.refetch()} testID="play-error" /></View></View>;
  if (!q.data) return <View style={s.root}><ScreenHeader title="Campaign" /><Loading text="Opening the campaign…" testID="play-loading" /></View>;
  const { meta, view } = q.data;
  if (!view) return (
    <View style={s.root} testID="play-locked"><ScreenHeader title={meta.name} />
      <View style={{ padding: 20, gap: 16 }}><Text style={s.sceneTitle}>This campaign is in Trash.</Text>
        <Btn title="Restore it from Campaigns" variant="outline" onPress={() => router.replace("/campaigns")} testID="play-locked-campaigns" /></View>
    </View>
  );
  const locked = meta.status !== "active";
  const blocked = busy || locked || !!pending || !!view.pending_declaration;
  // Some engine views give a raw location id as the title (e.g. "commons"); fall back to the campaign name.
  const rawTitle = view.scene?.title || view.settlement?.camp?.name;
  const sceneTitle = rawTitle && !/^[a-z0-9_-]+$/.test(rawTitle) ? rawTitle : meta.name;
  const sceneDesc = typeof view.scene?.description === "string" ? view.scene.description : view.scene?.description?.value;

  const prepare = async (family: string, body: any, meta2: any, variant?: string) => {
    setBusy(true);
    try {
      const packet = await api(`/ww/campaigns/${cid}/engine/${family}/prepare`, {
        method: "POST", body: { actor: view.actor_id, revision: view.revision, request_id: newRid(), ...body }, params: variant ? { variant } : undefined,
      });
      if (packet.status !== "prepared") throw new Error(`The engine marked this ${packet.status}. Review again.`);
      setReview({ family, packet, ...meta2 });
    } catch (e) { toast(errMsg(e), "error"); } finally { setBusy(false); }
  };
  const execute = async (job: any) => {
    setBusy(true); await writeLocal(pendingKey, job); setPending(job);
    try {
      const out = await api(`/ww/campaigns/${cid}/engine/${job.family}/${job.op || "execute"}`, { method: "POST", body: job.body, timeout: 90000 });
      if (job.op === "status" && !DONE.includes(out.status)) throw Object.assign(new Error(`This request is ${out.status}. Review a fresh attempt.`), { final: true });
      await writeLocal(pendingKey, null); setPending(null); setReview(null);
      if (job.family === "intent") setDraft("");
      setCapId("");
      toast(out.status === "completed_unsuccessfully" ? "Engine result recorded: not achieved" : out.status === "declared_not_resolved" ? "Intent recorded · unresolved" : "Engine result recorded", "success");
      refresh(); scrollEnd();
    } catch (e: any) {
      const status = e?.status;
      if (e.final || (status && status < 500)) { await writeLocal(pendingKey, null); setPending(null); refresh(); }
      setReview(null);
      toast(status && status < 500 ? errMsg(e) : e.final ? e.message : "No reply from the engine. Your request is kept; recover it below.", "error");
    } finally { setBusy(false); }
  };
  const confirm = () => review && execute({ family: review.family, body: { actor: view.actor_id, request_id: review.packet.request_id, explicitly_accepted: true } });
  const recover = () => execute({ family: pending.family, op: "status", body: { actor: pending.body.actor, request_id: pending.body.request_id } });
  const withdrawDeclaration = async () => {
    setBusy(true);
    try {
      await api(`/ww/campaigns/${cid}/withdraw-declaration`, { method: "POST", body: { actor: view.actor_id, revision: view.revision, request_id: newRid(), action_request_id: view.pending_declaration.request_id } });
      toast("Recorded intent withdrawn", "success"); refresh();
    } catch (e) { toast(errMsg(e), "error"); } finally { setBusy(false); }
  };

  const reviewIntent = () => {
    const caps = view.intent_control?.capabilities || [];
    const listedCap = caps.find((c: any) => c.capability_id === capId && c.operation_id !== "record_player_action");
    const cap = listedCap || caps.find((c: any) => c.operation_id === "record_player_action");
    if (!cap) return;
    prepare("intent", { view_token: view.intent_control.view_token, intention: draft, capability_id: cap.capability_id }, {
      title: listedCap ? cap.title : "Record as unresolved intent",
      description: listedCap ? `Character: ${view.character?.name || view.actor_id}. Listed attempt from the engine.` : "This records your exact intent. It does not resolve an action and no time passes.",
    });
  };
  const reviewSpeech = ({ termsText, ...b }: any) => prepare("communication", { view_token: view.communication_control.view_token, ...b }, {
    title: `${b.command[0].toUpperCase()}${b.command.slice(1)} · to ${b.recipient}`, terms: termsText,
    description: ["offer", "counteroffer"].includes(b.command) ? "This proposes terms only. No goods move and no one consents until the engine records it." : "Your exact words are recorded as testimony.",
  }, view.communication_control.intent_schema_version === "irgs-supported-intent-1" ? "intent" : undefined);
  const reviewProcess = (p: any, command: string, details: any, intention: string) => prepare("process", { view_token: view.process_control.view_token, command, process_id: p.received.process_id, details, intention }, {
    title: `${command} · ${p.title || p.received.kind || "process"}`, description: "A completed phase can leave the process unfinished. The engine checks control and rules on confirmation.",
  });

  return (
    <View style={s.root} testID="play-screen">
      <ScreenHeader eyebrow={meta.entry_title} title={meta.name} testID="play-header"
        right={<IconBtn icon="book" label="Chronicle" testID="play-chronicle-button" onPress={() => router.push(`/chronicle/${cid}`)} color={colors.brandPrimary} />} />
      <KeyboardAvoidingView behavior={Platform.OS === "ios" ? "padding" : "height"} style={{ flex: 1 }}>
        <ScrollView ref={scroll} style={{ flex: 1 }} contentContainerStyle={s.feed} keyboardShouldPersistTaps="handled"
          refreshControl={<RefreshControl refreshing={q.isRefetching || res.isRefetching} onRefresh={refresh} tintColor={colors.brandPrimary} />}>
          <View style={s.scene}>
            <Label style={{ fontSize: 10 }}>{view.character?.name ? `You are ${view.character.name}` : "Your scene"}</Label>
            <Text style={s.sceneTitle} testID="play-scene-title">{sceneTitle}</Text>
            {!!sceneDesc && <Text style={s.sceneDesc}>{sceneDesc}</Text>}
            {locked && <Text style={s.lockNote} testID="play-archived-note">This campaign is {meta.status}. Restore it in Campaigns to act.</Text>}
          </View>
          <StoryFeed cid={cid} view={view} results={results} onChange={() => res.refetch()} />
          <CommunicationPanel view={view} blocked={blocked} onPrepare={reviewSpeech} />
          <ProcessPanel view={view} blocked={blocked} onPrepare={reviewProcess} />
        </ScrollView>

        {pending && (
          <View style={s.banner} testID="play-pending">
            <View style={{ flex: 1 }}>
              <Text style={s.bannerTitle}>A confirmed request has no reply yet.</Text>
              <Text style={s.bannerText}>Recovering returns the engine’s original result; it never repeats the action.</Text>
            </View>
            <Btn small title="Recover" onPress={recover} loading={busy} testID="play-recover-button" />
          </View>
        )}
        {view.pending_declaration && (
          <View style={s.banner} testID="play-pending-declaration">
            <View style={{ flex: 1 }}>
              <Text style={[s.bannerTitle, { color: colors.warning }]} numberOfLines={2}>Recorded intent · unresolved: “{view.pending_declaration.declaration}”</Text>
              <Text style={s.bannerText}>The engine holds other choices until you withdraw it. Withdrawing commits nothing else.</Text>
            </View>
            <Btn small variant="outline" title="Withdraw" onPress={withdrawDeclaration} disabled={busy} testID="play-withdraw-declaration" />
          </View>
        )}
        {locked ? (
          <Pressable style={[s.lockedDock, { paddingBottom: insets.bottom + 12 }]} onPress={() => router.push("/campaigns")} testID="play-locked-dock">
            <Feather name="lock" size={16} color={colors.muted} />
            <Text style={s.bannerText}>Restore this campaign in Campaigns to act.</Text>
          </Pressable>
        ) : (
          <View style={{ paddingBottom: insets.bottom + 8, backgroundColor: colors.surfaceSecondary }}>
            <Composer cid={cid} view={view} draft={draft} setDraft={setDraft} capId={capId} setCapId={setCapId} onReview={reviewIntent} blocked={blocked} busy={busy && !review} />
          </View>
        )}
      </KeyboardAvoidingView>

      <ReviewSheet review={review} busy={busy} onConfirm={confirm} onWithdraw={() => !busy && setReview(null)}
        onEdit={() => { if (review?.family === "intent") setDraft(review.packet.intention); setReview(null); }} />
    </View>
  );
}

const useStyles = makeStyles((c, f) => ({
  root: { flex: 1, backgroundColor: c.surface },
  feed: { padding: 20, paddingBottom: 28, gap: 28 },
  scene: { gap: 8 },
  sceneTitle: { fontFamily: f.heading, fontSize: 30, lineHeight: 35, color: c.onSurface },
  sceneDesc: { fontFamily: f.prose, fontSize: 18, lineHeight: 27, color: c.onSurfaceSecondary },
  lockNote: { fontFamily: f.ui, fontSize: 13, color: c.error },
  banner: { flexDirection: "row", alignItems: "center", gap: 12, paddingHorizontal: 16, paddingVertical: 10, backgroundColor: c.surfaceTertiary, borderTopWidth: 1, borderTopColor: c.brandLine },
  bannerTitle: { fontFamily: f.uiMedium, fontSize: 13, color: c.onSurface },
  bannerText: { fontFamily: f.ui, fontSize: 12, lineHeight: 16, color: c.muted },
  lockedDock: { flexDirection: "row", alignItems: "center", gap: 10, padding: 16, backgroundColor: c.surfaceSecondary, borderTopWidth: 1, borderTopColor: c.border },
}));
