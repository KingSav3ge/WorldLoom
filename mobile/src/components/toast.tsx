import { createContext, ReactNode, useCallback, useContext, useRef, useState } from "react";
import { Text, View } from "react-native";
import Animated, { FadeInUp, FadeOutUp } from "react-native-reanimated";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { Feather } from "@react-native-vector-icons/feather";

import { makeStyles, useTheme } from "@/src/theme";

type Kind = "success" | "error" | "info";
type ToastState = { id: number; text: string; kind: Kind } | null;
const ToastContext = createContext<(text: string, kind?: Kind) => void>(() => {});

export function ToastProvider({ children }: { children: ReactNode }) {
  const [toast, setToast] = useState<ToastState>(null);
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const insets = useSafeAreaInsets();
  const styles = useStyles();
  const { colors } = useTheme();

  const show = useCallback((text: string, kind: Kind = "info") => {
    if (timer.current) clearTimeout(timer.current);
    setToast({ id: Date.now(), text, kind });
    timer.current = setTimeout(() => setToast(null), 3600);
  }, []);

  const tint = toast?.kind === "error" ? colors.error : toast?.kind === "success" ? colors.success : colors.arcane;
  return (
    <ToastContext.Provider value={show}>
      {children}
      {toast && (
        <View pointerEvents="none" style={[styles.wrap, { top: insets.top + 8 }]}>
          <Animated.View key={toast.id} entering={FadeInUp.duration(220)} exiting={FadeOutUp.duration(180)}
            style={[styles.toast, { borderLeftColor: tint }]} testID="app-toast">
            <Feather name={toast.kind === "error" ? "alert-circle" : toast.kind === "success" ? "check-circle" : "info"} size={16} color={tint} />
            <Text style={styles.text} testID="app-toast-text">{toast.text}</Text>
          </Animated.View>
        </View>
      )}
    </ToastContext.Provider>
  );
}

export const useToast = () => useContext(ToastContext);

const useStyles = makeStyles((c, f) => ({
  wrap: { position: "absolute", left: 16, right: 16, alignItems: "center" },
  toast: {
    flexDirection: "row", alignItems: "center", gap: 10, width: "100%", paddingVertical: 12, paddingHorizontal: 14,
    backgroundColor: c.surfaceTertiary, borderWidth: 1, borderColor: c.border, borderLeftWidth: 3, borderRadius: 4,
    shadowColor: "#000", shadowOpacity: 0.5, shadowRadius: 16, shadowOffset: { width: 0, height: 8 }, elevation: 8,
  },
  text: { flex: 1, color: c.onSurface, fontFamily: f.ui, fontSize: 14, lineHeight: 19 },
}));
