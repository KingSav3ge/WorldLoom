import { Loading } from "@/src/components/ui";

// AuthGate in app/_layout.tsx sends the player to the Library or the sign-in screen.
export default function Index() {
  return <Loading text="Connecting to the Fulcrum Engine…" testID="auth-loading" />;
}
