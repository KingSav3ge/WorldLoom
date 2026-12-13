import { useState } from "react";
import { Pressable, Text, View } from "react-native";
import { Image } from "expo-image";
import { Feather } from "@react-native-vector-icons/feather";
import Animated, { FadeInDown } from "react-native-reanimated";

import { api, elapsedLabel, errMsg, fileUrl, STATUS_LABEL } from "@/src/api";
import { useToast } from "@/src/components/toast";
import { Label } from "@/src/components/ui";
import { makeStyles, useTheme } from "@/src/theme";

export type Result = {
  request_id: string; family: string; declaration?: string; text: string; status: string;
  elapsed?: { seconds?: number; after_seconds?: number }; narration?: string | null; image_url?: string | null; created_at?: string;
};

function ResultEntry({ cid, r, onChange, last }: { cid: string; r: Result; onChange: () => void; last: boolean }) {
  const s = useStyles();
  const { colors } = useTheme();
  const toast = useToast();
  const [busy, setBusy] = useState<null | "narrate" | "paint">(null);
  const unresolved = r.status === "declared_not_resolved";
  const notAchieved = r.status === "completed_unsuccessfully";
  const run = async (kind: "narrate" | "paint") => {
    setBusy(kind);
    try { await api(`/ww/campaigns/${cid}/results/${r.request_id}/${kind}`, { method: "POST", timeout: 150000 }); onChange(); }
    catch (e) { toast(errMsg(e), "error"); } finally { setBusy(null); }
  };
  const elapsed = r.elapsed?.seconds != null ? ` · ${elapsedLabel(r.elapsed.after_seconds ?? r.elapsed.seconds)} elapsed` : "";
  return (
    <Animated.View entering={last ? FadeInDown.duration(420) : undefined} style={s.entry} testID={`feed-result-${r.request_id}`}>
      {!!r.declaration && (
        <View style={s.attempt}>
          <Label style={s.attemptLabel} color={colors.muted}>Your attempt</Label>
          <Text style={s.attemptText}>{r.declaration}</Text>
        </View>
      )}
      <View style={[s.result, { borderLeftColor: unresolved ? colors.warning : notAchieved ? colors.muted : colors.brandPrimary }]}>
        <Label style={{ fontSize: 10, marginBottom: 6 }} color={unresolved ? colors.warning : undefined} testID={`feed-result-label-${r.request_id}`}>
          {(STATUS_LABEL[r.status] || "Engine result") + elapsed}
        </Label>
        <Text style={s.resultText} selectable>{r.text}</Text>
      </View>
      {!!r.image_url && <Image source={{ uri: fileUrl(r.image_url)! }} style={s.image} contentFit="cover" transition={300} testID={`feed-image-${r.request_id}`} />}
      {!!r.narration && (
        <View style={s.narration} testID={`feed-narration-${r.request_id}`}>
          <Label style={{ fontSize: 10, marginBottom: 6 }} color={colors.arcane}>AI narration · not engine fact</Label>
          <Text style={s.narrationText} selectable>{r.narration}</Text>
        </View>
      )}
      {(!r.narration || !r.image_url) && (
        <View style={s.tools}>
          {!r.narration && (
            <Pressable onPress={() => run("narrate")} disabled={!!busy} style={({ pressed }) => [s.tool, pressed && { opacity: 0.6 }]} testID={`feed-narrate-${r.request_id}`}>
              <Feather name="feather" size={13} color={colors.arcane} />
              <Text style={s.toolText}>{busy === "narrate" ? "Narrating…" : "Narrate (AI)"}</Text>
            </Pressable>
          )}
          {!r.image_url && (
            <Pressable onPress={() => run("paint")} disabled={!!busy} style={({ pressed }) => [s.tool, pressed && { opacity: 0.6 }]} testID={`feed-paint-${r.request_id}`}>
              <Feather name="image" size={13} color={colors.arcane} />
              <Text style={s.toolText}>{busy === "paint" ? "Painting… up to a minute" : "Paint this moment"}</Text>
            </Pressable>
          )}
        </View>
      )}
    </Animated.View>
  );
}

export function StoryFeed({ cid, view, results, onChange }: { cid: string; view: any; results: Result[]; onChange: () => void }) {
  const s = useStyles();
  const blocks: { text: string }[] = view.opening?.blocks || [];
  const receipts: any[] = view.settlement?.receipts || [];
  return (
    <View style={{ gap: 24 }} testID="story-feed" accessibilityLabel="Your story, oldest to newest">
      {(blocks.length > 0 || receipts.length > 0) && (
        <View style={s.opening} testID="feed-opening">
          <Label style={{ fontSize: 10 }}>Opening · received records</Label>
          {blocks.map((b, i) => <Text key={i} style={s.openingText}>{b.text}</Text>)}
          {receipts.map((x, i) => <Text key={`r${i}`} style={s.openingText}>{typeof x === "string" ? x : x.text || x.summary}</Text>)}
        </View>
      )}
      {results.map((r, i) => <ResultEntry key={r.request_id} cid={cid} r={r} onChange={onChange} last={i === results.length - 1} />)}
      {results.length === 0 && <Text style={s.empty} testID="feed-empty">Nothing has happened yet. Choose your first action below.</Text>}
    </View>
  );
}

const useStyles = makeStyles((c, f) => ({
  opening: { gap: 8 },
  openingText: { fontFamily: f.prose, fontSize: 17, lineHeight: 25, color: c.onSurfaceSecondary },
  entry: { gap: 12 },
  attempt: { borderLeftWidth: 2, borderLeftColor: c.border, paddingLeft: 12 },
  attemptLabel: { fontSize: 10, marginBottom: 2 },
  attemptText: { fontFamily: f.proseItalic, fontSize: 16, lineHeight: 23, color: c.onSurfaceSecondary },
  result: { borderLeftWidth: 2, paddingLeft: 14 },
  resultText: { fontFamily: f.prose, fontSize: 18, lineHeight: 27, color: c.onSurface },
  image: { width: "100%", aspectRatio: 3 / 2, borderRadius: 2, borderWidth: 1, borderColor: c.brandLine },
  narration: { backgroundColor: c.arcaneSoft, borderWidth: 1, borderColor: c.border, borderRadius: 4, padding: 14 },
  narrationText: { fontFamily: f.prose, fontSize: 17, lineHeight: 25, color: c.onSurfaceSecondary },
  tools: { flexDirection: "row", flexWrap: "wrap", columnGap: 16 },
  tool: { flexDirection: "row", alignItems: "center", gap: 6, alignSelf: "flex-start", minHeight: 44, paddingRight: 12 },
  toolText: { fontFamily: f.uiMedium, fontSize: 13, color: c.arcane },
  empty: { fontFamily: f.proseItalic, fontSize: 16, color: c.muted },
}));
