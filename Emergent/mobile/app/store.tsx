import { useEffect, useState } from "react";
import { Pressable, Text, View } from "react-native";
import { Image } from "expo-image";
import { useLocalSearchParams, useRouter } from "expo-router";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Feather } from "@react-native-vector-icons/feather";
import Animated, { FadeInDown } from "react-native-reanimated";

import { api, errMsg } from "@/src/api";
import { useToast } from "@/src/components/toast";
import { Body, Btn, Field, Heading, Label, Prose, Sheet } from "@/src/components/ui";
import { Line, Muted, Page, SectionTitle } from "@/src/components/page";
import { day, money, startCheckout } from "@/src/payments";
import { makeStyles, useTheme } from "@/src/theme";

type Item = { id: string; title: string; kind: string; interval?: string; price: number; description: string; image: string; owned?: boolean };
type Ent = { item_id: string; title: string; kind: string; active: boolean; expires_at?: string; cancelled?: boolean };
type Order = { order_id: string; title: string; amount: number; currency: string; provider: string; mocked?: boolean };

export default function StoreScreen() {
  const s = useStyles();
  const { colors } = useTheme();
  const toast = useToast();
  const router = useRouter();
  const qc = useQueryClient();
  const { checkout } = useLocalSearchParams<{ checkout?: string }>();
  const store = useQuery({ queryKey: ["store"], queryFn: () => api<{ items: Item[]; providers: { id: string; label: string }[] }>("/store/items") });
  const ents = useQuery({ queryKey: ["entitlements"], queryFn: () => api<Ent[]>("/store/entitlements") });
  const orders = useQuery({ queryKey: ["orders"], queryFn: () => api<Order[]>("/store/orders") });
  const [buying, setBuying] = useState<Item | null>(null);
  const [gifting, setGifting] = useState<Item | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => { if (checkout === "cancelled") { toast("Checkout cancelled. No charge was made."); router.setParams({ checkout: undefined }); } }, [checkout]); // eslint-disable-line react-hooks/exhaustive-deps
  const refresh = () => ["store", "entitlements", "orders"].forEach((k) => qc.invalidateQueries({ queryKey: [k] }));
  const pay = async (body: Record<string, unknown>) => {
    setBusy(true);
    try { await startCheckout(body); setBuying(null); setGifting(null); }
    catch (e) { toast(errMsg(e, "Checkout could not start"), "error"); }
    finally { setBusy(false); }
  };
  const cancel = async (id: string) => {
    try { await api(`/store/subscriptions/${id}/cancel`, { method: "POST" }); refresh(); toast("Subscription cancelled", "success"); }
    catch (e) { toast(errMsg(e), "error"); }
  };

  return (
    <Page eyebrow="The Merchant's Bazaar" title="Store" testID="store-screen" onRefresh={refresh} refreshing={store.isRefetching}>
      <View style={{ gap: 8 }}>
        <Heading size={28}>Campaigns, voices & keepsakes</Heading>
        <Prose muted>Standard narration is always free. The Narrator Plan adds premium voices and animated moments.</Prose>
      </View>
      {(store.data?.items || []).map((i, n) => (
        <Animated.View key={i.id} entering={FadeInDown.delay(n * 60).duration(360)} style={s.card} testID={`store-item-card-${i.id}`}>
          <Image source={{ uri: i.image }} style={s.img} contentFit="cover" transition={300} />
          <View style={s.cardBody}>
            <Label style={{ fontSize: 10 }}>{i.kind === "subscription" ? "Monthly add-on" : i.kind}</Label>
            <Text style={s.title}>{i.title}</Text>
            <Body muted>{i.description}</Body>
            <View style={s.buyRow}>
              <Text style={s.price} testID={`store-item-price-${i.id}`}>{money(i.price)}{i.interval ? ` / ${i.interval}` : ""}</Text>
              <Btn small variant="outline" icon="gift" title="Gift" onPress={() => setGifting(i)} testID={`store-gift-btn-${i.id}`} />
              {i.owned
                ? <View style={s.owned} testID={`store-item-owned-${i.id}`}><Feather name="check" size={14} color={colors.success} /><Text style={s.ownedText}>{i.kind === "subscription" ? "Active" : "Owned"}</Text></View>
                : <Btn small title={i.kind === "subscription" ? "Subscribe" : "Purchase"} onPress={() => setBuying(i)} testID={`store-buy-btn-${i.id}`} />}
            </View>
          </View>
        </Animated.View>
      ))}

      <SectionTitle>Your entitlements</SectionTitle>
      <View testID="store-entitlements-list">
        {!ents.data?.length && <Muted>Nothing yet.</Muted>}
        {(ents.data || []).map((e) => (
          <Line key={e.item_id} left={e.title} testID={`store-entitlement-${e.item_id}`}
            sub={e.active ? (e.expires_at ? `${e.cancelled ? "Ends" : "Renews"} ${day(e.expires_at)}` : "Owned") : "Expired"}
            right={e.kind === "subscription" && e.active && !e.cancelled ? <Btn small variant="danger" title="Cancel" onPress={() => cancel(e.item_id)} testID={`store-cancel-sub-${e.item_id}`} /> : undefined} />
        ))}
      </View>
      <SectionTitle>Order history</SectionTitle>
      <View testID="store-orders-list">
        {!orders.data?.length && <Muted>No orders yet.</Muted>}
        {(orders.data || []).map((o) => <Line key={o.order_id} left={o.title} sub={`${o.provider}${o.mocked ? " · test" : ""}`} right={`${o.amount} ${o.currency}`} />)}
      </View>

      <Sheet visible={!!buying} onClose={() => !busy && setBuying(null)} testID="store-checkout-dialog">
        {buying && (
          <View style={{ gap: 12 }}>
            <Label>Checkout</Label>
            <Heading size={22}>{buying.title}</Heading>
            <Btn title={`Card (Stripe) · ${money(buying.price)}${buying.interval ? ` / ${buying.interval}` : ""}`} icon="credit-card" loading={busy}
              onPress={() => pay({ item_id: buying.id })} testID="store-checkout-stripe-btn" full />
            <Muted>Secure Stripe checkout, plus tax if applicable. You get an emailed receipt or invoice.</Muted>
            {(store.data?.providers || []).map((p) => (
              <View key={p.id} style={s.soon} testID={`store-checkout-${p.id}-btn`}><Text style={s.soonText}>{p.label}</Text><Label style={{ fontSize: 9 }} color={colors.muted}>Coming soon</Label></View>
            ))}
          </View>
        )}
      </Sheet>
      <GiftSheet item={gifting} busy={busy} onClose={() => setGifting(null)} onPay={pay} />
    </Page>
  );
}

function GiftSheet({ item, busy, onClose, onPay }: { item: Item | null; busy: boolean; onClose: () => void; onPay: (b: Record<string, unknown>) => void }) {
  const s = useStyles();
  const [months, setMonths] = useState(1);
  const [name, setName] = useState("");
  const [message, setMessage] = useState("");
  const prices = useQuery({ queryKey: ["gift-prices"], queryFn: () => api<{ months: { months: number; price: number; discount: number }[] }>("/gifts/prices"), enabled: !!item });
  const plan = item?.kind === "subscription";
  const price = plan ? prices.data?.months.find((m) => m.months === months)?.price : item?.price;
  return (
    <Sheet visible={!!item} onClose={() => !busy && onClose()} testID="gift-dialog">
      {item && (
        <View style={{ gap: 12 }}>
          <Label>Gift</Label>
          <Heading size={22}>Gift {item.title}</Heading>
          <Muted>You pay once by card. Afterwards you get a gift link to send your friend however you like.</Muted>
          {plan && (
            <View style={s.months} testID="gift-months">
              {(prices.data?.months || []).map((m) => (
                <Pressable key={m.months} onPress={() => setMonths(m.months)} style={[s.month, months === m.months && s.monthOn]} testID={`gift-months-${m.months}`}>
                  <Text style={s.monthText}>{m.months} mo</Text>
                  <Text style={s.monthPrice}>{money(m.price)}{m.discount ? ` · ${m.discount}%` : ""}</Text>
                </Pressable>
              ))}
            </View>
          )}
          {plan && <Muted>A gifted plan does not renew. It ends after the chosen months.</Muted>}
          <Field label="Friend's name (optional)" value={name} onChangeText={setName} maxLength={60} testID="gift-recipient-input" />
          <Field label="A short message (optional)" value={message} onChangeText={setMessage} maxLength={300} multiline testID="gift-message-input" />
          <Btn title={`Pay ${money(price)} by card (Stripe)`} loading={busy} disabled={price == null} onPress={() => onPay({ item_id: item.id, gift: true, months, recipient_name: name, message })} testID="gift-pay-button" full />
        </View>
      )}
    </Sheet>
  );
}

const useStyles = makeStyles((c, f) => ({
  card: { backgroundColor: c.surfaceSecondary, borderWidth: 1, borderColor: c.brandLine, borderRadius: 4, overflow: "hidden" },
  img: { height: 150, width: "100%" },
  cardBody: { padding: 16, gap: 8 },
  title: { fontFamily: f.heading, fontSize: 20, color: c.onSurface },
  buyRow: { flexDirection: "row", alignItems: "center", gap: 8, marginTop: 6 },
  price: { flex: 1, fontFamily: f.monoBold, fontSize: 15, color: c.brandPrimary },
  owned: { flexDirection: "row", alignItems: "center", gap: 4, minHeight: 40 },
  ownedText: { fontFamily: f.uiMedium, fontSize: 13, color: c.success },
  soon: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", minHeight: 48, paddingHorizontal: 14, borderWidth: 1, borderColor: c.border, borderRadius: 4, opacity: 0.6 },
  soonText: { fontFamily: f.uiMedium, fontSize: 14, color: c.onSurface },
  months: { flexDirection: "row", flexWrap: "wrap", gap: 8 },
  month: { width: "31%", padding: 10, borderWidth: 1, borderColor: c.border, borderRadius: 4, minHeight: 56 },
  monthOn: { borderColor: c.brandPrimary, backgroundColor: c.brandSoft },
  monthText: { fontFamily: f.uiMedium, fontSize: 14, color: c.onSurface },
  monthPrice: { fontFamily: f.mono, fontSize: 11, color: c.brandPrimary, marginTop: 2 },
}));
