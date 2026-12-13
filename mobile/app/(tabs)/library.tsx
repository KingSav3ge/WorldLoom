import { useMemo, useState } from "react";
import { Pressable, RefreshControl, ScrollView, Text, View } from "react-native";
import { Image } from "expo-image";
import { LinearGradient } from "expo-linear-gradient";
import { useRouter } from "expo-router";
import { useQuery } from "@tanstack/react-query";
import { Feather } from "@react-native-vector-icons/feather";
import Animated, { FadeInDown } from "react-native-reanimated";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { api, errMsg } from "@/src/api";
import { CampaignCard, useCampaigns } from "@/src/components/campaigns";
import { Body, Btn, ErrorBlock, Heading, Label, Loading, Prose } from "@/src/components/ui";
import { makeStyles, SkinProvider, useTheme } from "@/src/theme";

type Entry = { id: string; year: number; title: string; description: string; playable?: boolean; opening_date?: string };
type Period = { id: string; name: string; range?: string; entries: Entry[] };
type Hist = { id: string; title: string; summary: string; period?: string; periods: Period[]; launch_capability?: string; readiness?: string };
type Library = {
  historical: Hist[]; rise: { templates: { id: string; title: string; summary?: string; ready?: boolean }[] };
  build?: { edition: string; classification?: string }; refresh?: { state?: string; detail?: string }; covers: { historical: string; rise: string };
};

export default function LibraryScreen() {
  const s = useStyles();
  const { colors } = useTheme();
  const insets = useSafeAreaInsets();
  const lib = useQuery({ queryKey: ["ww-library"], queryFn: () => api<Library>("/ww/library"), retry: 2 });
  const camps = useCampaigns();
  const active = (camps.data || []).filter((c) => c.status === "active");
  const data = lib.data;
  const hyw = data?.historical?.find((c) => c.id === "hundred-years-war");
  const worlds = (data?.historical || []).filter((c) => c.launch_capability === "reference_only");
  const e1415 = useMemo(() => hyw?.periods.flatMap((p) => p.entries).find((e) => e.year === 1415), [hyw]);
  const rise = data?.rise?.templates?.find((t) => t.id === "R00");
  const refreshing = lib.isRefetching || camps.isRefetching;

  return (
    <View style={s.root} testID="library-screen">
      <View style={[s.topBar, { paddingTop: insets.top + 8 }]}>
        <Text style={s.brand}>WorldLoom</Text>
        {data?.build && <Text style={s.build} testID="engine-build-label">{data.build.edition} · {data.build.classification?.replace("_", "-")}</Text>}
      </View>
      <ScrollView contentContainerStyle={s.scroll}
        refreshControl={<RefreshControl refreshing={refreshing} tintColor={colors.brandPrimary} onRefresh={() => { lib.refetch(); camps.refetch(); }} />}>
        <Animated.View entering={FadeInDown.duration(420)} style={s.intro}>
          <Label>The Content Library</Label>
          <Heading size={30}>Choose where your story begins</Heading>
          <Prose muted>Every action you take is checked and recorded by the Fulcrum Engine. AI only helps you read and choose.</Prose>
          {data?.refresh?.state === "failed" && <Text style={s.warn} testID="engine-refresh-warning">The newest engine could not be used ({data.refresh.detail}). Still running the last working version.</Text>}
        </Animated.View>

        <View style={s.section}>
          <View style={s.sectionHead}>
            <Text style={s.sectionTitle}>Your campaigns</Text>
            {active.length > 0 && <Text style={s.count}>{active.length}</Text>}
          </View>
          {camps.isLoading ? <Body muted>Loading your campaigns…</Body> : active.length === 0 ? (
            <View style={s.empty} testID="library-no-campaigns">
              <Feather name="feather" size={18} color={colors.muted} />
              <Body muted style={{ flex: 1 }}>No campaigns yet. Begin one below.</Body>
            </View>
          ) : (
            <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={s.rail} testID="library-campaign-rail">
              {active.map((c, i) => <CampaignCard key={c.campaign_id} c={c} i={i} />)}
            </ScrollView>
          )}
        </View>

        {lib.isLoading && <Loading text="Opening the engine library…" />}
        {lib.isError && <View style={s.pad}><ErrorBlock text={`${errMsg(lib.error, "The engine is starting.")} Pull to refresh in a moment.`} onRetry={() => lib.refetch()} testID="library-engine-error" /></View>}

        {data && (
          <View style={s.section}>
            <Text style={[s.sectionTitle, s.pad]}>Begin a campaign</Text>
            <View style={[s.pad, { gap: 16 }]}>
              {e1415 && hyw && (
                <SkinProvider skin="manuscript">
                  <StartCard i={0} cover={data.covers.historical} testID="start-card-hyw-1415"
                    eyebrow={`${hyw.title.split(":")[0]} · ${e1415.opening_date}`} title={`${e1415.year}: ${e1415.title}`} body={e1415.description}
                    note="Openings include the embarkation quay, Henry V, John of Lancaster and other recorded people."
                    cta="Set up this start" href={`/start/${e1415.id}`} />
                </SkinProvider>
              )}
              {rise && (
                <SkinProvider skin="settlement">
                  <StartCard i={1} cover={data.covers.rise} testID="start-card-rise" eyebrow="The Rise of… You · fictional founding"
                    title={rise.title} body={rise.summary || ""} note="Optional needs profile: hunger, fatigue and Steward Elin's grain relief."
                    cta="Set up a founding" href="/rise" />
                </SkinProvider>
              )}
            </View>
          </View>
        )}

        {hyw && <CenturyReferences campaign={hyw} />}

        {worlds.length > 0 && (
          <View style={[s.section, s.pad, { gap: 12 }]} testID="reference-worlds">
            <Text style={s.sectionTitle}>Worlds in development</Text>
            {worlds.map((w) => (
              <View key={w.id} style={s.worldCard} testID={`reference-world-${w.id}`}>
                <Label style={{ fontSize: 10 }}>{w.period} · not yet playable</Label>
                <Text style={s.worldTitle}>{w.title}</Text>
                <Body muted>{w.summary}</Body>
                {!!w.readiness && <Text style={s.small}>{w.readiness}</Text>}
              </View>
            ))}
          </View>
        )}
      </ScrollView>
    </View>
  );
}

function StartCard({ cover, eyebrow, title, body, note, cta, href, testID, i }: { cover: string; eyebrow: string; title: string; body: string; note: string; cta: string; href: string; testID: string; i: number }) {
  const s = useStyles();
  const { colors } = useTheme();
  const router = useRouter();
  return (
    <Animated.View entering={FadeInDown.delay(120 + i * 90).duration(420)} style={s.start} testID={testID}>
      <View style={s.startImgWrap}>
        <Image source={{ uri: cover }} style={s.startImg} contentFit="cover" transition={300} />
        <LinearGradient colors={["transparent", colors.surfaceSecondary]} style={s.startFade} />
        <View style={s.badge}><Text style={s.badgeText}>Playable on the engine</Text></View>
      </View>
      <View style={s.startBody}>
        <Label style={{ fontSize: 10 }}>{eyebrow}</Label>
        <Heading size={24}>{title}</Heading>
        <Prose muted style={{ fontSize: 17, lineHeight: 25 }}>{body}</Prose>
        <Text style={s.small}>{note}</Text>
        <Btn title={cta} icon="play" onPress={() => router.push(href as any)} testID={`${testID}-begin`} full style={{ marginTop: 6 }} />
      </View>
    </Animated.View>
  );
}

function CenturyReferences({ campaign }: { campaign: Hist }) {
  const s = useStyles();
  const { colors } = useTheme();
  const router = useRouter();
  const [open, setOpen] = useState(false);
  const total = campaign.periods.reduce((a, p) => a + p.entries.length, 0);
  return (
    <View style={[s.section, s.pad]} testID="century-references">
      <Pressable onPress={() => setOpen(!open)} style={s.refToggle} testID="century-references-toggle">
        <View style={{ flex: 1 }}>
          <Text style={s.sectionTitle}>{total} dated starts</Text>
          <Text style={s.small}>{campaign.title}</Text>
        </View>
        <Feather name={open ? "chevron-up" : "chevron-down"} size={20} color={colors.brandPrimary} />
      </Pressable>
      {open && campaign.periods.map((p) => (
        <View key={p.id} style={{ gap: 8, marginTop: 16 }}>
          <Label style={{ fontSize: 10 }}>{p.name}{p.range ? ` · ${p.range}` : ""}</Label>
          {p.entries.map((e) => (
            <Pressable key={e.id} disabled={!e.playable} onPress={() => router.push(`/start/${e.id}`)} testID={`century-entry-${e.id}`}
              style={({ pressed }) => [s.entry, pressed && { backgroundColor: colors.surfaceTertiary }]}>
              <Text style={s.year}>{e.year}</Text>
              <View style={{ flex: 1, gap: 2 }}>
                <Text style={s.entryTitle}>{e.title}</Text>
                <Text style={s.small} numberOfLines={2}>{e.description}</Text>
              </View>
              {e.playable ? <Feather name="chevron-right" size={18} color={colors.brandPrimary} /> : <Text style={s.small}>Ref.</Text>}
            </Pressable>
          ))}
        </View>
      ))}
    </View>
  );
}

const useStyles = makeStyles((c, f) => ({
  root: { flex: 1, backgroundColor: c.surface },
  topBar: { flexDirection: "row", alignItems: "baseline", justifyContent: "space-between", paddingHorizontal: 20, paddingBottom: 10, backgroundColor: c.surface, borderBottomWidth: 1, borderBottomColor: c.divider },
  brand: { fontFamily: f.heading, fontSize: 20, color: c.onSurface, letterSpacing: 0.5 },
  build: { fontFamily: f.mono, fontSize: 10, letterSpacing: 1.4, color: c.muted, textTransform: "uppercase" },
  scroll: { paddingBottom: 32 },
  intro: { paddingHorizontal: 20, paddingTop: 24, gap: 10 },
  warn: { fontFamily: f.ui, fontSize: 12, color: c.error },
  section: { marginTop: 32 },
  sectionHead: { flexDirection: "row", alignItems: "center", gap: 8, paddingHorizontal: 20, marginBottom: 12 },
  sectionTitle: { fontFamily: f.heading, fontSize: 19, color: c.onSurface, marginBottom: 4 },
  count: { fontFamily: f.mono, fontSize: 11, color: c.brandPrimary, borderWidth: 1, borderColor: c.brandLine, paddingHorizontal: 6, paddingVertical: 1, borderRadius: 2 },
  pad: { paddingHorizontal: 20 },
  rail: { paddingHorizontal: 20, gap: 12 },
  empty: { marginHorizontal: 20, flexDirection: "row", alignItems: "center", gap: 10, padding: 14, borderWidth: 1, borderStyle: "dashed", borderColor: c.border, borderRadius: 4 },
  start: { backgroundColor: c.surfaceSecondary, borderWidth: 1, borderColor: c.brandLine, borderRadius: 4, overflow: "hidden", shadowColor: "#000", shadowOpacity: 0.55, shadowRadius: 24, shadowOffset: { width: 0, height: 14 }, elevation: 6 },
  startImgWrap: { height: 170 },
  startImg: { ...({ position: "absolute", top: 0, left: 0, right: 0, bottom: 0 } as const) },
  startFade: { position: "absolute", left: 0, right: 0, bottom: 0, height: 90 },
  badge: { position: "absolute", top: 12, left: 12, backgroundColor: c.scrim, borderWidth: 1, borderColor: c.success, paddingHorizontal: 8, paddingVertical: 4, borderRadius: 2 },
  badgeText: { fontFamily: f.mono, fontSize: 9, letterSpacing: 1.4, textTransform: "uppercase", color: c.success },
  startBody: { padding: 18, paddingTop: 4, gap: 8 },
  small: { fontFamily: f.ui, fontSize: 12, lineHeight: 17, color: c.muted },
  refToggle: { flexDirection: "row", alignItems: "center", minHeight: 48, borderTopWidth: 1, borderTopColor: c.divider, paddingTop: 20 },
  entry: { flexDirection: "row", alignItems: "center", gap: 12, padding: 12, borderWidth: 1, borderColor: c.border, borderRadius: 4, backgroundColor: c.surfaceSecondary, minHeight: 56 },
  year: { fontFamily: f.monoBold, fontSize: 14, color: c.brandPrimary, width: 44 },
  entryTitle: { fontFamily: f.uiMedium, fontSize: 14, color: c.onSurface },
  worldCard: { padding: 16, gap: 6, borderWidth: 1, borderColor: c.border, borderRadius: 4, backgroundColor: c.surfaceSecondary },
  worldTitle: { fontFamily: f.heading, fontSize: 19, color: c.onSurface },
}));
