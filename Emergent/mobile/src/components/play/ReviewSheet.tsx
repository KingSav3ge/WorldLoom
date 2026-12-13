import { ScrollView, Text, View } from "react-native";

import { Body, Btn, Heading, Label, Sheet } from "@/src/components/ui";
import { makeStyles } from "@/src/theme";

export type Review = { family: string; packet: any; title: string; description: string; terms?: string | null } | null;

export function ReviewSheet({ review, busy, onConfirm, onWithdraw, onEdit }: { review: Review; busy: boolean; onConfirm: () => void; onWithdraw: () => void; onEdit: () => void }) {
  const s = useStyles();
  return (
    <Sheet visible={!!review} onClose={onWithdraw} dismissable={!busy} testID="action-review-dialog">
      {review && (
        <ScrollView contentContainerStyle={{ gap: 14, paddingBottom: 4 }}>
          <Label>Review your attempt · nothing is committed yet</Label>
          <Heading size={24} testID="action-review-title">{review.title}</Heading>
          <Body muted>{review.description}</Body>
          <View style={s.quote}><Text style={s.words} testID="action-review-words">{review.packet.intention}</Text></View>
          {!!review.terms && <Text style={s.terms} testID="action-review-terms">Proposed (not yet accepted): {review.terms}</Text>}
          <Text style={s.small}>The engine checks current control, place, rules and resources when you confirm. If it rejects the attempt, nothing changes.</Text>
          <Btn title={busy ? "Committing…" : "Confirm"} icon="check" onPress={onConfirm} loading={busy} testID="action-review-confirm" full />
          <View style={{ flexDirection: "row", gap: 10 }}>
            <View style={{ flex: 1 }}><Btn title="Edit words" variant="outline" icon="edit-3" disabled={busy} onPress={onEdit} testID="action-review-edit" full /></View>
            <View style={{ flex: 1 }}><Btn title="Withdraw" variant="danger" disabled={busy} onPress={onWithdraw} testID="action-review-withdraw" full /></View>
          </View>
        </ScrollView>
      )}
    </Sheet>
  );
}

const useStyles = makeStyles((c, f) => ({
  quote: { borderLeftWidth: 2, borderLeftColor: c.brandPrimary, paddingLeft: 14, paddingVertical: 2 },
  words: { fontFamily: f.prose, fontSize: 18, lineHeight: 26, color: c.onSurface },
  terms: { fontFamily: f.ui, fontSize: 12, color: c.brandPrimary },
  small: { fontFamily: f.ui, fontSize: 12, lineHeight: 17, color: c.muted },
}));
