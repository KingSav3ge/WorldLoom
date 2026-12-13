import { useRef, useState } from "react";
import { Linking, Platform, View } from "react-native";
import {
  getRecordingPermissionsAsync, RecordingPresets, requestRecordingPermissionsAsync, setAudioModeAsync, useAudioRecorder,
} from "expo-audio";

import { errMsg, upload } from "@/src/api";
import { useToast } from "@/src/components/toast";
import { Body, Btn, Heading, Label, Sheet } from "@/src/components/ui";

type Ask = null | "explain" | "denied" | "blocked";

// Speech is only typed into the editable draft; the player still reviews and confirms.
export function useSpeak(onText: (text: string) => void) {
  const toast = useToast();
  const recorder = useAudioRecorder(RecordingPresets.HIGH_QUALITY);
  const [state, setState] = useState<"idle" | "recording" | "transcribing">("idle");
  const [ask, setAsk] = useState<Ask>(null);
  const asked = useRef(0);

  const start = async () => {
    try {
      await setAudioModeAsync({ allowsRecording: true, playsInSilentMode: true });
      await recorder.prepareToRecordAsync();
      recorder.record();
      setState("recording");
    } catch (e) {
      toast(errMsg(e, "The microphone could not start"), "error");
    }
  };

  const stop = async () => {
    setState("transcribing");
    try {
      await recorder.stop();
      await setAudioModeAsync({ allowsRecording: false });
      const uri = recorder.uri;
      if (!uri) throw new Error("Nothing was recorded");
      const form = new FormData();
      if (Platform.OS === "web") form.append("file", await (await fetch(uri)).blob(), "action.webm");
      else form.append("file", { uri, name: "action.m4a", type: "audio/m4a" } as any);
      const data = await upload<{ text: string }>("/voice/stt", form);
      if (data.text) onText(data.text);
    } catch (e) {
      toast(errMsg(e, "Could not transcribe that recording"), "error");
    } finally {
      setState("idle");
    }
  };

  const toggle = async () => {
    if (state === "recording") return stop();
    if (state !== "idle") return;
    const perm = await getRecordingPermissionsAsync();
    if (perm.granted) return start();
    if (!perm.canAskAgain || asked.current >= 2) return setAsk("blocked");
    setAsk(perm.status === "undetermined" ? "explain" : "denied");
  };

  const request = async () => {
    asked.current += 1;
    const r = await requestRecordingPermissionsAsync();
    if (r.granted) { setAsk(null); start(); return; }
    setAsk(!r.canAskAgain || asked.current >= 2 ? "blocked" : "denied");
  };

  const sheet = (
    <Sheet visible={!!ask} onClose={() => setAsk(null)} testID="mic-permission-sheet">
      <View style={{ gap: 14 }}>
        <Label>Speak instead of typing</Label>
        <Heading size={22}>{ask === "blocked" ? "Microphone is turned off" : "Use your microphone?"}</Heading>
        <Body muted>
          {ask === "blocked"
            ? "WorldLoom can't hear you until you allow the microphone in Settings. You can still type your words."
            : ask === "denied"
              ? "Without the microphone, Speak can't write your words for you. Your speech is only turned into text in the box; nothing is sent to the engine until you review it."
              : "Say what your character does and WorldLoom writes it into the box for you to edit. Nothing is sent to the engine until you review it."}
        </Body>
        {ask === "blocked"
          ? <Btn title="Open Settings" icon="settings" onPress={() => { setAsk(null); Linking.openSettings(); }} testID="mic-open-settings" full />
          : <Btn title={ask === "denied" ? "Ask again" : "Allow microphone"} icon="mic" onPress={request} testID="mic-allow-button" full />}
        <Btn title="Not now" variant="ghost" onPress={() => setAsk(null)} testID="mic-not-now" full />
      </View>
    </Sheet>
  );
  return { state, toggle, sheet };
}
