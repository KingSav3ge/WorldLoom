import { createContext, ReactNode, useCallback, useContext, useEffect, useState } from "react";

import { ApiError, api, currentRefreshToken, loadTokens, saveTokens } from "@/src/api";
import { queryClient } from "@/src/query-client";

export type User = { user_id: string; email?: string; name?: string; role?: string; auth?: string };
export type SignedIn = { user: User; token: string; refresh_token?: string };
type Ctx = {
  user: User | null;
  loading: boolean;
  signIn: (data: SignedIn) => Promise<void>;
  signOut: () => Promise<void>;
};

const AuthContext = createContext<Ctx | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    (async () => {
      try {
        if (await loadTokens()) setUser(await api<User>("/auth/me"));
      } catch (e) {
        // Only a clear "not signed in" drops the sign-in; a phone that is offline keeps it for next time.
        if (e instanceof ApiError && e.status === 401) await saveTokens(null, null);
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  const signIn = useCallback(async (data: SignedIn) => {
    await saveTokens(data.token, data.refresh_token ?? null);
    setUser(data.user);
  }, []);

  const signOut = useCallback(async () => {
    try {
      await api("/signtide/signout", { method: "POST", body: { refresh_token: currentRefreshToken() ?? undefined } });
      await api("/auth/logout", { method: "POST" });
    } catch { /* the tokens are dropped below either way */ }
    await saveTokens(null, null);
    queryClient.clear();
    setUser(null);
  }, []);

  return <AuthContext.Provider value={{ user, loading, signIn, signOut }}>{children}</AuthContext.Provider>;
}

export const useAuth = () => useContext(AuthContext)!;
