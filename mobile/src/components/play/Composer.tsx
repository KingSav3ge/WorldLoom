import { useRef, useState } from "react";
import { ActivityIndicator, Pressable, ScrollView, Text, TextInput, View } from "react-native";
import { Feather } from "@react-native-vector-icons/feather";
import * as Haptics from "expo-haptics";
import Animated, { FadeIn } from "react-native-reanimated";

import { api, errMsg } from "@/src/api";
import { useToast } from "@/src/components/toast";
import { makeStyles, useTheme } from "@/src/theme";
import { useSpeak } from "@/src/components/play/useSpeak";

export type Cap = { capability_id: string; operation_id: string; title: string; authored_intention?: string; action?: { action_id?: string } };

type Props = {
  cid: string; view: any; draft: string; setDraft: (t: string) => void; capId: string; setCapId: (id: string) => void;
  onReview: () => void; blocked: boolean; busy: boolean;
};

// The thumb-reach dock: listed actions as chips, the player's own editable words, and Review.
export function Composer({ cid, view, draft, setDraft, capId, setCapId, onReview, blocked, busy }: Props) {
  const s = useStyles();
  const { colors } = useTheme();
  const toast = useToast();
  const [suggesting, setSuggesting] = useState(false);
  const [hint, setHint] = useState<string | null>(null);
  const draftRef = useRef(draft);
  draftRef.current = draft;
  const mic = useSpeak((text) => { const d = draftRef.current.trim(); setDraft(d ? `${d} ${text}` : text); });
  const caps: Cap[] = view.intent_control?.capabilities || [];
  const listed = caps.filter((c) => c.operation_id !== "record_player_action");
  const record = caps.find((c) => c.operation_id === "record_player_action");
  const pick = (c: Cap) => {
    Haptics.selectionAsync().catch(() => {});
    if (capId === c.capability_id) { setCapId(""); return; }
    setCapId(c.capability_id); setDraft(c.authored_intention || draft); setHint(null);
  };
  const suggest = async () => {
    setSuggesting(true);
    try {
      const data = await api<{ capability_id: string; reason: string }>(`/ww/campaigns/${cid}/suggest`, { method: "POST", timeout: 60000 });
      const c = listed.find((x) => x.capability_id === data.capability_id);
      if (c) { setCapId(c.capability_id); setDraft(c.authored_intention || draft); setHint(data.reason); }
    } catch (e) { toast(errMsg(e), "error"); } finally { setSuggesting(false); }
  };
  const selected = listed.find((c) => c.capability_id === capId);
  const canReview = !blocked && !!draft.trim() && (!!selected || !!record);

  return (
    <View style={s.dock} testID="story-decisions">
      {!!hint && (
        <Animated.View entering={FadeIn} style={s.hint} testID="ai-suggest-reason">
          <Feather name="star" size={12} color={colors.arcane} />
          <Text style={s.hintText} numberOfLines={3}>AI suggestion · you still review it: {hint}</Text>
          <Pressable onPress={() => setHint(null)} hitSlop={10} testID="ai-suggest-dismiss"><Feather name="x" size={14} color={colors.muted} /></Pressable>
        </Animated.View>
      )}
      <ScrollView horizontal showsHorizontalScrollIndicator={false} keyboardShouldPersistTaps="handled" contentContainerStyle={s.chips} style={s.chipRow} testID="listed-actions">
        {listed.length > 0 && (
          <Pressable hitSlop={{ top: 4, bottom: 4 }} onPress={suggest} disabled={suggesting || blocked} style={[s.chip, s.suggest, (suggesting || blocked) && { opacity: 0.5 }]} testID="ai-suggest-button" accessibilityLabel="Suggest a listed action with AI">
            {suggesting ? <ActivityIndicator size="small" color={colors.arcane} /> : <Feather name="star" size={13} color={colors.arcane} />}
            <Text style={[s.chipText, { color: colors.arcane }]}>{suggesting ? "Thinking" : "Suggest"}</Text>
          </Pressable>
        )}
        {listed.map((c) => {
          const on = capId === c.capability_id;
          return (
            <Pressable key={c.capability_id} hitSlop={{ top: 4, bottom: 4 }} onPress={() => pick(c)} disabled={blocked} style={[s.chip, on && s.chipOn, blocked && { opacity: 0.5 }]}
              testID={`listed-action-${c.action?.action_id || c.capability_id.slice(4, 14)}`}>
              {on && <Feather name="check" size={13} color={colors.brandPrimary} />}
              <Text style={[s.chipText, on && { color: colors.brandPrimary }]} numberOfLines={1}>{c.title}</Text>
            </Pressable>
          );
        })}
        {!listed.length && <Text style={s.none}>No listed actions here. Your words are recorded as intent.</Text>}
      </ScrollView>
      <View style={s.inputRow}>
        <Pressable onPress={mic.toggle} disabled={blocked || mic.state === "transcribing"} testID="composer-mic-button"
          accessibilityLabel={mic.state === "recording" ? "Stop recording" : "Speak your response"}
          style={({ pressed }) => [s.mic, mic.state === "recording" && s.micOn, (blocked || mic.state === "transcribing") && { opacity: 0.5 }, pressed && { transform: [{ scale: 0.95 }] }]}>
          {mic.state === "transcribing" ? <ActivityIndicator size="small" color={colors.brandPrimary} />
            : <Feather name={mic.state === "recording" ? "square" : "mic"} size={18} color={mic.state === "recording" ? colors.error : colors.onSurface} />}
        </Pressable>
        <TextInput
          value={draft} onChangeText={setDraft} multiline maxLength={4096} editable={!blocked}
          placeholder={selected ? "Edit your words…" : "Describe what you say or attempt…"} placeholderTextColor={colors.muted}
          style={s.input} testID="composer-textarea"
        />
        <Pressable onPress={onReview} disabled={!canReview || busy} testID="composer-review-button" accessibilityLabel="Review attempt"
          style={({ pressed }) => [s.send, (!canReview || busy) && { opacity: 0.4 }, pressed && { transform: [{ scale: 0.95 }] }]}>
          {busy ? <ActivityIndicator size="small" color={colors.onBrandPrimary} /> : <Feather name="arrow-up" size={20} color={colors.onBrandPrimary} />}
        </Pressable>
      </View>
      <Text style={s.caption} testID="composer-mode-caption" numberOfLines={1}>
        {mic.state === "recording" ? "Recording · tap stop when you are done" : mic.state === "transcribing" ? "Writing it down…" : selected ? `Listed attempt · ${selected.title} · the engine may still refuse it` : "Own words · recorded as unresolved intent"}
      </Text>
      {mic.sheet}
    </View>
  );
}

const useStyles = makeStyles((c, f) => ({
  dock: { backgroundColor: c.surfaceSecondary, borderTopWidth: 1, borderTopColor: c.brandLine, paddingTop: 4, gap: 2 },
  hint: { flexDirection: "row", alignItems: "flex-start", gap: 8, marginHorizontal: 16, marginTop: 8, padding: 10, borderRadius: 4, backgroundColor: c.arcaneSoft, borderWidth: 1, borderColor: c.border },
  hintText: { flex: 1, fontFamily: f.ui, fontSize: 12, lineHeight: 17, color: c.arcane },
  chipRow: { height: 56, flexGrow: 0 },
  chips: { gap: 8, paddingHorizontal: 16, alignItems: "center" },
  chip: { height: 36, flexShrink: 0, flexDirection: "row", alignItems: "center", gap: 6, paddingHorizontal: 12, borderWidth: 1, borderColor: c.border, borderRadius: 2, backgroundColor: c.surfaceTertiary, maxWidth: 260 },
  chipOn: { borderColor: c.brandPrimary, backgroundColor: c.brandSoft },
  suggest: { borderColor: c.arcane, backgroundColor: c.arcaneSoft },
  chipText: { fontFamily: f.uiMedium, fontSize: 13, color: c.onSurface },
  none: { fontFamily: f.ui, fontSize: 12, color: c.muted },
  inputRow: { flexDirection: "row", alignItems: "flex-end", gap: 10, paddingHorizontal: 16 },
  input: { flex: 1, minHeight: 48, maxHeight: 132, borderWidth: 1, borderColor: c.border, borderRadius: 4, backgroundColor: c.surface, paddingHorizontal: 14, paddingTop: 12, paddingBottom: 12, color: c.onSurface, fontFamily: f.prose, fontSize: 17, lineHeight: 23, textAlignVertical: "top" },
  mic: { width: 48, height: 48, borderRadius: 4, borderWidth: 1, borderColor: c.border, backgroundColor: c.surface, alignItems: "center", justifyContent: "center" },
  micOn: { borderColor: c.error },
  send: { width: 48, height: 48, borderRadius: 4, backgroundColor: c.brandPrimary, alignItems: "center", justifyContent: "center" },
  caption: { fontFamily: f.mono, fontSize: 9.5, letterSpacing: 1, textTransform: "uppercase", color: c.muted, paddingHorizontal: 16, paddingTop: 6 },
}));
