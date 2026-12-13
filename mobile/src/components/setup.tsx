import { ReactNode } from "react";
import { Pressable, Text, View } from "react-native";
import { Feather } from "@react-native-vector-icons/feather";
import Animated, { FadeInDown } from "react-native-reanimated";

import { Body, Btn, Label } from "@/src/components/ui";
import { makeStyles, useTheme } from "@/src/theme";

export type Mode = "quick" | "guided" | "detailed";
export const MODES: { id: Mode; label: string; icon: React.ComponentProps<typeof Feather>["name"]; blurb: string }[] = [
  { id: "quick", label: "Quick", icon: "zap", blurb: "A name and the defaults. Start in under a minute." },
  { id: "guided", label: "Guided", icon: "compass", blurb: "One step at a time, with a note on what each choice changes." },
  { id: "detailed", label: "Detailed", icon: "list", blurb: "Every field on one page." },
];

export function ModePicker({ onPick }: { onPick: (m: Mode) => void }) {
  const s = useStyles();
  const { colors } = useTheme();
  return (
    <View style={{ gap: 12 }} testID="creation-mode-picker">
      <Label>How do you want to set up?</Label>
      {MODES.map((m, i) => (
        <Animated.View key={m.id} entering={FadeInDown.delay(i * 70).duration(360)}>
          <Pressable onPress={() => onPick(m.id)} testID={`creation-mode-${m.id}`} style={({ pressed }) => [s.mode, pressed && { transform: [{ scale: 0.98 }], borderColor: colors.brandPrimary }]}>
            <View style={s.modeIcon}><Feather name={m.icon} size={18} color={colors.brandPrimary} /></View>
            <View style={{ flex: 1, gap: 3 }}>
              <View style={{ flexDirection: "row", alignItems: "center", gap: 8 }}>
                <Text style={s.modeTitle}>{m.label}</Text>
                {m.id === "guided" && <Text style={s.rec}>Recommended</Text>}
              </View>
              <Text style={s.modeBlurb}>{m.blurb}</Text>
            </View>
            <Feather name="chevron-right" size={18} color={colors.muted} />
          </Pressable>
        </Animated.View>
      ))}
    </View>
  );
}

export function StepBar({ step, total, title }: { step: number; total: number; title: string }) {
  const s = useStyles();
  return (
    <View style={{ gap: 10 }}>
      <View style={s.bars}>{Array.from({ length: total }).map((_, i) => <View key={i} style={[s.bar, i <= step && s.barOn]} />)}</View>
      <Label testID="guided-step-label">Step {step + 1} of {total} · {title}</Label>
    </View>
  );
}

export function PendingBox({ title, busy, onRetry, onDiscard, testID }: { title: string; busy: boolean; onRetry: () => void; onDiscard: () => void; testID: string }) {
  const s = useStyles();
  return (
    <View style={s.pending} testID={testID}>
      <Text style={s.modeTitle}>{title}</Text>
      <Body muted>Retry the same request to recover its campaign. Nothing new will be created.</Body>
      <Btn title="Check / retry saved request" onPress={onRetry} loading={busy} testID={`${testID}-retry`} full />
      <Btn title="Discard" variant="ghost" onPress={onDiscard} testID={`${testID}-discard`} full />
    </View>
  );
}

export function Section({ title, children }: { title: string; children: ReactNode }) {
  return <View style={{ gap: 12 }}><Label>{title}</Label>{children}</View>;
}

const useStyles = makeStyles((c, f) => ({
  mode: { flexDirection: "row", alignItems: "center", gap: 14, padding: 16, borderWidth: 1, borderColor: c.brandLine, borderRadius: 4, backgroundColor: c.surfaceSecondary, minHeight: 72 },
  modeIcon: { width: 40, height: 40, borderRadius: 2, borderWidth: 1, borderColor: c.border, alignItems: "center", justifyContent: "center", backgroundColor: c.surfaceTertiary },
  modeTitle: { fontFamily: f.heading, fontSize: 19, color: c.onSurface },
  modeBlurb: { fontFamily: f.ui, fontSize: 13, color: c.onSurfaceSecondary, lineHeight: 18 },
  rec: { fontFamily: f.mono, fontSize: 9, letterSpacing: 1.2, textTransform: "uppercase", color: c.brandPrimary },
  bars: { flexDirection: "row", gap: 4 },
  bar: { flex: 1, height: 3, backgroundColor: c.border, borderRadius: 2 },
  barOn: { backgroundColor: c.brandPrimary },
  pending: { gap: 12, padding: 16, borderWidth: 1, borderColor: c.brandLine, borderRadius: 4, backgroundColor: c.surfaceSecondary },
}));
