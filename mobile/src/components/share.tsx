import { useState } from "react";
import { Pressable, Text, View } from "react-native";
import { useRouter } from "expo-router";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Feather } from "@react-native-vector-icons/feather";

import { api, errMsg } from "@/src/api";
import { useToast } from "@/src/components/toast";
import { Btn, Heading, IconBtn, Label, Sheet } from "@/src/components/ui";
import { shareLink, storyUrl } from "@/src/payments";
import { makeStyles, useTheme } from "@/src/theme";

type Share = { share_id: string; mode: "live" | "snapshot"; created_at: string };

// Header button + sheet: turn a campaign into a shareable storybook link.
export function ShareStorybook({ cid, title }: { cid: string; title?: string }) {
  const s = useStyles();
  const { colors } = useTheme();
  const toast = useToast();
  const router = useRouter();
  const qc = useQueryClient();
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState<string | null>(null);
  const shares = useQuery({ queryKey: ["shares", cid], queryFn: () => api<Share[]>(`/ww/campaigns/${cid}/shares`), enabled: open });
  const send = async (id: string) => { if (await shareLink(storyUrl(id), `Read my WorldLoom storybook${title ? `: ${title}` : ""}`)) toast("Link copied", "success"); };

  const create = async (mode: Share["mode"]) => {
    setBusy(mode);
    try {
      const d = await api<Share>(`/ww/campaigns/${cid}/shares`, { method: "POST", body: { mode } });
      qc.invalidateQueries({ queryKey: ["shares", cid] });
      send(d.share_id);
    } catch (e) { toast(errMsg(e), "error"); } finally { setBusy(null); }
  };
  const revoke = async (id: string) => {
    try { await api(`/shares/${id}`, { method: "DELETE" }); qc.invalidateQueries({ queryKey: ["shares", cid] }); toast("Link stopped", "success"); }
    catch (e) { toast(errMsg(e), "error"); }
  };

  return (
    <>
      <IconBtn icon="share-2" label="Share storybook" onPress={() => setOpen(true)} testID="share-storybook-open-button" color={colors.brandPrimary} />
      <Sheet visible={open} onClose={() => setOpen(false)} testID="share-storybook-dialog">
        <View style={{ gap: 12 }}>
          <Label>Share as a storybook</Label>
          <Heading size={22}>Let others read your story</Heading>
          <Btn title="Snapshot · the story so far" icon="camera" loading={busy === "snapshot"} disabled={!!busy} onPress={() => create("snapshot")} testID="share-create-snapshot-button" full />
          <Btn title="Live · updates as you play" variant="outline" icon="radio" loading={busy === "live"} disabled={!!busy} onPress={() => create("live")} testID="share-create-live-button" full />
          <Label style={{ marginTop: 6, fontSize: 10 }} color={colors.muted}>Active links</Label>
          <View testID="share-links-list">
            {!shares.data?.length && <Text style={s.none}>No active links.</Text>}
            {(shares.data || []).map((x) => (
              <View key={x.share_id} style={s.row} testID={`share-link-${x.share_id}`}>
                <Pressable style={{ flex: 1 }} onPress={() => { setOpen(false); router.push(`/story/${x.share_id}`); }} testID={`share-open-${x.share_id}`}>
                  <Text style={s.mode}>{x.mode === "live" ? "Live" : "Snapshot"} · {new Date(x.created_at).toLocaleDateString()}</Text>
                  <Text style={s.url} numberOfLines={1}>{storyUrl(x.share_id)}</Text>
                </Pressable>
                <IconBtn icon="share" label="Send link" onPress={() => send(x.share_id)} testID={`share-copy-${x.share_id}`} />
                <IconBtn icon="x" label="Stop sharing" onPress={() => revoke(x.share_id)} testID={`share-revoke-${x.share_id}`} color={colors.error} />
              </View>
            ))}
          </View>
          <View style={s.note}><Feather name="info" size={12} color={colors.muted} /><Text style={s.none}>Moving the campaign to Trash ends its links.</Text></View>
        </View>
      </Sheet>
    </>
  );
}

const useStyles = makeStyles((c, f) => ({
  row: { flexDirection: "row", alignItems: "center", gap: 4, borderBottomWidth: 1, borderBottomColor: c.divider, paddingVertical: 4 },
  mode: { fontFamily: f.uiMedium, fontSize: 14, color: c.onSurface },
  url: { fontFamily: f.mono, fontSize: 11, color: c.muted },
  none: { fontFamily: f.ui, fontSize: 12, color: c.muted },
  note: { flexDirection: "row", gap: 6, alignItems: "center" },
}));
