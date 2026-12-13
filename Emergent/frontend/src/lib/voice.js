import { useState } from "react";
import { toast } from "sonner";
import { api, errMsg } from "@/lib/api";

const KEY = "ww.voice";
const read = () => { try { return JSON.parse(localStorage.getItem(KEY)) || {}; } catch { return {}; } };

// Whisper accepts ISO-639-1 codes; "" lets it detect the language itself.
export const VOICE_LANGUAGES = [
  ["", "Detect automatically"], ["en", "English"], ["es", "Español"], ["fr", "Français"], ["de", "Deutsch"],
  ["it", "Italiano"], ["pt", "Português"], ["nl", "Nederlands"], ["pl", "Polski"], ["ru", "Русский"],
  ["uk", "Українська"], ["tr", "Türkçe"], ["ar", "العربية"], ["hi", "हिन्दी"], ["ja", "日本語"],
  ["ko", "한국어"], ["zh", "中文"], ["sv", "Svenska"], ["da", "Dansk"], ["no", "Norsk"], ["fi", "Suomi"],
];

export const voicePref = (k) => read()[k];

export const useVoicePref = (k, initial) => {
  const [value, setValue] = useState(() => read()[k] ?? initial);
  const set = (v) => { localStorage.setItem(KEY, JSON.stringify({ ...read(), [k]: v })); setValue(v); };
  return [value, set];
};

let current = null;
// One voice at a time: a new reading stops the previous one.
export const playAudio = (base64) => {
  current?.pause();
  current = new Audio(`data:audio/mp3;base64,${base64}`);
  return current.play();
};

// Speaks segments in order: {text, speaker}. speaker is the engine's attribution (none = the narrator voice).
// A failed line keeps its text on screen and is skipped; play is never blocked. A new call stops the previous one.
let queue = 0;
const playToEnd = (base64) => new Promise((resolve, reject) => {
  current?.pause();
  current = new Audio(`data:audio/mp3;base64,${base64}`);
  current.onended = resolve;
  current.onerror = resolve;
  current.play().catch(reject);
});

export const speak = async (segments) => {
  const mine = ++queue;
  current?.pause();
  let failed = false;
  for (const seg of segments) {
    if (mine !== queue) return;
    if (!seg.text?.trim()) continue;
    try {
      const { data } = await api.post("/voice/tts", { text: seg.text, engine: "openai", speaker: seg.speaker || null }, { timeout: 90000 });
      if (mine !== queue) return;
      await playToEnd(data.audio_base64);
    } catch (e) {
      // Browsers may block sound that starts without a tap; say so instead of failing silently.
      if (e?.name === "NotAllowedError") { toast.error("Your browser blocked automatic sound. Tap Read aloud once to allow it."); return; }
      if (!failed) toast.error(errMsg(e, "Voice is unavailable right now. The text is shown; play continues."));
      failed = true;
    }
  }
};

// Spans of `text` in reading order: each labelled receipt (receipt.lines, the engine's speakers) found in it is read line
// by line in its speaker's voice; everything else is the narrator. Only the engine's own words are read.
const labelledSpans = (text, receipts) => {
  const labelled = receipts.filter((x) => x?.lines?.length && x.text);
  const out = [];
  let pos = 0;
  for (;;) {
    let best = null;
    for (const x of labelled) {
      const i = text.indexOf(x.text, pos);
      if (i >= 0 && (!best || i < best.i || (i === best.i && x.text.length > best.x.text.length))) best = { i, x };
    }
    if (!best) break;
    if (best.i > pos) out.push({ text: text.slice(pos, best.i), speaker: null });
    best.x.lines.forEach((l) => out.push({ text: l.text, speaker: l.speaker || null }));
    pos = best.i + best.x.text.length;
  }
  if (!out.length) return null;
  if (pos < text.length) out.push({ text: text.slice(pos), speaker: null });
  return out.reduce((acc, s) => {
    const text = s.text.trim();
    const last = acc[acc.length - 1];
    if (!text) return acc;
    if (last && last.speaker === s.speaker) last.text = `${last.text} ${text}`; else acc.push({ text, speaker: s.speaker });
    return acc;
  }, []);
};

// Engine attribution only: a communication result has its speaker and words; a Rise result whose receipts carry
// `lines` is read with the cast; anything else (older receipts, 1415 results) is narrator text.
export const resultSegments = (r, receipts = []) => {
  if (r.speaker && r.utterance) return [{ text: r.utterance, speaker: r.speaker }];
  return labelledSpans(r.text || "", receipts) || [{ text: r.narration || r.text, speaker: null }];
};
