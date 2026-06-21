import { useEffect, useRef, useState } from "react";
import api from "@/api";
import PageHeader from "@/components/PageHeader";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Dialog, DialogContent, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { toast } from "sonner";
import { Upload, Sparkles, Send, Star, Eye } from "lucide-react";

export default function ReviewsPage() {
  const [items, setItems] = useState([]);
  const [uploading, setUploading] = useState(false);
  const [preview, setPreview] = useState(null);
  const fileRef = useRef();

  const load = () => api.get("/reviews").then((r) => setItems(r.data.items)).catch(() => {});
  useEffect(() => { load(); }, []);

  const onFile = async (file) => {
    if (!file) return;
    setUploading(true);
    const fd = new FormData();
    fd.append("file", file);
    try {
      const r = await api.post("/reviews/upload", fd, { headers: { "Content-Type": "multipart/form-data" } });
      toast.success(`Imported ${r.data.imported} users`);
      load();
    } catch { toast.error("Upload failed"); }
    finally { setUploading(false); }
  };

  const generate = async (id) => {
    try { await api.post(`/reviews/${id}/generate`); toast.success("Email generated"); load(); }
    catch { toast.error("Generation failed"); }
  };
  const send = async (id) => {
    try { const r = await api.post(`/reviews/${id}/send`); toast.success(r.data.simulated ? "Sent (simulated)" : "Email sent"); load(); }
    catch (e) { toast.error(e.response?.data?.detail || "Send failed"); }
  };

  const statusColor = (s) => s === "sent" ? "border-green-accent text-green-deep" : s === "ready" ? "border-blue-700/40 text-blue-800" : "border-ink/20 text-muted-foreground";

  return (
    <div className="px-8 lg:px-12 py-10" data-testid="reviews-page">
      <PageHeader overline="App Store Reviews" title="Ask, gracefully." subtitle="Upload a CSV of user emails, generate a warm personalized request, and send with a review deep link." />

      <div
        data-testid="csv-dropzone"
        onClick={() => fileRef.current?.click()}
        onDragOver={(e) => e.preventDefault()}
        onDrop={(e) => { e.preventDefault(); onFile(e.dataTransfer.files[0]); }}
        className="bg-white border-2 border-dashed border-ink/20 rounded-md p-10 text-center cursor-pointer hover:border-green-deep transition-colors mb-8"
      >
        <Upload className="h-7 w-7 mx-auto text-green-deep mb-3" />
        <div className="text-sm text-ink">{uploading ? "Uploading…" : "Drop a CSV here or click to upload"}</div>
        <div className="text-xs text-muted-foreground mt-1">Columns: email, name (name optional)</div>
        <input ref={fileRef} type="file" accept=".csv" hidden onChange={(e) => onFile(e.target.files[0])} data-testid="csv-input" />
      </div>

      <div className="bg-white border border-ink/10 rounded-md kpi-shadow overflow-hidden" data-testid="reviews-table">
        <table className="w-full text-sm">
          <thead>
            <tr className="text-left text-[11px] uppercase tracking-wider text-muted-foreground border-b border-ink/10">
              <th className="py-3 px-5">User</th><th className="px-5">Email</th><th className="px-5">Status</th><th className="px-5 text-right">Actions</th>
            </tr>
          </thead>
          <tbody>
            {items.map((it) => (
              <tr key={it.id} className="border-b border-ink/5 hover:bg-cream/40">
                <td className="py-3 px-5">{it.name}</td>
                <td className="px-5 text-muted-foreground">{it.email}</td>
                <td className="px-5"><Badge variant="outline" className={`rounded-sm ${statusColor(it.status)}`}>{it.status}</Badge></td>
                <td className="px-5">
                  <div className="flex items-center justify-end gap-1">
                    {it.generated_email && <Button size="sm" variant="ghost" data-testid={`preview-${it.id}`} onClick={() => setPreview(it)}><Eye className="h-3.5 w-3.5" /></Button>}
                    {it.status === "pending" ? (
                      <Button size="sm" variant="outline" data-testid={`generate-${it.id}`} onClick={() => generate(it.id)} className="rounded-sm border-ink/20"><Sparkles className="h-3.5 w-3.5 mr-1" />Generate</Button>
                    ) : (
                      <Button size="sm" data-testid={`send-${it.id}`} onClick={() => send(it.id)} disabled={it.status === "sent"} className="rounded-sm bg-ink hover:bg-green-deep text-cream disabled:opacity-50"><Send className="h-3.5 w-3.5 mr-1" />{it.status === "sent" ? "Sent" : "Send"}</Button>
                    )}
                  </div>
                </td>
              </tr>
            ))}
            {items.length === 0 && <tr><td colSpan={4} className="py-12 text-center text-muted-foreground">No users yet. Upload a CSV to begin.</td></tr>}
          </tbody>
        </table>
      </div>

      <Dialog open={!!preview} onOpenChange={(o) => !o && setPreview(null)}>
        <DialogContent className="bg-white">
          <DialogHeader><DialogTitle className="font-serif text-2xl font-light flex items-center gap-2"><Star className="h-4 w-4 text-green-deep" />{preview?.generated_email?.subject}</DialogTitle></DialogHeader>
          <div className="text-sm text-muted-foreground leading-relaxed" dangerouslySetInnerHTML={{ __html: preview?.generated_email?.body_html || "" }} />
        </DialogContent>
      </Dialog>
    </div>
  );
}
