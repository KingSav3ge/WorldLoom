import { ReactNode } from "react";
import { RefreshControl, ScrollView, Text, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { ScreenHeader } from "@/src/components/ui";
import { makeStyles, useTheme } from "@/src/theme";

// A stack screen: sticky header, scrolling body, optional pull-to-refresh.
export function Page({ eyebrow, title, children, testID, onRefresh, refreshing, right }: {
  eyebrow?: string; title: string; children: ReactNode; testID: string; onRefresh?: () => void; refreshing?: boolean; right?: ReactNode;
}) {
  const s = useStyles();
  const { colors } = useTheme();
  const insets = useSafeAreaInsets();
  return (
    <View style={s.root} testID={testID}>
      <ScreenHeader eyebrow={eyebrow} title={title} right={right} />
      <ScrollView contentContainerStyle={[s.body, { paddingBottom: insets.bottom + 32 }]}
        refreshControl={onRefresh ? <RefreshControl refreshing={!!refreshing} onRefresh={onRefresh} tintColor={colors.brandPrimary} /> : undefined}>
        {children}
      </ScrollView>
    </View>
  );
}

export function SectionTitle({ children }: { children: ReactNode }) {
  const s = useStyles();
  return <Text style={s.section}>{children}</Text>;
}

// A two-column line in a list (label left, value right).
export function Line({ left, right, sub, testID, accent }: { left: string; right?: ReactNode; sub?: string; testID?: string; accent?: string }) {
  const s = useStyles();
  return (
    <View style={s.line} testID={testID}>
      <View style={{ flex: 1, gap: 2 }}>
        <Text style={s.lineLeft}>{left}</Text>
        {!!sub && <Text style={s.lineSub}>{sub}</Text>}
      </View>
      {typeof right === "string" ? <Text style={[s.lineRight, accent ? { color: accent } : null]}>{right}</Text> : right}
    </View>
  );
}

export function Muted({ children, testID }: { children: ReactNode; testID?: string }) {
  const s = useStyles();
  return <Text style={s.muted} testID={testID}>{children}</Text>;
}

const useStyles = makeStyles((c, f) => ({
  root: { flex: 1, backgroundColor: c.surface },
  body: { padding: 20, gap: 20 },
  section: { fontFamily: f.heading, fontSize: 19, color: c.onSurface, marginTop: 8 },
  line: { flexDirection: "row", alignItems: "center", gap: 12, paddingVertical: 12, borderBottomWidth: 1, borderBottomColor: c.divider, minHeight: 48 },
  lineLeft: { fontFamily: f.uiMedium, fontSize: 15, color: c.onSurface },
  lineSub: { fontFamily: f.ui, fontSize: 12, color: c.muted },
  lineRight: { fontFamily: f.mono, fontSize: 13, color: c.onSurfaceSecondary },
  muted: { fontFamily: f.ui, fontSize: 13, lineHeight: 19, color: c.muted },
}));
