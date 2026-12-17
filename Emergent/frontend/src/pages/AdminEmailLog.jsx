import { useState } from "react";
import { Navigate } from "react-router-dom";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { RotateCw } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { api, errMsg } from "@/lib/api";
import { useAuth } from "@/context/AuthContext";

const VALID = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;
const STATUS_STYLE = { sent: "text-gold", failed: "text-crimson", paused: "text-ash" };
const when = (iso) => new Date(iso).toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" });

const Filter = ({ label, value, onChange, options, testid }) => (
  <label className="flex items-center gap-2 text-xs text-dust"><span className="tactical-label">{label}</span>
    <select value={value} onChange={(e) => onChange(e.target.value)} className="h-9 bg-tome border border-line px-2 text-sm text-parchment" data-testid={testid}>
      <option value="">All</option>
      {options.map((o) => <option key={o.id} value={o.id}>{o.label}</option>)}
    </select>
  </label>
);

const ResendDialog = ({ row, onClose, onDone }) => {
  const [to, setTo] = useState(row?.to || "");
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  const send = async () => {
    if (!VALID.test(to.trim())) { setErr("Enter a valid email address"); return; }
    setBusy(true); setErr("");
    try {
      const { data } = await api.post(`/admin/email/log/${row.email_id}/resend`, { to: to.trim() }, { timeout: 60000 });
      if (data.status === "sent") toast.success(`Resent to ${data.to}`);
      else toast.error(`Resend ${data.status}: ${data.reason || "no reason given"}`);
      onDone(data);
    } catch (e) { setErr(errMsg(e)); } finally { setBusy(false); }
  };
  return (
    <Dialog open={!!row} onOpenChange={(o) => !o && onClose()}>
      <DialogContent className="bg-tome border-line w-[calc(100vw-1.5rem)] sm:w-full" data-testid="email-resend-dialog">
        <DialogHeader>
          <DialogTitle className="font-heading text-parchment">Resend email</DialogTitle>
          <DialogDescription className="text-dust">“{row?.subject}”. The same content is sent again and logged as a new row. The original stays as it is.</DialogDescription>
        </DialogHeader>
        <label className="block space-y-1.5"><span className="tactical-label">Send to</span>
          <Input value={to} onChange={(e) => { setTo(e.target.value); setErr(""); }} className="bg-void border-line" data-testid="email-resend-address-input" /></label>
        {err && <p className="text-sm text-crimson" data-testid="email-resend-error">{err}</p>}
        <DialogFooter>
          <Button variant="outline" className="border-line" onClick={onClose} data-testid="email-resend-cancel">Cancel</Button>
          <Button onClick={send} disabled={busy} className="bg-gold text-void hover:bg-parchment" data-testid="email-resend-confirm">{busy ? "Sending…" : "Resend"}</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
};

const Row = ({ r, onResend }) => (
  <tr className="border-t border-line align-top" data-testid={`email-row-${r.email_id}`}>
    <td className="py-2 pr-4 whitespace-nowrap text-dust">{when(r.created_at)}</td>
    <td className="py-2 pr-4 text-ash">{r.type_label}</td>
    <td className="py-2 pr-4 text-parchment break-all" data-testid={`email-row-to-${r.email_id}`}>{r.to}</td>
    <td className={`py-2 pr-4 ${STATUS_STYLE[r.status] || ""}`} data-testid={`email-row-status-${r.email_id}`}>{r.status}{r.resend_of && <span className="block text-[10px] text-dust" data-testid={`email-row-resend-of-${r.email_id}`}>resend of …{r.resend_of.slice(-6)}</span>}</td>
    <td className="py-2 pr-4 text-ash">{r.attempts}</td>
    <td className="py-2 pr-4 text-dust text-xs max-w-[16rem]">{r.reason || "—"}</td>
    <td className="py-2">{r.resendable
      ? <button onClick={() => onResend(r)} className="inline-flex items-center gap-1 text-xs text-gold hover:text-parchment" data-testid={`email-row-resend-${r.email_id}`}><RotateCw size={12} /> Resend</button>
      : r.status === "failed" && <span className="text-[10px] text-dust">content not kept</span>}</td>
  </tr>
);

export default function AdminEmailLog() {
  const { user } = useAuth();
  const qc = useQueryClient();
  const [status, setStatus] = useState("");
  const [kind, setKind] = useState("");
  const [resending, setResending] = useState(null);
  const isAdmin = user?.role === "admin";
  const { data: types = [] } = useQuery({ queryKey: ["email-types"], enabled: isAdmin, queryFn: () => api.get("/admin/email/types").then((r) => r.data) });
  const { data: rows, error } = useQuery({ queryKey: ["email-log", status, kind], enabled: isAdmin,
    queryFn: () => api.get("/admin/email/log", { params: { limit: 200, status: status || undefined, kind: kind || undefined } }).then((r) => r.data) });
  if (user && !isAdmin) return <Navigate to="/library" replace />;
  const label = Object.fromEntries(types.map((t) => [t.id, t.label]));
  return (
    <div className="mx-auto max-w-6xl px-6 sm:px-10 py-14 space-y-8" data-testid="admin-email-log-page">
      <h1 className="font-heading text-4xl sm:text-5xl text-parchment">Email log</h1>
      <p className="text-sm text-dust max-w-2xl">Every email the app sent or tried to send, newest first. Resend a failed one to the same or a corrected address.</p>
      <div className="flex flex-wrap gap-6">
        <Filter label="Status" value={status} onChange={setStatus} testid="email-filter-status"
          options={[{ id: "sent", label: "Sent" }, { id: "failed", label: "Failed" }, { id: "paused", label: "Paused" }]} />
        <Filter label="Type" value={kind} onChange={setKind} options={types} testid="email-filter-type" />
      </div>
      {error && <p className="text-crimson" data-testid="email-log-error">{errMsg(error)}</p>}
      <div className="overflow-x-auto border border-line p-4">
        <table className="w-full text-sm" data-testid="email-log-table">
          <thead><tr className="text-left tactical-label"><th className="pb-2 pr-4">Time</th><th className="pb-2 pr-4">Type</th><th className="pb-2 pr-4">Recipient</th>
            <th className="pb-2 pr-4">Status</th><th className="pb-2 pr-4">Attempts</th><th className="pb-2 pr-4">Reason</th><th className="pb-2" /></tr></thead>
          <tbody>{(rows || []).map((r) => <Row key={r.email_id} r={{ ...r, type_label: label[r.kind] || r.kind }} onResend={setResending} />)}</tbody>
        </table>
        {rows && !rows.length && <p className="text-sm text-dust py-4" data-testid="email-log-empty">No emails match these filters.</p>}
      </div>
      {resending && <ResendDialog row={resending} onClose={() => setResending(null)}
        onDone={() => { setResending(null); qc.invalidateQueries({ queryKey: ["email-log"] }); }} />}
    </div>
  );
}
