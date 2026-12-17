import { useState } from "react";
import { Pressable, Text, View } from "react-native";
import { Image } from "expo-image";
import { LinearGradient } from "expo-linear-gradient";
import { KeyboardAwareScrollView } from "react-native-keyboard-controller";
import Animated, { FadeInDown } from "react-native-reanimated";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { api, errMsg } from "@/src/api";
import { useAuth, User } from "@/src/auth";
import { Btn, Field, Label } from "@/src/components/ui";
import { makeStyles, useTheme } from "@/src/theme";

export default function SignIn() {
  const s = useStyles();
  const { colors } = useTheme();
  const insets = useSafeAreaInsets();
  const { signIn } = useAuth();
  const [mode, setMode] = useState<"login" | "register">("login");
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
      const data = await api<{ user: User; token: string }>(mode === "login" ? "/auth/login" : "/auth/register", {
        method: "POST", body: mode === "login" ? { email: email.trim(), password } : { email: email.trim(), password, name: name.trim() || undefined },
      });
      await signIn(data);
    } catch (e) {
      setError(errMsg(e));
    } finally {
      setBusy(false);
    }
  };

  return (
    <View style={s.root} testID="sign-in-screen">
      <Image source={require("../assets/images/hero.jpg")} style={s.hero} contentFit="cover" transition={400} />
      <LinearGradient colors={["transparent", colors.scrim, colors.surface]} locations={[0, 0.45, 0.72]} style={s.heroFade} />
      <KeyboardAwareScrollView bottomOffset={24} keyboardShouldPersistTaps="handled"
        contentContainerStyle={[s.content, { paddingTop: insets.top + 24, paddingBottom: insets.bottom + 24 }]}>
        <Animated.View entering={FadeInDown.duration(500)} style={s.brandBlock}>
          {/* The studio name keeps its own mixed case, so this line is typed in capitals instead of styled. */}
          <Label style={{ textTransform: "none" }}>T!DEMarch STUDIOS · FULCRUM ENGINE</Label>
          <Text style={s.brand} testID="sign-in-brand">WorldLoom</Text>
          <Text style={s.tagline}>History and fiction, played as a story. Every action is checked and recorded by the engine.</Text>
        </Animated.View>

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
          <Field label="Password" value={password} onChangeText={setPassword} placeholder={mode === "register" ? "At least 6 characters" : "Your password"}
            secureTextEntry textContentType="password" returnKeyType="go" onSubmitEditing={submit} testID="auth-password-input" />
          {!!error && <Text style={s.error} testID="auth-error">{error}</Text>}
          <Btn title={mode === "login" ? "Enter the Library" : "Create account"} onPress={submit} loading={busy} testID="auth-submit-button" full />
          <Text style={s.note}>Same account as the WorldLoom web app.</Text>
        </Animated.View>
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
}));
