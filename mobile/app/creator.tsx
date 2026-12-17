import { useState } from "react";
import { ScrollView, View } from "react-native";
import { useQuery } from "@tanstack/react-query";

import { api, errMsg } from "@/src/api";
import { useToast } from "@/src/components/toast";
import { Body, Btn, Card, Chip, Heading, Label, Prose } from "@/src/components/ui";
import { Line, Muted, Page, SectionTitle } from "@/src/components/page";
import { money, openHosted } from "@/src/payments";
import { useTheme } from "@/src/theme";

const COUNTRIES = [["ca", "Canada"], ["us", "United States"], ["gb", "United Kingdom"], ["au", "Australia"], ["ie", "Ireland"], ["de", "Germany"], ["fr", "France"], ["nl", "Netherlands"], ["nz", "New Zealand"]];

export default function CreatorScreen() {
  const { colors } = useTheme();
  const toast = useToast();
  const me = useQuery({ queryKey: ["creator-me"], queryFn: () => api<any>("/creators/me") });
  const d = me.data;
  const statements = useQuery({ queryKey: ["creator-statements"], queryFn: () => api<any[]>("/creators/statements"), enabled: !!d?.connected });
  const [country, setCountry] = useState("ca");
  const ready = d?.charges_enabled && d?.payouts_enabled;
  const go = async (path: string, body: Record<string, unknown> = {}) => {
    try { await openHosted(path, body); } catch (e) { toast(errMsg(e), "error"); } finally { me.refetch(); }
  };

  return (
    <Page eyebrow="Creators" title="Get paid for your campaigns" testID="creator-screen" onRefresh={() => me.refetch()} refreshing={me.isRefetching}>
      <View style={{ gap: 8 }}>
        <Heading size={26}>Get paid for your campaigns</Heading>
        <Prose muted>Connect a Stripe account and you receive {Math.round((d?.share || 0.8) * 100)}% of every sale of the store items assigned to you, paid out by Stripe.</Prose>
      </View>
      {d && !d.available && <Body style={{ color: colors.error }} testID="creator-unavailable">Creator payouts open once the studio connects its Stripe account.</Body>}
      <Card style={{ gap: 12 }} testID="creator-status">
        <Label>Your payout account</Label>
        <Body testID="creator-status-text">{!d?.connected ? "Not connected" : ready ? "Ready: payments and payouts are enabled" : d.details_submitted ? "Under review by Stripe" : "Onboarding not finished"}</Body>
        {!d?.connected && (
          <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: 8, height: 52, alignItems: "center" }} testID="creator-country-select">
            {COUNTRIES.map(([v, l]) => <Chip key={v} label={l} active={country === v} onPress={() => setCountry(v)} testID={`creator-country-${v}`} />)}
          </ScrollView>
        )}
        {!ready && <Btn title={d?.connected ? "Continue Stripe onboarding" : "Connect with Stripe"} icon="dollar-sign" disabled={!d?.available} onPress={() => go("/creators/onboard", { country })} testID="creator-onboard-button" full />}
        {d?.details_submitted && <Btn title="Payout dashboard" variant="outline" icon="external-link" onPress={() => go("/creators/dashboard")} testID="creator-dashboard-button" full />}
      </Card>
      {d?.connected && (
        <View testID="creator-earnings">
          <Line left="Assigned items" right={d.items.join(", ") || "None yet"} />
          <Line left="Sales" right={String(d.sales_count)} />
          <Line left="Your share (before tax/fees)" right={money(d.earned)} accent={colors.brandPrimary} testID="creator-earned" />
        </View>
      )}
      {d?.connected && (
        <>
          <SectionTitle>Monthly statements</SectionTitle>
          <View testID="creator-statements">
            {!statements.data?.length && <Muted>No statements yet.</Muted>}
            {(statements.data || []).map((m) => (
              <Line key={m.month} left={m.month} sub={`${m.sales.length} sales · paid out ${money(m.paid_out)}`} right={money(m.share)} testID={`creator-statement-${m.month}`} />
            ))}
            {!!statements.data?.length && <Muted>CSV and PDF downloads are on the web app.</Muted>}
          </View>
        </>
      )}
    </Page>
  );
}
