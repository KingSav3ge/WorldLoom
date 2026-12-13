import { useState } from "react";
import { Pressable, Text, View } from "react-native";
import { Image } from "expo-image";
import { LinearGradient } from "expo-linear-gradient";
import { useRouter } from "expo-router";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Feather } from "@react-native-vector-icons/feather";
import Animated, { FadeInDown } from "react-native-reanimated";

import { api, errMsg, fileUrl } from "@/src/api";
import { useToast } from "@/src/components/toast";
import { Btn, Heading, Label, Sheet, Body } from "@/src/components/ui";
import { makeStyles, SkinProvider, useTheme } from "@/src/theme";

export type Campaign = {
  campaign_id: string; name: string; kind: string; entry_id?: string; entry_title?: string; theme?: string; status: "active" | "archived" | "trashed";
  cover_image?: string; portrait_url?: string | null; turns?: number; character_name?: string; updated_at?: string;
};

export const useCampaigns = () => useQuery({ queryKey: ["ww-campaigns"], queryFn: () => api<Campaign[]>("/ww/campaigns") });

type Op = "archive" | "restore" | "trash" | "forever";
const DONE: Record<Op, string> = { archive: "Archived", restore: "Restored", trash: "Moved to Trash", forever: "Deleted forever" };

export function useCampaignActions() {
  const qc = useQueryClient();
  const toast = useToast();
  const [confirm, setConfirm] = useState<Campaign | null>(null);
  const [busy, setBusy] = useState<string | null>(null);

  const run = async (c: Campaign, op: Op) => {
    if (op === "forever" && confirm?.campaign_id !== c.campaign_id) return setConfirm(c);
    setBusy(`${op}-${c.campaign_id}`);
    try {
      if (op === "forever") await api(`/ww/campaigns/${c.campaign_id}`, { method: "DELETE" });
      else await api(`/ww/campaigns/${c.campaign_id}/${op}`, { method: "POST" });
      await qc.invalidateQueries({ queryKey: ["ww-campaigns"] });
      toast(DONE[op], "success");
    } catch (e) {
      toast(errMsg(e), "error");
    } finally {
      setBusy(null);
      setConfirm(null);
    }
  };

  const sheet = (
    <Sheet visible={!!confirm} onClose={() => setConfirm(null)} testID="delete-forever-sheet">
      <View style={{ gap: 14 }}>
        <Label>Delete forever</Label>
        <Heading size={22}>Delete “{confirm?.name}”?</Heading>
        <Body muted>This removes the campaign from your account for good. It cannot be undone.</Body>
        <Btn title="Delete forever" variant="danger" icon="x-circle" onPress={() => confirm && run(confirm, "forever")} loading={!!busy} testID="delete-forever-confirm" full />
        <Btn title="Keep it" variant="ghost" onPress={() => setConfirm(null)} testID="delete-forever-cancel" full />
      </View>
    </Sheet>
  );
  return { run, busy, sheet };
}

const cover = (c: Campaign) => fileUrl(c.portrait_url) || c.cover_image;
const subtitle = (c: Campaign) => `${c.character_name || "Character pending"} · ${c.turns ?? 0} ${c.turns === 1 ? "result" : "results"}`;

// Library: a wide card in a horizontal rail, tap to continue.
export function CampaignCard({ c, i }: { c: Campaign; i: number }) {
  return <SkinProvider skin={c.theme}><CampaignCardInner c={c} i={i} /></SkinProvider>;
}

function CampaignCardInner({ c, i }: { c: Campaign; i: number }) {
  const s = useStyles();
  const { colors } = useTheme();
  const router = useRouter();
  return (
    <Animated.View entering={FadeInDown.delay(i * 70).duration(380)}>
      <Pressable onPress={() => router.push(`/play/${c.campaign_id}`)} testID={`library-campaign-${c.campaign_id}`}
        style={({ pressed }) => [s.card, pressed && { transform: [{ scale: 0.98 }] }]}>
        <Image source={{ uri: cover(c) || undefined }} style={s.cardImg} contentFit="cover" transition={300} />
        <LinearGradient colors={["transparent", colors.surfaceSecondary]} style={s.cardFade} />
        <View style={s.cardBody}>
          <Label style={{ fontSize: 10 }}>{c.entry_title}</Label>
          <Text style={s.cardTitle} numberOfLines={2}>{c.name}</Text>
          <Text style={s.cardMeta} numberOfLines={1}>{subtitle(c)}</Text>
          <View style={s.continueRow}>
            <Feather name="play" size={13} color={colors.brandPrimary} />
            <Text style={s.continueText}>Continue</Text>
          </View>
        </View>
      </Pressable>
    </Animated.View>
  );
}

// Campaigns tab: a row with the actions allowed for its status.
export function CampaignRow({ c, run, busy }: { c: Campaign; run: (c: Campaign, op: Op) => void; busy: string | null }) {
  const s = useStyles();
  const { colors } = useTheme();
  const router = useRouter();
  const act = (op: Op, icon: React.ComponentProps<typeof Feather>["name"], label: string, danger = false) => (
    <Pressable key={op} onPress={() => run(c, op)} disabled={!!busy} testID={`campaign-${op}-${c.campaign_id}`} style={({ pressed }) => [s.act, pressed && { opacity: 0.6 }]} hitSlop={4}>
      <Feather name={icon} size={14} color={danger ? colors.error : colors.onSurfaceSecondary} />
      <Text style={[s.actText, danger && { color: colors.error }]}>{busy === `${op}-${c.campaign_id}` ? "…" : label}</Text>
    </Pressable>
  );
  return (
    <View style={s.row} testID={`campaign-row-${c.campaign_id}`}>
      <Pressable style={s.rowMain} disabled={c.status === "trashed"} onPress={() => router.push(`/play/${c.campaign_id}`)} testID={`campaign-open-${c.campaign_id}`}>
        <Image source={{ uri: cover(c) || undefined }} style={s.thumb} contentFit="cover" />
        <View style={{ flex: 1, minWidth: 0, gap: 3 }}>
          <Text style={s.rowTitle} numberOfLines={1}>{c.name}</Text>
          <Text style={s.cardMeta} numberOfLines={1}>{c.entry_title}</Text>
          <Text style={s.cardMeta} numberOfLines={1}>{subtitle(c)}</Text>
        </View>
        {c.status !== "trashed" && <Feather name="chevron-right" size={20} color={colors.muted} />}
      </Pressable>
      <View style={s.actions}>
        {c.status === "active" && act("archive", "archive", "Archive")}
        {c.status !== "active" && act("restore", "rotate-ccw", "Restore")}
        {c.status !== "trashed" && act("trash", "trash-2", "Trash", true)}
        {c.status === "trashed" && act("forever", "x-circle", "Delete forever", true)}
      </View>
    </View>
  );
}

const useStyles = makeStyles((c, f) => ({
  card: { width: 260, height: 220, borderRadius: 4, overflow: "hidden", backgroundColor: c.surfaceSecondary, borderWidth: 1, borderColor: c.brandLine },
  cardImg: { position: "absolute", top: 0, left: 0, right: 0, height: 130, opacity: 0.8 },
  cardFade: { position: "absolute", top: 40, left: 0, right: 0, height: 92 },
  cardBody: { flex: 1, justifyContent: "flex-end", padding: 14, gap: 4 },
  cardTitle: { fontFamily: f.heading, fontSize: 19, lineHeight: 23, color: c.onSurface },
  cardMeta: { fontFamily: f.ui, fontSize: 12, color: c.muted },
  continueRow: { flexDirection: "row", alignItems: "center", gap: 6, marginTop: 6 },
  continueText: { fontFamily: f.uiBold, fontSize: 13, color: c.brandPrimary },
  row: { borderWidth: 1, borderColor: c.border, borderRadius: 4, backgroundColor: c.surfaceSecondary, overflow: "hidden" },
  rowMain: { flexDirection: "row", alignItems: "center", gap: 12, padding: 12 },
  thumb: { width: 48, height: 62, borderRadius: 2, backgroundColor: c.surfaceTertiary },
  rowTitle: { fontFamily: f.heading, fontSize: 17, color: c.onSurface },
  actions: { flexDirection: "row", flexWrap: "wrap", gap: 4, borderTopWidth: 1, borderTopColor: c.divider, paddingHorizontal: 6 },
  act: { flexDirection: "row", alignItems: "center", gap: 6, minHeight: 44, paddingHorizontal: 10 },
  actText: { fontFamily: f.uiMedium, fontSize: 13, color: c.onSurfaceSecondary },
}));
