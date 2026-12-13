import { createContext, ReactNode, useCallback, useContext, useEffect, useState } from "react";

import { api, loadToken, saveToken } from "@/src/api";
import { queryClient } from "@/src/query-client";

export type User = { user_id: string; email?: string; name?: string; role?: string; auth?: string };
type Ctx = {
  user: User | null;
  loading: boolean;
  signIn: (data: { user: User; token: string }) => Promise<void>;
  signOut: () => Promise<void>;
};

const AuthContext = createContext<Ctx | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    (async () => {
      try {
        if (await loadToken()) setUser(await api<User>("/auth/me"));
      } catch {
        await saveToken(null);
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  const signIn = useCallback(async (data: { user: User; token: string }) => {
    await saveToken(data.token);
    setUser(data.user);
  }, []);

  const signOut = useCallback(async () => {
    try { await api("/auth/logout", { method: "POST" }); } catch { /* the token is dropped below either way */ }
    await saveToken(null);
    queryClient.clear();
    setUser(null);
  }, []);

  return <AuthContext.Provider value={{ user, loading, signIn, signOut }}>{children}</AuthContext.Provider>;
}

export const useAuth = () => useContext(AuthContext)!;
