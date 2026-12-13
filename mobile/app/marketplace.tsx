import { Text, View } from "react-native";
import { Feather } from "@react-native-vector-icons/feather";

import { Heading, Label, Pill, Prose } from "@/src/components/ui";
import { Page } from "@/src/components/page";
import { makeStyles, useTheme } from "@/src/theme";

const SLOTS = [
  { icon: "users", title: "Community campaigns", text: "Campaigns made by other players in the Campaign Workshop, once they pass publication review." },
  { icon: "upload", title: "Publish your own", text: "Package a Workshop project, set its rights and provenance, and submit it for approval." },
  { icon: "award", title: "Creator credits", text: "Authoring credits and rewards for published work, kept separate from the official Store." },
] as const;

export default function MarketplaceScreen() {
  const s = useStyles();
  const { colors } = useTheme();
  return (
    <Page eyebrow="Marketplace · Stage Three" title="Marketplace" testID="marketplace-screen">
      <View style={{ gap: 8 }}>
        <Label>Coming later</Label>
        <Heading size={28}>Coming later</Heading>
        <Prose muted>The Marketplace will host community-made campaigns, separate from the official Store. It opens once the Campaign Workshop and publication review are ready.</Prose>
      </View>
      {SLOTS.map((x, i) => (
        <View key={x.title} style={s.slot} testID={`marketplace-slot-${i}`}>
          <Feather name={x.icon} size={20} color={colors.brandPrimary} />
          <Text style={s.title}>{x.title}</Text>
          <Text style={s.text}>{x.text}</Text>
          <Pill>Placeholder</Pill>
        </View>
      ))}
    </Page>
  );
}

const useStyles = makeStyles((c, f) => ({
  slot: { gap: 8, padding: 18, borderWidth: 1, borderStyle: "dashed", borderColor: c.border, borderRadius: 4, opacity: 0.85 },
  title: { fontFamily: f.heading, fontSize: 19, color: c.onSurface },
  text: { fontFamily: f.ui, fontSize: 14, lineHeight: 20, color: c.onSurfaceSecondary },
}));
