import { useEffect, useState } from "react";
import { ScrollView, Text, TextInput, View } from "react-native";

import { elapsedLabel } from "@/src/api";
import { Btn, Chip, Label } from "@/src/components/ui";
import { makeStyles, useTheme } from "@/src/theme";

const LABEL: Record<string, string> = { speak: "Speak", offer: "Offer", counteroffer: "Counteroffer", accept: "Accept", decline: "Decline", withdraw: "Withdraw" };
const termsText = (t: any) => `${t.quantity} ${t.material} from ${t.from || "?"} to ${t.to || "?"}`;

export function CommunicationPanel({ view, blocked, onPrepare }: { view: any; blocked: boolean; onPrepare: (b: any) => void }) {
  const s = useStyles();
  const { colors } = useTheme();
  const cc = view.communication_control;
  const targets: any[] = (cc?.channels || []).flatMap((ch: any) => ch.participants.map((p: any) => ({ ...p, channel_id: ch.channel_id })));
  const [to, setTo] = useState("");
  const [command, setCommand] = useState("speak");
  const [words, setWords] = useState("");
  const [terms, setTerms] = useState({ from: "", to: "", material: "grain", quantity: "1", authority_id: "" });
  const [counter, setCounter] = useState<string | null>(null);
  useEffect(() => { setWords(""); setCounter(null); }, [view.revision]);
  if (!targets.length && !(cc?.offers || []).length) return null;
  const target = targets.find((t) => `${t.channel_id}|${t.actor_id}` === to) || targets[0];
  const cmds: string[] = [...(target?.supported_commands || []), ...(counter ? ["counteroffer"] : [])];
  const cmd = cmds.includes(command) ? command : cmds[0];
  const isOffer = ["offer", "counteroffer"].includes(cmd);

  const send = () => {
    const details = isOffer ? { terms: { ...terms, quantity: Number(terms.quantity) }, ...(cmd === "counteroffer" ? { counter_to: counter } : {}) } : {};
    onPrepare({ command: cmd, recipient: target.actor_id, channel_id: target.channel_id, details, intention: words, termsText: isOffer ? termsText(terms) : null });
  };
  const answer = (o: any, c: string) => {
    if (c === "counteroffer") {
      setCounter(o.offer_id); setCommand("counteroffer");
      setTerms({ from: o.terms.to, to: o.terms.from, material: o.terms.material, quantity: String(o.terms.quantity), authority_id: "" });
      return;
    }
    const other = o.offerer === view.actor_id ? o.recipient : o.offerer;
    onPrepare({ command: c, recipient: other, channel_id: o.channel_id, details: { offer_id: o.offer_id, terms_digest: o.terms_digest }, intention: words, termsText: termsText(o.terms) });
  };

  return (
    <View style={s.panel} testID="communication-panel">
      <Label style={{ fontSize: 10 }}>Speech & offers · recorded as testimony</Label>
      {(cc.offers || []).map((o: any) => (
        <View key={o.offer_id} style={s.offer} testID={`offer-${o.offer_id}`}>
          <Text style={[s.small, { color: colors.brandPrimary }]}>Proposed (not yet accepted)</Text>
          <Text style={s.text}>{termsText(o.terms)}</Text>
          <View style={s.wrap}>
            {(o.supported_commands || []).map((x: any) => (
              <Btn key={x.command} small variant="outline" title={LABEL[x.command] || x.command} disabled={blocked || (x.command !== "counteroffer" && !words.trim())}
                onPress={() => answer(o, x.command)} testID={`offer-${x.command}-${o.offer_id}`} />
            ))}
          </View>
        </View>
      ))}
      {targets.length > 0 && (
        <>
          <Label style={{ fontSize: 10 }} color={colors.muted}>To</Label>
          <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={s.chips} testID="communication-recipient-select">
            {targets.map((t) => { const k = `${t.channel_id}|${t.actor_id}`; return <Chip key={k} label={t.actor_id} active={target === t} onPress={() => setTo(k)} testID={`communication-to-${t.actor_id}`} />; })}
          </ScrollView>
          <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={s.chips} testID="communication-command-select">
            {cmds.map((c) => <Chip key={c} label={LABEL[c] || c} active={cmd === c} onPress={() => setCommand(c)} testID={`communication-cmd-${c}`} />)}
          </ScrollView>
        </>
      )}
      {isOffer && (
        <View style={s.terms} testID="communication-terms">
          {(["from", "to", "material", "quantity", "authority_id"] as const).map((k) => (
            <TextInput key={k} value={terms[k]} onChangeText={(v) => setTerms({ ...terms, [k]: v })} placeholder={k.replace("_", " ")} placeholderTextColor={colors.muted}
              keyboardType={k === "quantity" ? "number-pad" : "default"} style={[s.input, s.termInput]} testID={`communication-term-${k}`} />
          ))}
        </View>
      )}
      <TextInput value={words} onChangeText={setWords} multiline placeholder="Your exact words…" placeholderTextColor={colors.muted} style={[s.input, { minHeight: 72 }]} testID="communication-words" />
      {targets.length > 0 && <Btn title={`Review ${LABEL[cmd] || cmd}`} variant="outline" disabled={blocked || !words.trim()} onPress={send} testID="communication-review-button" full />}
    </View>
  );
}

function Proc({ p, blocked, onPrepare }: { p: any; blocked: boolean; onPrepare: (p: any, c: string, d: any, i: string) => void }) {
  const s = useStyles();
  const { colors } = useTheme();
  const [secs, setSecs] = useState("60");
  const r = p.received || {};
  return (
    <View style={s.offer} testID={`process-${r.process_id}`}>
      <Text style={s.text}>{p.title || r.title || r.kind || "Process"}  <Text style={s.small}>{p.status || r.status}</Text></Text>
      {(r.worked_seconds != null || r.remaining_seconds != null) && <Text style={s.small}>Received progress: {elapsedLabel(r.worked_seconds || 0)} worked · {elapsedLabel(r.remaining_seconds || 0)} remaining</Text>}
      <View style={s.wrap}>
        {(p.commands || []).map((c: string) => c === "advance" ? (
          <View key={c} style={{ flexDirection: "row", gap: 8, alignItems: "center" }}>
            <TextInput value={secs} onChangeText={(v) => setSecs(v.replace(/\D/g, ""))} keyboardType="number-pad" style={[s.input, { width: 72, minHeight: 40 }]} placeholderTextColor={colors.muted} testID={`process-seconds-${r.process_id}`} />
            <Btn small variant="outline" title="Advance s" disabled={blocked || !(Number(secs) > 0)} testID={`process-advance-${r.process_id}`}
              onPress={() => onPrepare(p, "advance", { seconds: Number(secs) }, `Advance this process by ${secs} seconds.`)} />
          </View>
        ) : (
          <Btn key={c} small variant="outline" title={c[0].toUpperCase() + c.slice(1)} disabled={blocked} testID={`process-${c}-${r.process_id}`}
            onPress={() => onPrepare(p, c, {}, `${c[0].toUpperCase()}${c.slice(1)} this process.`)} />
        ))}
      </View>
    </View>
  );
}

export function ProcessPanel({ view, blocked, onPrepare }: { view: any; blocked: boolean; onPrepare: (p: any, c: string, d: any, i: string) => void }) {
  const s = useStyles();
  const list: any[] = view.process_control?.processes || [];
  if (!list.length) return null;
  return (
    <View style={s.panel} testID="process-panel">
      <Label style={{ fontSize: 10 }}>Ongoing work · pause, resume or advance by exact seconds</Label>
      {list.map((p, i) => <Proc key={p.received?.process_id || i} p={p} blocked={blocked} onPrepare={onPrepare} />)}
    </View>
  );
}

const useStyles = makeStyles((c, f) => ({
  panel: { gap: 10, padding: 14, borderWidth: 1, borderColor: c.border, borderRadius: 4, backgroundColor: c.surfaceSecondary },
  offer: { gap: 6, padding: 12, borderWidth: 1, borderColor: c.brandLine, borderRadius: 4 },
  text: { fontFamily: f.uiMedium, fontSize: 14, color: c.onSurface },
  small: { fontFamily: f.ui, fontSize: 12, color: c.muted },
  wrap: { flexDirection: "row", flexWrap: "wrap", gap: 8, marginTop: 4 },
  chips: { gap: 8, alignItems: "center", height: 44 },
  terms: { flexDirection: "row", flexWrap: "wrap", gap: 8 },
  input: { minHeight: 44, borderWidth: 1, borderColor: c.border, borderRadius: 4, backgroundColor: c.surface, paddingHorizontal: 12, paddingVertical: 10, color: c.onSurface, fontFamily: f.ui, fontSize: 15, textAlignVertical: "top" },
  termInput: { width: "47%" },
}));
