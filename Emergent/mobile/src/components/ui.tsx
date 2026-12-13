import { ReactNode } from "react";
import {
  ActivityIndicator, Modal, Pressable, PressableProps, StyleProp, Text, TextInput, TextInputProps, TextStyle, View, ViewStyle,
} from "react-native";
import { useRouter } from "expo-router";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { Feather } from "@react-native-vector-icons/feather";
import * as Haptics from "expo-haptics";

import { makeStyles, useTheme } from "@/src/theme";

type IconName = React.ComponentProps<typeof Feather>["name"];

export function Label({ children, color, style, testID }: { children: ReactNode; color?: string; style?: StyleProp<TextStyle>; testID?: string }) {
  const s = useStyles();
  return <Text style={[s.label, color ? { color } : null, style]} testID={testID}>{children}</Text>;
}

export function Heading({ children, size = 28, style, testID, lines }: { children: ReactNode; size?: number; style?: StyleProp<TextStyle>; testID?: string; lines?: number }) {
  const s = useStyles();
  return <Text style={[s.heading, { fontSize: size, lineHeight: Math.round(size * 1.18) }, style]} testID={testID} numberOfLines={lines}>{children}</Text>;
}

export function Prose({ children, style, testID, muted }: { children: ReactNode; style?: StyleProp<TextStyle>; testID?: string; muted?: boolean }) {
  const s = useStyles();
  return <Text style={[s.prose, muted && s.proseMuted, style]} testID={testID}>{children}</Text>;
}

export function Body({ children, style, testID, muted, lines }: { children: ReactNode; style?: StyleProp<TextStyle>; testID?: string; muted?: boolean; lines?: number }) {
  const s = useStyles();
  return <Text style={[s.body, muted && s.bodyMuted, style]} testID={testID} numberOfLines={lines}>{children}</Text>;
}

type BtnProps = {
  title: string; onPress?: () => void; variant?: "primary" | "outline" | "ghost" | "danger" | "arcane";
  disabled?: boolean; loading?: boolean; icon?: IconName; testID?: string; small?: boolean; style?: StyleProp<ViewStyle>; full?: boolean;
};

export function Btn({ title, onPress, variant = "primary", disabled, loading, icon, testID, small, style, full }: BtnProps) {
  const s = useStyles();
  const { colors } = useTheme();
  const fg = variant === "primary" ? colors.onBrandPrimary : variant === "danger" ? colors.error : variant === "arcane" ? colors.arcane : variant === "ghost" ? colors.onSurfaceSecondary : colors.onSurface;
  return (
    <Pressable
      testID={testID}
      accessibilityRole="button"
      disabled={disabled || loading}
      onPress={() => { Haptics.selectionAsync().catch(() => {}); onPress?.(); }}
      style={({ pressed }) => [
        s.btn, small && s.btnSmall, full && { alignSelf: "stretch" },
        variant === "primary" && s.btnPrimary, variant === "outline" && s.btnOutline, variant === "arcane" && s.btnArcane,
        variant === "danger" && s.btnDanger,
        (disabled || loading) && { opacity: 0.45 }, pressed && { transform: [{ scale: 0.98 }], opacity: 0.85 }, style,
      ]}>
      {loading ? <ActivityIndicator size="small" color={fg} /> : icon ? <Feather name={icon} size={small ? 14 : 16} color={fg} /> : null}
      <Text style={[s.btnText, small && s.btnTextSmall, { color: fg }]} numberOfLines={1}>{title}</Text>
    </Pressable>
  );
}

export function IconBtn({ icon, onPress, testID, label, color }: { icon: IconName; onPress: () => void; testID: string; label: string; color?: string }) {
  const s = useStyles();
  const { colors } = useTheme();
  return (
    <Pressable testID={testID} accessibilityLabel={label} hitSlop={6} onPress={onPress}
      style={({ pressed }) => [s.iconBtn, pressed && { opacity: 0.6 }]}>
      <Feather name={icon} size={20} color={color || colors.onSurface} />
    </Pressable>
  );
}

export function Card({ children, style, testID, frame = true }: { children: ReactNode; style?: StyleProp<ViewStyle>; testID?: string; frame?: boolean }) {
  const s = useStyles();
  return <View style={[s.card, frame && s.frame, style]} testID={testID}>{children}</View>;
}

export function Choice({ active, title, body, onPress, testID, disabled, right }: { active?: boolean; title: string; body?: string; onPress: () => void; testID?: string; disabled?: boolean; right?: ReactNode }) {
  const s = useStyles();
  const { colors } = useTheme();
  return (
    <Pressable testID={testID} disabled={disabled} onPress={() => { Haptics.selectionAsync().catch(() => {}); onPress(); }}
      style={({ pressed }) => [s.choice, active && s.choiceActive, disabled && { opacity: 0.45 }, pressed && { transform: [{ scale: 0.99 }] }]}>
      <View style={[s.radio, active && { borderColor: colors.brandPrimary }]}>{active && <View style={s.radioDot} />}</View>
      <View style={{ flex: 1 }}>
        <Text style={s.choiceTitle}>{title}</Text>
        {!!body && <Text style={s.choiceBody}>{body}</Text>}
      </View>
      {right}
    </Pressable>
  );
}

export function Field({ label, hint, style, ...rest }: TextInputProps & { label: string; hint?: string }) {
  const s = useStyles();
  const { colors } = useTheme();
  return (
    <View style={{ gap: 6 }}>
      <Label>{label}</Label>
      <TextInput placeholderTextColor={colors.muted} style={[s.input, rest.multiline && s.inputMulti, style]} {...rest} />
      {!!hint && <Text style={s.hint}>{hint}</Text>}
    </View>
  );
}

export function Chip({ label, active, onPress, testID }: { label: string; active?: boolean; onPress: () => void; testID?: string }) {
  const s = useStyles();
  return (
    <Pressable testID={testID} onPress={onPress} hitSlop={{ top: 4, bottom: 4 }} style={[s.chip, active && s.chipActive]}>
      <Text style={[s.chipText, active && s.chipTextActive]} numberOfLines={1}>{label}</Text>
    </Pressable>
  );
}

export function Switchy({ on, onToggle, testID }: { on: boolean; onToggle: () => void; testID?: string }) {
  const s = useStyles();
  return (
    <Pressable testID={testID} onPress={onToggle} accessibilityRole="switch" accessibilityState={{ checked: on }} style={[s.switch, on && s.switchOn]} hitSlop={8}>
      <View style={[s.knob, on && s.knobOn]} />
    </Pressable>
  );
}

export function Check({ on, onToggle, label, testID }: { on: boolean; onToggle: () => void; label: string; testID?: string }) {
  const s = useStyles();
  const { colors } = useTheme();
  return (
    <Pressable testID={testID} onPress={onToggle} style={s.checkRow} accessibilityRole="checkbox" accessibilityState={{ checked: on }}>
      <View style={[s.checkBox, on && { backgroundColor: colors.brandPrimary, borderColor: colors.brandPrimary }]}>
        {on && <Feather name="check" size={14} color={colors.onBrandPrimary} />}
      </View>
      <Text style={s.checkText}>{label}</Text>
    </Pressable>
  );
}

// Sticky, safe-area aware header for stack screens.
export function ScreenHeader({ eyebrow, title, right, testID, onBack }: { eyebrow?: string; title?: string; right?: ReactNode; testID?: string; onBack?: () => void }) {
  const s = useStyles();
  const insets = useSafeAreaInsets();
  const router = useRouter();
  const back = onBack || (() => (router.canGoBack() ? router.back() : router.replace("/library")));
  return (
    <View style={[s.header, { paddingTop: insets.top + 4 }]} testID={testID}>
      <IconBtn icon="arrow-left" onPress={back} testID="header-back-button" label="Back" />
      <View style={{ flex: 1, minWidth: 0 }}>
        {!!eyebrow && <Label style={{ fontSize: 10 }}>{eyebrow}</Label>}
        {!!title && <Text style={s.headerTitle} numberOfLines={1}>{title}</Text>}
      </View>
      {right}
    </View>
  );
}

export function Sheet({ visible, onClose, children, testID, dismissable = true }: { visible: boolean; onClose: () => void; children: ReactNode; testID?: string; dismissable?: boolean }) {
  const s = useStyles();
  const insets = useSafeAreaInsets();
  return (
    <Modal visible={visible} transparent animationType="slide" onRequestClose={() => { if (dismissable) onClose(); }} statusBarTranslucent>
      <View style={s.sheetRoot}>
        <Pressable style={s.scrim} onPress={() => dismissable && onClose()} testID={testID ? `${testID}-scrim` : undefined} />
        <View style={[s.sheet, { paddingBottom: insets.bottom + 16 }]} testID={testID}>
          <View style={s.grabber} />
          {children}
        </View>
      </View>
    </Modal>
  );
}

export function Loading({ text, testID }: { text: string; testID?: string }) {
  const s = useStyles();
  const { colors } = useTheme();
  return (
    <View style={s.center} testID={testID}>
      <ActivityIndicator color={colors.brandPrimary} />
      <Label style={{ marginTop: 12, textAlign: "center" }}>{text}</Label>
    </View>
  );
}

export function ErrorBlock({ text, onRetry, testID }: { text: string; onRetry?: () => void; testID?: string }) {
  const s = useStyles();
  const { colors } = useTheme();
  return (
    <View style={s.errorBox} testID={testID}>
      <Feather name="alert-triangle" size={18} color={colors.error} />
      <Text style={s.errorText}>{text}</Text>
      {onRetry && <Btn title="Try again" variant="outline" small onPress={onRetry} testID={testID ? `${testID}-retry` : undefined} />}
    </View>
  );
}

export function Pill({ children, color }: { children: ReactNode; color?: string }) {
  const s = useStyles();
  return <View style={[s.pill, color ? { borderColor: color } : null]}><Text style={[s.pillText, color ? { color } : null]}>{children}</Text></View>;
}

export type { IconName, PressableProps };

const useStyles = makeStyles((c, f) => ({
  label: { fontFamily: f.mono, fontSize: 11, letterSpacing: 2.2, textTransform: "uppercase", color: c.brandPrimary, opacity: 0.92 },
  heading: { fontFamily: f.heading, color: c.onSurface },
  prose: { fontFamily: f.prose, fontSize: 18, lineHeight: 27, color: c.onSurface },
  proseMuted: { color: c.onSurfaceSecondary },
  body: { fontFamily: f.ui, fontSize: 15, lineHeight: 21, color: c.onSurface },
  bodyMuted: { color: c.onSurfaceSecondary, fontSize: 14, lineHeight: 20 },
  btn: { minHeight: 48, paddingHorizontal: 18, borderRadius: 4, flexDirection: "row", alignItems: "center", justifyContent: "center", gap: 8 },
  btnSmall: { minHeight: 40, paddingHorizontal: 12 },
  btnPrimary: { backgroundColor: c.brandPrimary, borderWidth: 1, borderColor: c.brandPrimary, shadowColor: "#000", shadowOpacity: 0.45, shadowRadius: 14, shadowOffset: { width: 0, height: 8 }, elevation: 4 },
  btnOutline: { borderWidth: 1, borderColor: c.border, backgroundColor: c.surfaceSecondary },
  btnArcane: { borderWidth: 1, borderColor: c.arcane, backgroundColor: c.arcaneSoft },
  btnDanger: { borderWidth: 1, borderColor: c.border },
  btnText: { fontFamily: f.uiBold, fontSize: 15, letterSpacing: 0.4 },
  btnTextSmall: { fontSize: 13 },
  iconBtn: { width: 44, height: 44, alignItems: "center", justifyContent: "center" },
  card: { backgroundColor: c.surfaceSecondary, borderRadius: 4, padding: 16 },
  frame: { borderWidth: 1, borderColor: c.brandLine, shadowColor: "#000", shadowOpacity: 0.55, shadowRadius: 24, shadowOffset: { width: 0, height: 14 }, elevation: 6 },
  choice: { flexDirection: "row", alignItems: "flex-start", gap: 12, padding: 14, borderWidth: 1, borderColor: c.border, borderRadius: 4, backgroundColor: c.surfaceSecondary, minHeight: 48 },
  choiceActive: { borderColor: c.brandPrimary, backgroundColor: c.brandSoft },
  radio: { width: 18, height: 18, borderRadius: 9, borderWidth: 1.5, borderColor: c.muted, marginTop: 2, alignItems: "center", justifyContent: "center" },
  radioDot: { width: 8, height: 8, borderRadius: 4, backgroundColor: c.brandPrimary },
  choiceTitle: { fontFamily: f.uiMedium, fontSize: 15, color: c.onSurface, lineHeight: 20 },
  choiceBody: { fontFamily: f.ui, fontSize: 13, color: c.onSurfaceSecondary, lineHeight: 18, marginTop: 4 },
  input: { minHeight: 48, borderWidth: 1, borderColor: c.border, backgroundColor: c.surfaceSecondary, borderRadius: 4, paddingHorizontal: 14, paddingVertical: 12, color: c.onSurface, fontFamily: f.ui, fontSize: 16 },
  inputMulti: { minHeight: 96, textAlignVertical: "top", fontFamily: f.prose, fontSize: 17 },
  hint: { fontFamily: f.ui, fontSize: 12, color: c.muted, lineHeight: 17 },
  chip: { height: 36, paddingHorizontal: 14, borderRadius: 2, borderWidth: 1, borderColor: c.border, justifyContent: "center", flexShrink: 0 },
  chipActive: { borderColor: c.brandPrimary, backgroundColor: c.brandSoft },
  chipText: { fontFamily: f.mono, fontSize: 11, letterSpacing: 1.6, textTransform: "uppercase", color: c.muted },
  chipTextActive: { color: c.brandPrimary },
  switch: { width: 46, height: 28, borderRadius: 14, backgroundColor: c.surfaceTertiary, borderWidth: 1, borderColor: c.border, padding: 3 },
  switchOn: { backgroundColor: c.brandPrimary, borderColor: c.brandPrimary },
  knob: { width: 20, height: 20, borderRadius: 10, backgroundColor: c.onSurfaceSecondary },
  knobOn: { transform: [{ translateX: 18 }], backgroundColor: c.onBrandPrimary },
  checkRow: { flexDirection: "row", alignItems: "center", gap: 12, minHeight: 44 },
  checkBox: { width: 22, height: 22, borderRadius: 2, borderWidth: 1.5, borderColor: c.muted, alignItems: "center", justifyContent: "center" },
  checkText: { flex: 1, fontFamily: f.ui, fontSize: 14, color: c.onSurface, lineHeight: 19 },
  header: { flexDirection: "row", alignItems: "center", gap: 4, paddingHorizontal: 6, paddingBottom: 8, backgroundColor: c.surface, borderBottomWidth: 1, borderBottomColor: c.divider },
  headerTitle: { fontFamily: f.heading, fontSize: 18, color: c.onSurface, marginTop: 2 },
  sheetRoot: { flex: 1, justifyContent: "flex-end" },
  scrim: { ...({ position: "absolute", top: 0, left: 0, right: 0, bottom: 0 } as const), backgroundColor: c.scrim },
  sheet: { backgroundColor: c.surfaceSecondary, borderTopLeftRadius: 8, borderTopRightRadius: 8, borderTopWidth: 1, borderColor: c.brandLine, paddingHorizontal: 20, paddingTop: 8, maxHeight: "88%" },
  grabber: { alignSelf: "center", width: 40, height: 4, borderRadius: 2, backgroundColor: c.border, marginBottom: 12 },
  center: { flex: 1, alignItems: "center", justifyContent: "center", padding: 32 },
  errorBox: { borderWidth: 1, borderColor: c.border, borderLeftWidth: 3, borderLeftColor: c.error, padding: 14, gap: 10, borderRadius: 4, backgroundColor: c.surfaceSecondary },
  errorText: { fontFamily: f.ui, fontSize: 14, color: c.onSurface, lineHeight: 20 },
  pill: { borderWidth: 1, borderColor: c.border, borderRadius: 2, paddingHorizontal: 8, paddingVertical: 3, alignSelf: "flex-start" },
  pillText: { fontFamily: f.mono, fontSize: 10, letterSpacing: 1.4, textTransform: "uppercase", color: c.muted },
}));
