import { useEffect, useState } from "react";
import { View } from "react-native";
import { useLocalSearchParams, useRouter } from "expo-router";
import { useQueryClient } from "@tanstack/react-query";
import { Feather } from "@react-native-vector-icons/feather";

import { api, ApiError } from "@/src/api";
import { useToast } from "@/src/components/toast";
import { Body, Btn, Heading } from "@/src/components/ui";
import { Page } from "@/src/components/page";
import { giftUrl, shareLink } from "@/src/payments";
import { useTheme } from "@/src/theme";

type State = { status: "checking" | "paid" | "expired" | "timeout" | "missing"; title?: string; gift?: string };

export default function PaymentSuccess() {
  const { session_id: sid } = useLocalSearchParams<{ session_id?: string }>();
  const { colors } = useTheme();
  const router = useRouter();
  const qc = useQueryClient();
  const toast = useToast();
  const [state, setState] = useState<State>({ status: "checking" });

  useEffect(() => {
    if (!sid) { setState({ status: "missing" }); return undefined; }
    let tries = 0, stop = false;
    const poll = async () => {
      try {
        const data = await api<{ payment_status: string; title?: string; gift_code?: string }>(`/payments/status/${sid}`);
        if (data.payment_status === "paid") {
          setState({ status: "paid", title: data.title, gift: data.gift_code });
          ["store", "entitlements", "orders", "billing"].forEach((k) => qc.invalidateQueries({ queryKey: [k] }));
          return;
        }
        if (data.payment_status === "expired") { setState({ status: "expired" }); return; }
      } catch (e) {
        // An unknown or foreign session will not change; only network/server errors are worth another try.
        if (e instanceof ApiError && e.status >= 400 && e.status < 500) { setState({ status: "missing" }); return; }
      }
      if (!stop && ++tries < 15) setTimeout(poll, 2000); else if (!stop) setState({ status: "timeout" });
    };
    poll();
    return () => { stop = true; };
  }, [sid, qc]);

  const view = {
    checking: ["loader", "Confirming your payment with Stripe…", "This takes a few seconds.", colors.brandPrimary],
    paid: ["check-circle", `${state.title || "Your purchase"} is ready`, "A receipt is on its way to your email.", colors.success],
    expired: ["x-circle", "This checkout was not completed", "No charge was made. You can start again from the Store.", colors.error],
    timeout: ["clock", "Still waiting for Stripe", "If you were charged, your purchase appears shortly. Check Billing.", colors.brandPrimary],
    missing: ["x-circle", "We couldn't find this checkout", "No charge was made from this page. Start from the Store, or check Billing.", colors.error],
  }[state.status] as [any, string, string, string];

  return (
    <Page title="Payment" testID="payment-success-screen">
      <View style={{ alignItems: "center", gap: 14, paddingTop: 32 }}>
        <Feather name={view[0]} size={44} color={view[3]} />
        <Heading size={26} style={{ textAlign: "center" }} testID="payment-status-title">{view[1]}</Heading>
        <Body muted style={{ textAlign: "center" }}>{view[2]}</Body>
      </View>
      {!!state.gift && <Btn title="Share the gift link" icon="share-2" onPress={async () => { if (await shareLink(giftUrl(state.gift!), "A WorldLoom gift for you")) toast("Gift link copied", "success"); }} testID="payment-share-gift" full />}
      <Btn title="Back to the Store" variant="outline" onPress={() => router.replace("/store")} testID="payment-back-store" full />
      <Btn title="Billing" variant="ghost" onPress={() => router.replace("/billing")} testID="payment-billing-link" full />
    </Page>
  );
}
