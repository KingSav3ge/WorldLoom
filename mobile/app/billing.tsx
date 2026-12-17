import { View } from "react-native";
import { useQuery, useQueryClient } from "@tanstack/react-query";

import { api, errMsg } from "@/src/api";
import { useToast } from "@/src/components/toast";
import { Body, Btn, Card, Label, Switchy } from "@/src/components/ui";
import { Line, Muted, Page, SectionTitle } from "@/src/components/page";
import { day, giftUrl, money, openHosted, shareLink } from "@/src/payments";
import { useTheme } from "@/src/theme";

const PREFS = [
  ["gift_reminders", "Gift reminders", "Weekly reminders while a gift you bought is unclaimed (up to 3)"],
  ["plan_ending", "Plan ending", "A reminder three days before a Narrator Plan that won't renew ends"],
  ["new_chapters", "New chapters", "An email when a storybook you follow gets a new chapter"],
] as const;
const PAY_STATUS: Record<string, string> = { paid: "Paid", refunded: "Refunded", partially_refunded: "Partly refunded" };

export default function BillingScreen() {
  const { colors } = useTheme();
  const toast = useToast();
  const qc = useQueryClient();
  const bill = useQuery({ queryKey: ["billing"], queryFn: () => api<any>("/billing/summary") });
  const ents = useQuery({ queryKey: ["entitlements"], queryFn: () => api<any[]>("/store/entitlements") });
  const gifts = useQuery({ queryKey: ["gifts-mine"], queryFn: () => api<any[]>("/gifts/mine") });
  const prefs = useQuery({ queryKey: ["email-prefs"], queryFn: () => api<Record<string, boolean>>("/account/email-prefs") });
  const plan = (ents.data || []).find((e) => e.kind === "subscription");
  const d = bill.data;

  const setPref = async (k: string, v: boolean) => {
    qc.setQueryData(["email-prefs"], { ...prefs.data, [k]: v });
    try { qc.setQueryData(["email-prefs"], await api("/account/email-prefs", { method: "PUT", body: { [k]: v } })); toast(v ? "Emails turned on" : "Emails turned off", "success"); }
    catch (e) { toast(errMsg(e), "error"); qc.invalidateQueries({ queryKey: ["email-prefs"] }); }
  };
  const portal = async () => { try { await openHosted("/billing/portal"); } catch (e) { toast(errMsg(e), "error"); } };
  const refresh = () => ["billing", "entitlements", "gifts-mine", "email-prefs"].forEach((k) => qc.invalidateQueries({ queryKey: [k] }));

  return (
    <Page eyebrow="Billing" title="Payments & invoices" testID="billing-screen" onRefresh={refresh} refreshing={bill.isRefetching}>
      <Card style={{ gap: 10 }} testID="billing-plan">
        <Label>Narrator Plan</Label>
        <Body testID="billing-plan-status">
          {plan ? `${plan.active ? (plan.cancelled ? "Ends" : "Renews") : "Expired"} ${day(plan.expires_at)}${plan.provider === "gift" ? " · gift" : ""}${plan.gift_days > 0 && plan.effective_expires_at ? ` · then ${plan.gift_days} gift days, until ${day(plan.effective_expires_at)}` : ""}` : "Not subscribed."}
        </Body>
        <Btn title="Change card, cancel or get invoices" variant="outline" icon="settings" disabled={!d?.portal_available} onPress={portal} testID="billing-portal-button" full />
        {!d?.portal_available && <Muted>Available after your first Stripe purchase.</Muted>}
      </Card>

      <SectionTitle>Invoices & receipts</SectionTitle>
      <View testID="billing-invoices">
        {d && !d.invoices.length && <Muted>No invoices yet.</Muted>}
        {(d?.invoices || []).map((i: any) => <Line key={i.id} left={i.number || i.id} sub={`${day(i.created)} · ${i.status}`} right={money(i.total, i.currency)} testID={`billing-invoice-${i.id}`} />)}
      </View>

      <SectionTitle>Gifts you bought</SectionTitle>
      <View testID="billing-gifts">
        {!gifts.data?.length && <Muted>No gifts yet. Use the Gift button in the Store.</Muted>}
        {(gifts.data || []).map((g) => (
          <Line key={g.gift_code} left={`${g.title}${g.months ? ` · ${g.months} mo` : ""}`} sub={`${g.recipient_name ? `For ${g.recipient_name} · ` : ""}${g.status}`} testID={`billing-gift-${g.gift_code}`}
            right={g.status === "unclaimed" ? <Btn small variant="outline" icon="share-2" title="Link" onPress={async () => { if (await shareLink(giftUrl(g.gift_code), "A WorldLoom gift for you")) toast("Gift link copied", "success"); }} testID={`billing-gift-share-${g.gift_code}`} /> : undefined} />
        ))}
      </View>

      <SectionTitle>Card payments</SectionTitle>
      <View testID="billing-payments">
        {d && !d.payments.length && <Muted>No card payments yet.</Muted>}
        {(d?.payments || []).map((p: any) => (
          <Line key={p.session_id} left={p.title} testID={`billing-payment-${p.session_id}`}
            sub={`${PAY_STATUS[p.payment_status] || p.payment_status}${p.refunded_amount ? ` · ${money(p.refunded_amount)} back` : ""}`}
            right={`${money(p.amount_total)}${p.tax ? ` +${money(p.tax)} tax` : ""}`} />
        ))}
      </View>

      <SectionTitle>Email preferences</SectionTitle>
      <View testID="billing-email-prefs">
        {PREFS.map(([k, label, hint]) => (
          <Line key={k} left={label} sub={hint} right={<Switchy on={prefs.data ? !!prefs.data[k] : true} onToggle={() => prefs.data && setPref(k, !prefs.data[k])} testID={`email-pref-${k}`} />} />
        ))}
        <Muted>Receipts, refund receipts and gift-claimed notices are always sent.</Muted>
      </View>
      {bill.isError && <Body style={{ color: colors.error }}>{errMsg(bill.error)}</Body>}
    </Page>
  );
}
