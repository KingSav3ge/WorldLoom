import { useState } from "react";
import { RefreshControl, ScrollView, Text, View } from "react-native";
import { Feather } from "@react-native-vector-icons/feather";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { CampaignRow, useCampaignActions, useCampaigns } from "@/src/components/campaigns";
import { Body, Chip, ErrorBlock, Loading } from "@/src/components/ui";
import { errMsg } from "@/src/api";
import { makeStyles, useTheme } from "@/src/theme";

const FILTERS = [["active", "Active"], ["archived", "Archive"], ["trashed", "Trash"]] as const;
const EMPTY = { active: "No active campaigns. Begin one from the Library.", archived: "Nothing archived.", trashed: "Trash is empty." };

export default function CampaignsScreen() {
  const s = useStyles();
  const { colors } = useTheme();
  const insets = useSafeAreaInsets();
  const [filter, setFilter] = useState<(typeof FILTERS)[number][0]>("active");
  const q = useCampaigns();
  const { run, busy, sheet } = useCampaignActions();
  const rows = (q.data || []).filter((c) => c.status === filter);
  const count = (f: string) => (q.data || []).filter((c) => c.status === f).length;

  return (
    <View style={s.root} testID="campaigns-screen">
      <View style={[s.header, { paddingTop: insets.top + 8 }]}>
        <Text style={s.title}>Campaigns</Text>
        <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={s.chips} style={s.chipRow}>
          {FILTERS.map(([id, label]) => (
            <Chip key={id} label={`${label} · ${count(id)}`} active={filter === id} onPress={() => setFilter(id)} testID={`campaigns-filter-${id}`} />
          ))}
        </ScrollView>
      </View>
      <ScrollView contentContainerStyle={s.list}
        refreshControl={<RefreshControl refreshing={q.isRefetching} tintColor={colors.brandPrimary} onRefresh={() => { q.refetch(); }} />}>
        {q.isLoading && <Loading text="Loading campaigns…" />}
        {q.isError && <ErrorBlock text={errMsg(q.error)} onRetry={() => q.refetch()} testID="campaigns-error" />}
        {q.data && rows.length === 0 && (
          <View style={s.empty} testID={`campaigns-empty-${filter}`}>
            <Feather name={filter === "trashed" ? "trash-2" : "archive"} size={22} color={colors.muted} />
            <Body muted style={{ textAlign: "center" }}>{EMPTY[filter]}</Body>
          </View>
        )}
        {rows.map((c) => <CampaignRow key={c.campaign_id} c={c} run={run} busy={busy} />)}
      </ScrollView>
      {sheet}
    </View>
  );
}

const useStyles = makeStyles((c, f) => ({
  root: { flex: 1, backgroundColor: c.surface },
  header: { backgroundColor: c.surface, borderBottomWidth: 1, borderBottomColor: c.divider },
  title: { fontFamily: f.heading, fontSize: 28, color: c.onSurface, paddingHorizontal: 20, paddingBottom: 4 },
  chipRow: { height: 56, flexGrow: 0 },
  chips: { gap: 8, paddingHorizontal: 20, alignItems: "center" },
  list: { padding: 20, gap: 12, paddingBottom: 32 },
  empty: { alignItems: "center", gap: 10, paddingVertical: 48 },
}));
