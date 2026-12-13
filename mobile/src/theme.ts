// Design tokens for WorldLoom Mobile. Dark only.
// Keys match the "color" block of /app/design_guidelines.json (ledger app shell).
// Campaign skins (manuscript, settlement) override the same keys, so every
// component follows the campaign it is showing through <SkinProvider>.

import { createContext, createElement, ReactNode, useContext, useMemo } from "react";
import { Appearance, StyleSheet } from "react-native";

export type ColorScheme = "light" | "dark";

const dark = {
  surface: "#15110E", // void: screen canvas
  onSurface: "#EDE3D1", // parchment
  surfaceSecondary: "#1C1714", // tome: cards, sheets
  onSurfaceSecondary: "#B9AC98", // ash
  surfaceTertiary: "#241D19", // surface: inputs, chips
  onSurfaceTertiary: "#857868", // dust
  surfaceInverse: "#EDE3D1",
  onSurfaceInverse: "#15110E",
  muted: "#857868",

  brand: "#C9594C",
  onBrand: "#EDE3D1",
  brandPrimary: "#C9594C",
  onBrandPrimary: "#EDE3D1",
  brandSecondary: "#D2453A",
  onBrandSecondary: "#EDE3D1",
  brandTertiary: "#3A2F28",
  onBrandTertiary: "#EDE3D1",
  brandSoft: "rgba(201,89,76,0.10)", // selected card fill
  brandLine: "rgba(201,89,76,0.30)", // gold-frame border

  success: "#5E9C8A",
  onSuccess: "#15110E",
  warning: "#B08A5A",
  onWarning: "#15110E",
  error: "#D2453A",
  onError: "#EDE3D1",
  info: "#72B5A3",
  onInfo: "#15110E",
  arcane: "#B08A5A", // AI narration and suggestions
  arcaneSoft: "rgba(176,138,90,0.10)",

  border: "#3A2F28",
  borderStrong: "#C9594C",
  divider: "#3A2F28",
  scrim: "rgba(10,8,6,0.72)",
};

export type ThemeColors = typeof dark;
export type SkinName = "ledger" | "manuscript" | "settlement";

const manuscript: ThemeColors = {
  ...dark,
  surface: "#120D0A",
  onSurface: "#EADBC0",
  surfaceSecondary: "#1A130F",
  onSurfaceSecondary: "#BFAE90",
  surfaceTertiary: "#231A14",
  onSurfaceTertiary: "#86765F",
  muted: "#86765F",
  brand: "#C7402F",
  brandPrimary: "#C7402F",
  onBrandPrimary: "#F3E6CC",
  brandSecondary: "#D9412F",
  brandTertiary: "#3D2E22",
  brandSoft: "rgba(199,64,47,0.10)",
  brandLine: "rgba(199,64,47,0.30)",
  success: "#7C9447",
  arcane: "#B8954F",
  arcaneSoft: "rgba(184,149,79,0.10)",
  warning: "#B8954F",
  border: "#3D2E22",
  borderStrong: "#C7402F",
  divider: "#3D2E22",
};

const settlement: ThemeColors = {
  ...dark,
  surface: "#1A1612",
  onSurface: "#EFE4D0",
  surfaceSecondary: "#241F19",
  onSurfaceSecondary: "#BCAD92",
  surfaceTertiary: "#2E2820",
  onSurfaceTertiary: "#86785F",
  muted: "#86785F",
  brand: "#E3C494",
  brandPrimary: "#E3C494",
  onBrandPrimary: "#1A1612",
  brandSecondary: "#C65A3F",
  brandTertiary: "#5B4B36",
  brandSoft: "rgba(227,196,148,0.10)",
  brandLine: "rgba(227,196,148,0.30)",
  error: "#C65A3F",
  success: "#7FA05A",
  arcane: "#C1A36D",
  arcaneSoft: "rgba(193,163,109,0.10)",
  warning: "#C1A36D",
  border: "#5B4B36",
  borderStrong: "#E3C494",
  divider: "#5B4B36",
};

// Font family names registered in app/_layout.tsx (expo-font).
const baseFonts = {
  heading: "Fraunces-SemiBold",
  headingRegular: "Fraunces-Regular",
  prose: "Newsreader-Regular",
  proseItalic: "Newsreader-Italic",
  proseMedium: "Newsreader-Medium",
  ui: "InstrumentSans-Regular",
  uiMedium: "InstrumentSans-Medium",
  uiBold: "InstrumentSans-SemiBold",
  mono: "IBMPlexMono-Regular",
  monoBold: "IBMPlexMono-SemiBold",
};
export type ThemeFonts = typeof baseFonts;

const skinFonts: Record<SkinName, ThemeFonts> = {
  ledger: baseFonts,
  manuscript: { ...baseFonts, heading: "IMFellEnglishSC-Regular", headingRegular: "IMFellEnglishSC-Regular", prose: "IMFellEnglish-Regular", proseItalic: "IMFellEnglish-Italic", proseMedium: "IMFellEnglish-Regular" },
  settlement: { ...baseFonts, heading: "Bitter-SemiBold", headingRegular: "Bitter-SemiBold", prose: "Lora-Regular", proseItalic: "Lora-Italic", proseMedium: "Lora-Regular" },
};

export const FONT_FILES = {
  "Fraunces-SemiBold": require("../assets/fonts/Fraunces-SemiBold.ttf"),
  "Fraunces-Regular": require("../assets/fonts/Fraunces-Regular.ttf"),
  "Newsreader-Regular": require("../assets/fonts/Newsreader-Regular.ttf"),
  "Newsreader-Italic": require("../assets/fonts/Newsreader-Italic.ttf"),
  "Newsreader-Medium": require("../assets/fonts/Newsreader-Medium.ttf"),
  "InstrumentSans-Regular": require("../assets/fonts/InstrumentSans-Regular.ttf"),
  "InstrumentSans-Medium": require("../assets/fonts/InstrumentSans-Medium.ttf"),
  "InstrumentSans-SemiBold": require("../assets/fonts/InstrumentSans-SemiBold.ttf"),
  "IBMPlexMono-Regular": require("../assets/fonts/IBMPlexMono-Regular.ttf"),
  "IBMPlexMono-SemiBold": require("../assets/fonts/IBMPlexMono-SemiBold.ttf"),
  "IMFellEnglish-Regular": require("../assets/fonts/IMFellEnglish-Regular.ttf"),
  "IMFellEnglish-Italic": require("../assets/fonts/IMFellEnglish-Italic.ttf"),
  "IMFellEnglishSC-Regular": require("../assets/fonts/IMFellEnglishSC-Regular.ttf"),
  "Bitter-SemiBold": require("../assets/fonts/Bitter-SemiBold.ttf"),
  "Lora-Regular": require("../assets/fonts/Lora-Regular.ttf"),
  "Lora-Italic": require("../assets/fonts/Lora-Italic.ttf"),
};

export const skins: Record<SkinName, ThemeColors> = { ledger: dark, manuscript, settlement };
export const spacing = { xs: 4, sm: 8, md: 12, lg: 16, xl: 24, xxl: 32, xxxl: 48 };
export const radius = { sm: 2, md: 4, lg: 8, pill: 999 };

export const defaultScheme = "dark" satisfies ColorScheme;
export const themes: { light?: ThemeColors; dark: ThemeColors } = { dark };
export const colors = dark;

export function setColorScheme(scheme: ColorScheme | null) {
  Appearance.setColorScheme?.(scheme ?? "unspecified");
}
setColorScheme?.(defaultScheme);

const SkinContext = createContext<SkinName>("ledger");

export function SkinProvider({ skin, children }: { skin?: string | null; children: ReactNode }) {
  const name: SkinName = skin === "manuscript" || skin === "settlement" ? skin : "ledger";
  return createElement(SkinContext.Provider, { value: name }, children);
}

export function useTheme(): { scheme: ColorScheme; skin: SkinName; colors: ThemeColors; fonts: ThemeFonts } {
  const skin = useContext(SkinContext);
  return { scheme: "dark", skin, colors: skins[skin], fonts: skinFonts[skin] };
}

// Themed StyleSheet: built from the active skin's colors and fonts.
export function makeStyles<T extends StyleSheet.NamedStyles<T> | StyleSheet.NamedStyles<any>>(
  factory: (colors: ThemeColors, fonts: ThemeFonts) => T & StyleSheet.NamedStyles<any>,
): () => T {
  return function useStyles(): T {
    const { colors: c, fonts } = useTheme();
    return useMemo(() => StyleSheet.create(factory(c, fonts)), [c, fonts]);
  };
}
