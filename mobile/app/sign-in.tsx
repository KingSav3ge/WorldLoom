import { useState } from "react";
import { Pressable, Text, View } from "react-native";
import { Image } from "expo-image";
import { LinearGradient } from "expo-linear-gradient";
import { KeyboardAwareScrollView } from "react-native-keyboard-controller";
import Animated, { FadeInDown } from "react-native-reanimated";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { ApiError, api, errMsg } from "@/src/api";
import { SignedIn, useAuth } from "@/src/auth";
import { Body, Btn, Field, Label } from "@/src/components/ui";
import { makeStyles, useTheme } from "@/src/theme";

export default function SignIn() {
  const s = useStyles();
  const { colors } = useTheme();
  const insets = useSafeAreaInsets();
  const { signIn } = useAuth();
  const [mode, setMode] = useState<"login" | "register" | "forgot" | "confirm" | "reset-sent">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [name, setName] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const submit = async () => {
    setError(null);
    if (!email.trim() || !password) return setError("Enter your email or username and password");
    setBusy(true);
    try {
      const data = await api<SignedIn & { verification_required?: boolean }>(mode === "login" ? "/auth/login" : "/auth/register", {
        method: "POST", body: mode === "login" ? { email: email.trim(), password } : { email: email.trim(), password, name: name.trim() || undefined },
      });
      if (data.verification_required) setMode("confirm");
      else await signIn(data);
    } catch (e) {
      // 403 on sign-in: the password was right but the email is not confirmed yet.
      if (mode === "login" && e instanceof ApiError && e.status === 403) setMode("confirm");
      else setError(errMsg(e));
    } finally {
      setBusy(false);
    }
  };

  // Both calls answer the same whether or not the address has an account.
  const sendLink = async (path: string, then: () => void) => {
    setError(null);
    if (!email.trim()) return setError("Enter your email");
    setBusy(true);
    try {
      await api(path, { method: "POST", body: { email: email.trim() } });
      then();
    } catch (e) {
      setError(errMsg(e));
    } finally {
      setBusy(false);
    }
  };
  const [resent, setResent] = useState(false);

  const form = mode === "confirm" || mode === "reset-sent" ? (
    <Animated.View entering={FadeInDown.duration(300)} style={s.form} testID={mode === "confirm" ? "auth-confirm-card" : "auth-reset-sent-card"}>
      <Text style={s.noticeTitle}>Check your email</Text>
      <Body muted testID="auth-notice-text">
        {mode === "confirm"
          ? `We sent a link to ${email.trim()}. Open it to confirm your address, then sign in.`
          : `If ${email.trim()} has an account, a link to choose a new password is on its way. It works for 30 minutes.`}
      </Body>
      <Text style={s.note}>We never ask for your password by email.</Text>
      {!!error && <Text style={s.error} testID="auth-error">{error}</Text>}
      {mode === "confirm" && (
        <Btn title={resent ? "Sent, if it was still needed" : "Send the link again"} variant="outline" disabled={resent} loading={busy} full testID="auth-resend-button"
          onPress={() => sendLink("/signtide/email/resend", () => setResent(true))} />
      )}
      <Btn title="Back to sign in" onPress={() => { setMode("login"); setError(null); setResent(false); }} full testID="auth-notice-signin-button" />
    </Animated.View>
  ) : mode === "forgot" ? (
    <Animated.View entering={FadeInDown.duration(300)} style={s.form} testID="auth-forgot-form">
      <Text style={s.noticeTitle}>Forgot your password?</Text>
      <Body muted>Enter your email and we will send a link to choose a new one.</Body>
      <Field label="Email" value={email} onChangeText={setEmail} placeholder="you@example.com" autoCapitalize="none" autoCorrect={false}
        keyboardType="email-address" textContentType="username" returnKeyType="go" testID="auth-forgot-email-input"
        onSubmitEditing={() => sendLink("/signtide/password/forgot", () => setMode("reset-sent"))} />
      {!!error && <Text style={s.error} testID="auth-error">{error}</Text>}
      <Btn title="Send the link" loading={busy} full testID="auth-forgot-submit-button" onPress={() => sendLink("/signtide/password/forgot", () => setMode("reset-sent"))} />
      <Pressable onPress={() => { setMode("login"); setError(null); }} hitSlop={8} testID="auth-forgot-back-button"><Text style={s.link}>Back to sign in</Text></Pressable>
    </Animated.View>
  ) : null;

  return (
    <View style={s.root} testID="sign-in-screen">
      <Image source={require("../assets/images/hero.jpg")} style={s.hero} contentFit="cover" transition={400} />
      <LinearGradient colors={["transparent", colors.scrim, colors.surface]} locations={[0, 0.45, 0.72]} style={s.heroFade} />
      <KeyboardAwareScrollView bottomOffset={24} keyboardShouldPersistTaps="handled"
        contentContainerStyle={[s.content, { paddingTop: insets.top + 24, paddingBottom: insets.bottom + 24 }]}>
        <Animated.View entering={FadeInDown.duration(500)} style={s.brandBlock}>
          <Label>T!DEMARCH Studios · Fulcrum Engine</Label>
          <Text style={s.brand} testID="sign-in-brand">WorldLoom</Text>
          <Text style={s.tagline}>History and fiction, played as a story. Every action is checked and recorded by the engine.</Text>
        </Animated.View>

        {form || (
        <Animated.View entering={FadeInDown.delay(120).duration(500)} style={s.form}>
          <View style={s.segment}>
            {(["login", "register"] as const).map((m) => (
              <Pressable key={m} onPress={() => { setMode(m); setError(null); }} style={[s.segBtn, mode === m && s.segBtnActive]} testID={`auth-mode-${m}`}>
                <Text style={[s.segText, mode === m && s.segTextActive]}>{m === "login" ? "Sign in" : "Create account"}</Text>
              </Pressable>
            ))}
          </View>
          {mode === "register" && (
            <Field label="Name" value={name} onChangeText={setName} placeholder="How the story addresses you" autoCapitalize="words" testID="auth-name-input" />
          )}
          <Field label={mode === "login" ? "Email or username" : "Email"} value={email} onChangeText={setEmail} placeholder={mode === "login" ? "you@example.com" : "you@example.com"}
            autoCapitalize="none" autoCorrect={false} keyboardType={mode === "login" ? "default" : "email-address"} textContentType="username" testID="auth-email-input" />
          <Field label="Password" value={password} onChangeText={setPassword} placeholder="Your password"
            hint={mode === "register" ? "At least 10 characters with a number and a symbol, or 8 with two numbers and two symbols." : undefined}
            secureTextEntry textContentType="password" returnKeyType="go" onSubmitEditing={submit} testID="auth-password-input" />
          {!!error && <Text style={s.error} testID="auth-error">{error}</Text>}
          <Btn title={mode === "login" ? "Enter the Library" : "Create account"} onPress={submit} loading={busy} testID="auth-submit-button" full />
          {mode === "login" && (
            <Pressable onPress={() => { setMode("forgot"); setError(null); }} hitSlop={8} testID="auth-forgot-link"><Text style={s.link}>Forgot your password?</Text></Pressable>
          )}
          <Text style={s.note}>Same account as the WorldLoom web app.</Text>
        </Animated.View>
        )}
      </KeyboardAwareScrollView>
    </View>
  );
}

const useStyles = makeStyles((c, f) => ({
  root: { flex: 1, backgroundColor: c.surface },
  hero: { position: "absolute", top: 0, left: 0, right: 0, height: "62%" },
  heroFade: { position: "absolute", top: 0, left: 0, right: 0, height: "64%" },
  content: { flexGrow: 1, justifyContent: "flex-end", paddingHorizontal: 24, gap: 28 },
  brandBlock: { gap: 10 },
  brand: { fontFamily: f.heading, fontSize: 44, lineHeight: 50, color: c.onSurface },
  tagline: { fontFamily: f.prose, fontSize: 18, lineHeight: 26, color: c.onSurfaceSecondary },
  form: { gap: 16 },
  segment: { flexDirection: "row", borderWidth: 1, borderColor: c.border, borderRadius: 4, padding: 3, backgroundColor: c.surfaceSecondary },
  segBtn: { flex: 1, height: 40, alignItems: "center", justifyContent: "center", borderRadius: 2 },
  segBtnActive: { backgroundColor: c.surfaceTertiary, borderWidth: 1, borderColor: c.brandLine },
  segText: { fontFamily: f.uiMedium, fontSize: 14, color: c.muted },
  segTextActive: { color: c.onSurface },
  error: { fontFamily: f.ui, fontSize: 14, color: c.error },
  note: { fontFamily: f.ui, fontSize: 12, color: c.muted, textAlign: "center" },
  link: { fontFamily: f.uiMedium, fontSize: 14, color: c.brandPrimary, textAlign: "center" },
  noticeTitle: { fontFamily: f.heading, fontSize: 26, lineHeight: 32, color: c.onSurface },
}));
