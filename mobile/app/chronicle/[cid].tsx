import { useEffect, useState } from "react";
import { FlatList, RefreshControl, ScrollView, Text, TextInput, View } from "react-native";
import { useLocalSearchParams } from "expo-router";
import { useQuery } from "@tanstack/react-query";
import { Feather } from "@react-native-vector-icons/feather";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { api, errMsg, readable, STATUS_LABEL } from "@/src/api";
import { Chip, ErrorBlock, Label, Loading, ScreenHeader } from "@/src/components/ui";
import { makeStyles, SkinProvider, useTheme } from "@/src/theme";
import { ShareStorybook } from "@/src/components/share";

const AREAS = [["timeline", "Timeline"], ["personal", "Personal"], ["biographies", "People"], ["places", "Places"]] as const;
// Areas the engine does not provide yet: shown as "coming soon" without asking the engine.
const COMING_SOON = new Set<string>(["places"]);
type Entry = { id: string; title: string; text: string; status: string };

export default function ChronicleScreen() {
  const { cid } = useLocalSearchParams<{ cid: string }>();
  const meta = useQuery({ queryKey: ["ww-campaign", cid], queryFn: () => api<{ meta: any }>(`/ww/campaigns/${cid}`) });
  return <SkinProvider skin={meta.data?.meta?.theme}><Chronicle cid={cid} name={meta.data?.meta?.name} /></SkinProvider>;
}

function Chronicle({ cid, name }: { cid: string; name?: string }) {
  const s = useStyles();
  const { colors } = useTheme();
  const insets = useSafeAreaInsets();
  const [area, setArea] = useState<(typeof AREAS)[number][0]>("timeline");
  const [text, setText] = useState("");
  const [q, setQ] = useState("");
  useEffect(() => { const t = setTimeout(() => setQ(text.trim()), 350); return () => clearTimeout(t); }, [text]);
  const soon = COMING_SOON.has(area);
  const data = useQuery({
    queryKey: ["ww-chronicle", cid, area, q], enabled: !soon,
    queryFn: () => api<{ entries: Entry[]; pagination?: { total: number } }>(`/ww/campaigns/${cid}/chronicle`, { params: { area, q: q || undefined, limit: 100 } }),
  });
  const entries = data.data?.entries || [];

  return (
    <View style={s.root} testID="chronicle-screen">
      <ScreenHeader eyebrow="The Chronicle · engine-received records" title={name || "Chronicle"} right={<ShareStorybook cid={cid} title={name} />} />
      <View style={s.controls}>
        <ScrollView horizontal showsHorizontalScrollIndicator={false} style={s.chipRow} contentContainerStyle={s.chips}>
          {AREAS.map(([id, l]) => <Chip key={id} label={l} active={area === id} onPress={() => setArea(id)} testID={`chronicle-area-${id}`} />)}
        </ScrollView>
        <View style={s.search}>
          <Feather name="search" size={16} color={colors.muted} />
          <TextInput value={text} onChangeText={setText} placeholder="Search records" placeholderTextColor={colors.muted} style={s.searchInput}
            returnKeyType="search" autoCorrect={false} testID="chronicle-search-input" />
        </View>
      </View>
      {soon ? (
        <View style={s.soon} testID="chronicle-coming-soon">
          <Feather name="map" size={22} color={colors.brandPrimary} />
          <Label>Coming soon</Label>
          <Text style={s.soonText}>Places is not in the engine yet. Records of the places you know will appear here once the Fulcrum Engine provides them.</Text>
        </View>
      ) : data.isLoading ? <Loading text="Reading the chronicle…" /> : data.isError ? (
        <View style={{ padding: 20 }}><ErrorBlock text={errMsg(data.error)} onRetry={() => data.refetch()} testID="chronicle-error" /></View>
      ) : (
        <FlatList
          data={entries}
          keyExtractor={(e) => e.id}
          contentContainerStyle={[s.list, { paddingBottom: insets.bottom + 24 }]}
          keyboardDismissMode="on-drag"
          refreshControl={<RefreshControl refreshing={data.isRefetching} onRefresh={() => { data.refetch(); }} tintColor={colors.brandPrimary} />}
          testID="chronicle-entries"
          ListEmptyComponent={<Text style={s.empty} testID="chronicle-empty">No received records in this area.</Text>}
          ListFooterComponent={data.data?.pagination ? <Text style={s.count}>{data.data.pagination.total} records</Text> : undefined}
          renderItem={({ item: e }) => (
            <View style={s.entry} testID={`chronicle-entry-${e.id}`}>
              <Label style={{ fontSize: 10 }}>{STATUS_LABEL[e.status] || e.status} · {e.title}</Label>
              <Text style={s.text} selectable>{readable(e.text)}</Text>
            </View>
          )}
        />
      )}
    </View>
  );
}

const useStyles = makeStyles((c, f) => ({
  root: { flex: 1, backgroundColor: c.surface },
  controls: { backgroundColor: c.surface, borderBottomWidth: 1, borderBottomColor: c.divider, paddingBottom: 12 },
  chipRow: { height: 56, flexGrow: 0 },
  chips: { gap: 8, paddingHorizontal: 20, alignItems: "center" },
  search: { flexDirection: "row", alignItems: "center", gap: 10, marginHorizontal: 20, height: 44, paddingHorizontal: 12, borderWidth: 1, borderColor: c.border, borderRadius: 4, backgroundColor: c.surfaceSecondary },
  searchInput: { flex: 1, height: 44, color: c.onSurface, fontFamily: f.ui, fontSize: 15 },
  list: { padding: 20, gap: 14 },
  entry: { borderLeftWidth: 2, borderLeftColor: c.border, paddingLeft: 14, paddingVertical: 2, gap: 4 },
  text: { fontFamily: f.prose, fontSize: 17, lineHeight: 25, color: c.onSurfaceSecondary },
  empty: { fontFamily: f.proseItalic, fontSize: 16, color: c.muted, textAlign: "center", paddingTop: 32 },
  soon: { margin: 20, padding: 20, gap: 10, alignItems: "flex-start", borderWidth: 1, borderStyle: "dashed", borderColor: c.border, borderRadius: 4 },
  soonText: { fontFamily: f.prose, fontSize: 17, lineHeight: 25, color: c.onSurfaceSecondary },
  count: { fontFamily: f.mono, fontSize: 10, letterSpacing: 1.2, color: c.muted, textTransform: "uppercase", marginTop: 8 },
}));
