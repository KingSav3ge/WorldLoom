import { Platform, Share } from "react-native";
import * as WebBrowser from "expo-web-browser";
import { router } from "expo-router";

import { api, BACKEND_URL } from "@/src/api";

// Stripe pages come back to the app's own /payment/success route on web. On a phone the
// checkout opens in the in-app browser; when it closes we check the session status.
const origin = () => (Platform.OS === "web" ? window.location.origin : (BACKEND_URL as string));

export async function startCheckout(body: Record<string, unknown>) {
  const data = await api<{ checkout_url: string; session_id: string }>("/payments/checkout", { method: "POST", body: { ...body, origin_url: origin() } });
  if (Platform.OS === "web") { window.location.href = data.checkout_url; return; }
  await WebBrowser.openBrowserAsync(data.checkout_url);
  router.push(`/payment/success?session_id=${data.session_id}`);
}

// Stripe-hosted pages (billing portal, creator onboarding and dashboard).
export async function openHosted(path: string, body: Record<string, unknown> = {}) {
  const data = await api<{ url: string }>(path, { method: "POST", body: { ...body, origin_url: origin() } });
  if (Platform.OS === "web") { window.location.href = data.url; return; }
  await WebBrowser.openBrowserAsync(data.url);
}

// Links open the WorldLoom web app, which lives on the same domain as the backend.
export const giftUrl = (code: string) => `${BACKEND_URL}/gift/${code}`;
export const storyUrl = (shareId: string) => `${BACKEND_URL}/api/s/${shareId}`;

// Never throws: browsers without navigator.share get the link copied instead; a cancelled share is fine.
// Returns true when the link was copied, so the caller can say so.
export async function shareLink(url: string, title: string): Promise<boolean> {
  try {
    if (Platform.OS === "web" && typeof navigator !== "undefined" && !(navigator as any).share) {
      await navigator.clipboard?.writeText(url);
      return true;
    }
    await Share.share(Platform.OS === "ios" ? { url, message: title } : { message: `${title}\n${url}`, title });
  } catch { /* share sheet dismissed or unsupported */ }
  return false;
}

export const money = (n?: number | null, c = "usd") => `$${(n ?? 0).toFixed(2)}${c && c !== "usd" ? ` ${c.toUpperCase()}` : ""}`;
export const day = (iso?: string | number | null) => (iso ? new Date(typeof iso === "number" ? iso * 1000 : iso).toLocaleDateString() : "");
