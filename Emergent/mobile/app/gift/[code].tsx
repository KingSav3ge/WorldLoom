import { useState } from "react";
import { ScrollView, Text, View } from "react-native";
import { Image } from "expo-image";
import { LinearGradient } from "expo-linear-gradient";
import { useLocalSearchParams, useRouter } from "expo-router";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Feather } from "@react-native-vector-icons/feather";
import Animated, { FadeInDown, ZoomIn } from "react-native-reanimated";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { api, errMsg } from "@/src/api";
import { useAuth } from "@/src/auth";
import { useToast } from "@/src/components/toast";
import { Btn, ErrorBlock, Heading, IconBtn, Label, Loading } from "@/src/components/ui";
import { makeStyles, useTheme } from "@/src/theme";

const length = (m?: number) => (m ? ` · ${m} month${m > 1 ? "s" : ""}` : "");

export default function GiftClaimScreen() {
  const s = useStyles();
  const { colors } = useTheme();
  const insets = useSafeAreaInsets();
  const router = useRouter();
  const toast = useToast();
  const qc = useQueryClient();
  const { user } = useAuth();
  const { code } = useLocalSearchParams<{ code: string }>();
  const [busy, setBusy] = useState(false);
  const g = useQuery({ queryKey: ["gift-public", code], retry: false, queryFn: () => api<any>(`/public/gifts/${code}`) });
  const mine = useQuery({ queryKey: ["gift", code], enabled: !!user, retry: false, queryFn: () => api<any>(`/gifts/${code}`) });
  const own = !!mine.data?.own;
  const back = () => (router.canGoBack() ? router.back() : router.replace(user ? "/library" : "/sign-in"));

  const claim = async () => {
    if (!user) return router.replace("/sign-in");
    setBusy(true);
    try {
      const data = await api<{ title: string }>(`/gifts/${code}/claim`, { method: "POST" });
      toast(`${data.title} is now yours`, "success");
      ["store", "entitlements", "gift"].forEach((k) => qc.invalidateQueries({ queryKey: [k] }));
      g.refetch();
    } catch (e) { toast(errMsg(e), "error"); } finally { setBusy(false); }
  };

  const top = <View style={[s.top, { paddingTop: insets.top + 4 }]}><IconBtn icon="arrow-left" label="Back" onPress={back} testID="header-back-button" /></View>;
  if (g.isError) return <View style={s.root}>{top}<View style={{ padding: 20 }}><ErrorBlock text={errMsg(g.error)} testID="gift-invalid" /></View></View>;
  if (!g.data) return <View style={s.root}>{top}<Loading text="Opening your gift…" /></View>;
  const d = g.data;
  return (
    <View style={s.root} testID="gift-claim-screen">
      {!!d.image && <Image source={{ uri: d.image }} style={s.bg} contentFit="cover" blurRadius={8} />}
      <LinearGradient colors={[colors.scrim, colors.surface]} locations={[0, 0.7]} style={s.bg} />
      {top}
      <ScrollView contentContainerStyle={[s.body, { paddingBottom: insets.bottom + 32 }]}>
        {!!d.image && <Animated.View entering={FadeInDown.duration(500)}><Image source={{ uri: d.image }} style={s.cover} contentFit="cover" testID="gift-cover" /></Animated.View>}
        <Animated.View entering={ZoomIn.delay(200).springify()}><Feather name="gift" size={44} color={colors.brandPrimary} /></Animated.View>
        <Label testID="gift-from">A gift from {d.from}</Label>
        <Heading size={30} style={{ textAlign: "center" }} testID="gift-title">{d.title}{length(d.months)}</Heading>
        {!!d.recipient_name && <Text style={s.text} testID="gift-recipient">For {d.recipient_name}</Text>}
        {!!d.message && <View style={s.quote}><Text style={s.message} testID="gift-message">{d.message}</Text></View>}
        {!!d.description && <Text style={s.desc} testID="gift-description">{d.description}</Text>}
        {d.status === "unclaimed" && !own && <Btn title={busy ? "Claiming…" : user ? "Claim this gift" : "Sign in to claim"} loading={busy} onPress={claim} testID="gift-claim-button" full />}
        {d.status === "unclaimed" && !own && !user && <Text style={s.small} testID="gift-signin-note">New to WorldLoom? You can create a free account on the next screen.</Text>}
        {own && d.status === "unclaimed" && <Text style={s.small} testID="gift-own-note">This is your gift link. Send it to your friend to claim on their account.</Text>}
        {d.status !== "unclaimed" && <Text style={s.small} testID="gift-status">This gift is {d.status}.</Text>}
        {user && <Btn title="Go to the Library" variant="ghost" onPress={() => router.replace("/library")} testID="gift-library-link" full />}
      </ScrollView>
    </View>
  );
}

const useStyles = makeStyles((c, f) => ({
  root: { flex: 1, backgroundColor: c.surface },
  bg: { position: "absolute", top: 0, left: 0, right: 0, bottom: 0, opacity: 0.9 },
  top: { paddingHorizontal: 6 },
  body: { padding: 24, gap: 16, alignItems: "center" },
  cover: { width: 320, maxWidth: "100%", aspectRatio: 16 / 9, borderRadius: 4, borderWidth: 1, borderColor: c.brandLine },
  text: { fontFamily: f.ui, fontSize: 15, color: c.onSurfaceSecondary },
  quote: { alignSelf: "stretch", borderLeftWidth: 2, borderLeftColor: c.brandPrimary, paddingLeft: 14 },
  message: { fontFamily: f.proseItalic, fontSize: 19, lineHeight: 27, color: c.onSurfaceSecondary },
  desc: { alignSelf: "stretch", fontFamily: f.ui, fontSize: 13, lineHeight: 19, color: c.muted, padding: 14, borderWidth: 1, borderColor: c.brandLine, borderRadius: 4, backgroundColor: c.surfaceSecondary },
  small: { fontFamily: f.ui, fontSize: 13, color: c.muted, textAlign: "center" },
}));
