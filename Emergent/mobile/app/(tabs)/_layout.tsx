import { Platform } from "react-native";
import { Tabs } from "expo-router";
import { NativeTabs } from "expo-router/unstable-native-tabs";
import { Feather } from "@react-native-vector-icons/feather";

import { useTheme } from "@/src/theme";

const useNativeTabs = Platform.OS === "ios" && parseInt(String(Platform.Version), 10) >= 26;

export default function TabsLayout() {
  const { colors, fonts } = useTheme();

  if (useNativeTabs) {
    return (
      <NativeTabs tintColor={colors.brandPrimary}>
        <NativeTabs.Trigger name="library">
          <NativeTabs.Trigger.Icon sf={{ default: "books.vertical", selected: "books.vertical.fill" }} />
          <NativeTabs.Trigger.Label>Library</NativeTabs.Trigger.Label>
        </NativeTabs.Trigger>
        <NativeTabs.Trigger name="campaigns">
          <NativeTabs.Trigger.Icon sf={{ default: "scroll", selected: "scroll.fill" }} />
          <NativeTabs.Trigger.Label>Campaigns</NativeTabs.Trigger.Label>
        </NativeTabs.Trigger>
        <NativeTabs.Trigger name="account">
          <NativeTabs.Trigger.Icon sf={{ default: "person", selected: "person.fill" }} />
          <NativeTabs.Trigger.Label>Account</NativeTabs.Trigger.Label>
        </NativeTabs.Trigger>
      </NativeTabs>
    );
  }

  return (
    <Tabs
      screenOptions={{
        headerShown: false,
        tabBarActiveTintColor: colors.brandPrimary,
        tabBarInactiveTintColor: colors.muted,
        tabBarStyle: {
          backgroundColor: colors.surfaceSecondary,
          borderTopColor: colors.border,
          ...(Platform.OS === "web" ? { height: 64 } : {}),
        },
        tabBarItemStyle: { alignSelf: "center" },
        tabBarLabelStyle: { fontFamily: fonts.mono, fontSize: 10, letterSpacing: 1.2, textTransform: "uppercase" },
        sceneStyle: { backgroundColor: colors.surface },
      }}>
      <Tabs.Screen name="library" options={{ title: "Library", tabBarButtonTestID: "tab-library", tabBarIcon: ({ color }) => <Feather name="book-open" size={21} color={color} /> }} />
      <Tabs.Screen name="campaigns" options={{ title: "Campaigns", tabBarButtonTestID: "tab-campaigns", tabBarIcon: ({ color }) => <Feather name="layers" size={21} color={color} /> }} />
      <Tabs.Screen name="account" options={{ title: "Account", tabBarButtonTestID: "tab-account", tabBarIcon: ({ color }) => <Feather name="user" size={21} color={color} /> }} />
    </Tabs>
  );
}
