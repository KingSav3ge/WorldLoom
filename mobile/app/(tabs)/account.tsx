import { useState } from "react";
import { Pressable, ScrollView, Text, View } from "react-native";
import { useRouter } from "expo-router";
import { useQuery } from "@tanstack/react-query";
import { Feather } from "@react-native-vector-icons/feather";
import { KeyboardAwareScrollView } from "react-native-keyboard-controller";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { api } from "@/src/api";
import { useAuth } from "@/src/auth";
import { Body, Btn, Card, Field, Label, Sheet } from "@/src/components/ui";
import { makeStyles, useTheme } from "@/src/theme";

type Icon = React.ComponentProps<typeof Feather>["name"];
const LINKS: [Icon, string, string, string][] = [
  ["shopping-bag", "Store", "Campaigns, voices, the Narrator Plan and gifts", "/store"],
  ["credit-card", "Billing", "Plan, invoices, gifts you bought, email preferences", "/billing"],
  ["dollar-sign", "Creator payouts", "Get paid for campaigns assigned to you", "/creator"],
  ["grid", "Marketplace", "Community campaigns · coming later", "/marketplace"],
];

export default function AccountScreen() {
  const s = useStyles();
  const { colors } = useTheme();
  const insets = useSafeAreaInsets();
  const router = useRouter();
  const { user, signOut } = useAuth();
  const [gift, setGift] = useState(false);
  const [code, setCode] = useState("");
  const status = useQuery({ queryKey: ["ww-status"], queryFn: () => api<{ ready: boolean; build?: { edition: string; classification?: string } }>("/ww/status") });
  const build = status.data?.build;
  // Accept a full gift link or just its code.
  const giftCode = code.trim().split("/").filter(Boolean).pop() || "";

  return (
    <View style={s.root} testID="account-screen">
      <View style={[s.header, { paddingTop: insets.top + 8 }]}><Text style={s.title}>Account</Text></View>
      <ScrollView contentContainerStyle={s.body}>
        <Card style={{ gap: 6 }}>
          <Label>Signed in</Label>
          <Text style={s.name} testID="account-name">{user?.name || "Player"}</Text>
          <Body muted testID="account-email">{user?.email}</Body>
          {user?.role === "admin" && <Label style={{ marginTop: 4 }}>Game Master</Label>}
        </Card>

        <View style={s.menu}>
          {LINKS.map(([icon, label, sub, href]) => (
            <Pressable key={href} onPress={() => router.push(href as any)} style={({ pressed }) => [s.row, pressed && { backgroundColor: colors.surfaceTertiary }]} testID={`account-link-${href.slice(1)}`}>
              <View style={s.icon}><Feather name={icon} size={18} color={colors.brandPrimary} /></View>
              <View style={{ flex: 1 }}><Text style={s.rowTitle}>{label}</Text><Text style={s.rowSub}>{sub}</Text></View>
              <Feather name="chevron-right" size={18} color={colors.muted} />
            </Pressable>
          ))}
          <Pressable onPress={() => setGift(true)} style={({ pressed }) => [s.row, s.rowLast, pressed && { backgroundColor: colors.surfaceTertiary }]} testID="account-link-gift">
            <View style={s.icon}><Feather name="gift" size={18} color={colors.brandPrimary} /></View>
            <View style={{ flex: 1 }}><Text style={s.rowTitle}>Open a gift</Text><Text style={s.rowSub}>Paste a gift link someone sent you</Text></View>
            <Feather name="chevron-right" size={18} color={colors.muted} />
          </Pressable>
        </View>

        <Card frame={false} style={s.plain}>
          <Label>Engine</Label>
          <Body testID="account-engine-edition">{build ? `WorldLoom ${build.edition} · ${build.classification?.replace("_", "-")}` : status.isError ? "Engine unavailable" : "Checking…"}</Body>
          <Body muted>Fulcrum Engine · T!DEMarch Studios. Gameplay comes only from the engine; AI narrates committed results and suggests listed actions.</Body>
        </Card>
        <Btn title="Sign out" variant="outline" icon="log-out" onPress={signOut} testID="account-sign-out-button" full />
      </ScrollView>

      <Sheet visible={gift} onClose={() => setGift(false)} testID="gift-code-sheet">
        <KeyboardAwareScrollView bottomOffset={24} keyboardShouldPersistTaps="handled" contentContainerStyle={{ gap: 14 }}>
          <Label>Open a gift</Label>
          <Field label="Gift link or code" value={code} onChangeText={setCode} autoCapitalize="none" autoCorrect={false} placeholder="https://…/gift/abc123" testID="gift-code-input" />
          <Btn title="Open gift" disabled={!giftCode} onPress={() => { setGift(false); router.push(`/gift/${giftCode}`); }} testID="gift-code-open" full />
        </KeyboardAwareScrollView>
      </Sheet>
    </View>
  );
}

const useStyles = makeStyles((c, f) => ({
  root: { flex: 1, backgroundColor: c.surface },
  header: { backgroundColor: c.surface, borderBottomWidth: 1, borderBottomColor: c.divider, paddingBottom: 10 },
  title: { fontFamily: f.heading, fontSize: 28, color: c.onSurface, paddingHorizontal: 20 },
  body: { padding: 20, gap: 16, paddingBottom: 32 },
  name: { fontFamily: f.heading, fontSize: 24, color: c.onSurface },
  plain: { gap: 8, borderWidth: 1, borderColor: c.border },
  menu: { borderWidth: 1, borderColor: c.border, borderRadius: 4, backgroundColor: c.surfaceSecondary, overflow: "hidden" },
  row: { flexDirection: "row", alignItems: "center", gap: 14, paddingHorizontal: 14, paddingVertical: 12, minHeight: 64, borderBottomWidth: 1, borderBottomColor: c.divider },
  rowLast: { borderBottomWidth: 0 },
  icon: { width: 36, height: 36, borderRadius: 2, borderWidth: 1, borderColor: c.border, alignItems: "center", justifyContent: "center", backgroundColor: c.surfaceTertiary },
  rowTitle: { fontFamily: f.uiMedium, fontSize: 15, color: c.onSurface },
  rowSub: { fontFamily: f.ui, fontSize: 12, color: c.muted, marginTop: 2 },
}));
