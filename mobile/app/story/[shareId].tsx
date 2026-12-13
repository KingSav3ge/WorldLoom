import { Text, View } from "react-native";
import { Image } from "expo-image";
import { LinearGradient } from "expo-linear-gradient";
import { useLocalSearchParams, useRouter } from "expo-router";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Feather } from "@react-native-vector-icons/feather";
import Animated, { FadeIn } from "react-native-reanimated";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { api, errMsg, fileUrl } from "@/src/api";
import { useAuth } from "@/src/auth";
import { useToast } from "@/src/components/toast";
import { Btn, IconBtn, Label, Loading } from "@/src/components/ui";
import { makeStyles, SkinProvider, useTheme } from "@/src/theme";

export default function StorybookScreen() {
  const { shareId } = useLocalSearchParams<{ shareId: string }>();
  const b = useQuery({
    queryKey: ["story", shareId], retry: false, queryFn: () => api<any>(`/public/stories/${shareId}`),
    refetchInterval: (q) => (q.state.data?.mode === "live" ? 20000 : false),
  });
  return <SkinProvider skin={b.data?.theme}><Storybook shareId={shareId} b={b} /></SkinProvider>;
}

function Storybook({ shareId, b }: { shareId: string; b: any }) {
  const s = useStyles();
  const { colors } = useTheme();
  const insets = useSafeAreaInsets();
  const router = useRouter();
  const { user } = useAuth();
  const back = () => (router.canGoBack() ? router.back() : router.replace(user ? "/library" : "/sign-in"));
  const top = <View style={[s.top, { paddingTop: insets.top + 4 }]}><IconBtn icon="arrow-left" label="Back" onPress={back} testID="header-back-button" /></View>;

  if (b.isError) return (
    <View style={s.root} testID="story-unavailable">{top}
      <View style={s.center}><Text style={s.h1}>This storybook has been closed.</Text><Text style={s.sub}>The author is no longer sharing it.</Text></View>
    </View>
  );
  if (!b.data) return <View style={s.root}>{top}<Loading text="Binding the pages…" /></View>;
  const d = b.data;
  return (
    <View style={s.root} testID="storybook-screen">
      <Animated.ScrollView contentContainerStyle={{ paddingBottom: insets.bottom + 48 }}>
        <View style={s.cover} testID="story-cover">
          <Image source={{ uri: d.cover_image }} style={s.coverImg} contentFit="cover" />
          <LinearGradient colors={["transparent", colors.scrim, colors.surface]} locations={[0, 0.55, 1]} style={s.coverImg} />
          <View style={[s.coverBody, { paddingTop: insets.top + 64 }]}>
            {!!d.portrait_url && <Image source={{ uri: fileUrl(d.portrait_url)! }} style={s.portrait} contentFit="cover" testID="story-portrait" />}
            <Label style={{ textAlign: "center" }}>{d.campaign_title}</Label>
            <Text style={s.h1} testID="story-title">{d.title}</Text>
            <Text style={s.sub}>The chronicle of {d.character?.name}</Text>
            <Text style={s.meta}>{d.turns} {d.turns === 1 ? "turn" : "turns"} · {d.mode === "live" ? "live, updated as they play" : `snapshot from ${new Date(d.shared_at).toLocaleDateString()}`}</Text>
            {d.mode === "live" && user && <Follow shareId={shareId} />}
          </View>
        </View>
        <View style={s.main}>
          {(d.chapters || []).map((c: any, ci: number) => (
            <View key={ci} style={{ gap: 28 }} testID={`story-chapter-${ci}`}>
              <View style={{ alignItems: "center", gap: 8 }}>
                <Text style={s.chapter}>{c.title}</Text>
                <View style={s.rule} />
              </View>
              {c.entries.map((e: any) => e.kind === "npc_action" ? (
                <Text key={e.id} style={s.npc} testID={`story-npc-${e.id}`}><Text style={{ color: colors.brandPrimary }}>{e.actor}  </Text>{e.text}</Text>
              ) : (
                <Animated.View key={e.id} entering={FadeIn.duration(400)} style={{ gap: 12 }} testID={`story-entry-${e.id}`}>
                  {!!e.declaration && <Text style={s.decl}>“{e.declaration}”</Text>}
                  {!!e.image_url && <Image source={{ uri: fileUrl(e.image_url)! }} style={s.image} contentFit="cover" testID={`story-image-${e.id}`} />}
                  <Label style={{ fontSize: 10 }}>Engine result</Label>
                  <Text style={s.text}>{e.text}</Text>
                  {!!e.narration && <Text style={s.narr}><Text style={{ color: colors.arcane }}>AI narration  </Text>{e.narration}</Text>}
                </Animated.View>
              ))}
            </View>
          ))}
          <View style={s.footer}><Feather name="feather" size={12} color={colors.brandPrimary} /><Text style={s.meta}>Recorded by the Fulcrum Engine · WorldLoom</Text></View>
        </View>
      </Animated.ScrollView>
      <View style={[s.float, { top: insets.top + 4 }]}><IconBtn icon="arrow-left" label="Back" onPress={back} testID="story-back-button" /></View>
    </View>
  );
}

function Follow({ shareId }: { shareId: string }) {
  const toast = useToast();
  const qc = useQueryClient();
  const q = useQuery({ queryKey: ["follow", shareId], retry: false, queryFn: () => api<{ following: boolean; can_follow: boolean }>(`/ww/stories/${shareId}/follow`) });
  if (!q.data || !q.data.can_follow) return null;
  const toggle = async () => {
    try {
      const d = await api(`/ww/stories/${shareId}/follow`, { method: q.data!.following ? "DELETE" : "POST" });
      qc.setQueryData(["follow", shareId], d);
      toast(d.following ? "You'll get an email for each new chapter" : "Stopped following", "success");
    } catch (e) { toast(errMsg(e), "error"); }
  };
  return <Btn small variant="outline" icon={q.data.following ? "bell-off" : "bell"} title={q.data.following ? "Following" : "Follow new chapters"} onPress={toggle} testID="story-follow-button" />;
}

const useStyles = makeStyles((c, f) => ({
  root: { flex: 1, backgroundColor: c.surface },
  top: { paddingHorizontal: 6 },
  float: { position: "absolute", left: 6 },
  center: { flex: 1, alignItems: "center", justifyContent: "center", padding: 32, gap: 10 },
  cover: { minHeight: 460, justifyContent: "flex-end" },
  coverImg: { position: "absolute", top: 0, left: 0, right: 0, bottom: 0 },
  coverBody: { alignItems: "center", gap: 10, paddingHorizontal: 24, paddingBottom: 32 },
  portrait: { width: 104, height: 132, borderRadius: 2, borderWidth: 1, borderColor: c.brandLine },
  h1: { fontFamily: f.heading, fontSize: 34, lineHeight: 40, color: c.onSurface, textAlign: "center" },
  sub: { fontFamily: f.proseItalic, fontSize: 18, color: c.onSurfaceSecondary, textAlign: "center" },
  meta: { fontFamily: f.mono, fontSize: 10, letterSpacing: 1, color: c.muted, textAlign: "center" },
  main: { paddingHorizontal: 22, gap: 56 },
  chapter: { fontFamily: f.heading, fontSize: 15, letterSpacing: 3, textTransform: "uppercase", color: c.brandPrimary, textAlign: "center" },
  rule: { width: 72, height: 1, backgroundColor: c.brandLine },
  npc: { fontFamily: f.proseItalic, fontSize: 17, lineHeight: 26, color: c.onSurfaceSecondary, borderLeftWidth: 2, borderLeftColor: c.brandLine, paddingLeft: 14 },
  decl: { fontFamily: f.proseItalic, fontSize: 15, color: c.muted, textAlign: "center" },
  image: { width: "100%", aspectRatio: 3 / 2, borderRadius: 2, borderWidth: 1, borderColor: c.brandLine },
  text: { fontFamily: f.prose, fontSize: 19, lineHeight: 31, color: c.onSurface },
  narr: { fontFamily: f.proseItalic, fontSize: 17, lineHeight: 26, color: c.onSurfaceSecondary },
  footer: { flexDirection: "row", alignItems: "center", justifyContent: "center", gap: 6 },
}));
