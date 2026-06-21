import { useEffect, useState } from "react";
import api from "@/api";
import PageHeader from "@/components/PageHeader";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Label } from "@/components/ui/label";
import { Tabs, TabsList, TabsTrigger, TabsContent } from "@/components/ui/tabs";
import { Badge } from "@/components/ui/badge";
import { toast } from "sonner";
import { Send, Save, Mail, RefreshCw, Megaphone } from "lucide-react";

const StatCard = ({ label, value }) => (
  <div className="bg-white border border-ink/10 rounded-md p-5 kpi-shadow">
    <div className="font-serif text-3xl text-ink leading-none">{value}</div>
    <div className="text-[11px] text-muted-foreground mt-2 uppercase tracking-wider">{label}</div>
  </div>
);

export default function EmailPage() {
  const [templates, setTemplates] = useState([]);
  const [active, setActive] = useState(null);
  const [stats, setStats] = useState(null);
  const [sends, setSends] = useState([]);
  const [saving, setSaving] = useState(false);

  const load = async () => {
    const [t, s, se] = await Promise.all([
      api.get("/templates"), api.get("/email/stats"), api.get("/email/sends"),
    ]);
    setTemplates(t.data.items);
    setActive((prev) => prev ? t.data.items.find((x) => x.id === prev.id) || t.data.items[0] : t.data.items[0]);
    setStats(s.data);
    setSends(se.data.items);
  };

  useEffect(() => { load(); }, []);

  const save = async () => {
    setSaving(true);
    try {
      await api.put(`/templates/${active.id}`, {
        name: active.name, subject: active.subject, title: active.title,
        body: active.body, cta_text: active.cta_text, cta_url: active.cta_url,
      });
      toast.success("Template saved");
      load();
    } catch { toast.error("Save failed"); }
    finally { setSaving(false); }
  };

  const testSend = async () => {
    try { const r = await api.post(`/templates/${active.id}/test`); toast.success(r.data.simulated ? "Test sent (simulated)" : "Test email sent"); load(); }
    catch { toast.error("Test send failed"); }
  };
  const broadcast = async () => {
    try { const r = await api.post(`/campaigns/broadcast/${active.id}`); toast.success(`Broadcast to ${r.data.recipients} subscribers${r.data.simulated ? " (simulated)" : ""}`); load(); }
    catch { toast.error("Broadcast failed"); }
  };
  const processDrip = async () => {
    try { const r = await api.post("/email/process-drip"); toast.success(`Processed ${r.data.processed} due emails`); load(); }
    catch { toast.error("Failed"); }
  };

  if (!active) return <div className="p-12 text-muted-foreground">Loading…</div>;

  return (
    <div className="px-8 lg:px-12 py-10" data-testid="email-page">
      <PageHeader
        overline="Email Automation"
        title="Campaigns & drip."
        subtitle="Edit your branded templates, run the Day 0 / 3 / 7 sequence, and track opens & clicks."
        action={
          <Button onClick={processDrip} variant="outline" data-testid="process-drip-btn" className="rounded-sm border-ink/20">
            <RefreshCw className="h-4 w-4 mr-2" /> Process due drip
          </Button>
        }
      />

      <div className="grid grid-cols-2 md:grid-cols-5 gap-4 mb-10">
        <StatCard label="Sent" value={stats?.total_sent ?? 0} />
        <StatCard label="Opened" value={stats?.total_opened ?? 0} />
        <StatCard label="Clicked" value={stats?.total_clicked ?? 0} />
        <StatCard label="Open rate" value={`${stats?.open_rate ?? 0}%`} />
        <StatCard label="Scheduled" value={stats?.scheduled ?? 0} />
      </div>

      <Tabs defaultValue="editor">
        <TabsList className="bg-cream-dark rounded-sm mb-6">
          <TabsTrigger value="editor" data-testid="tab-editor" className="rounded-sm data-[state=active]:bg-green-deep data-[state=active]:text-cream">Template editor</TabsTrigger>
          <TabsTrigger value="sends" data-testid="tab-sends" className="rounded-sm data-[state=active]:bg-green-deep data-[state=active]:text-cream">Sends & tracking</TabsTrigger>
        </TabsList>

        <TabsContent value="editor">
          <div className="grid lg:grid-cols-[260px_1fr_1fr] gap-6">
            {/* sequence list */}
            <div className="space-y-2">
              {templates.map((t) => (
                <button key={t.id} data-testid={`template-${t.key}`} onClick={() => setActive(t)}
                  className={`w-full text-left p-4 rounded-sm border transition-colors ${active.id === t.id ? "bg-green-deep text-cream border-green-deep" : "bg-white border-ink/10 hover:border-ink/30"}`}>
                  <div className="text-[10px] uppercase tracking-wider opacity-70">Day {t.day}</div>
                  <div className="text-sm mt-1">{t.name}</div>
                </button>
              ))}
            </div>

            {/* editor */}
            <div className="bg-white border border-ink/10 rounded-md p-6 kpi-shadow space-y-4">
              <div>
                <Label className="text-xs uppercase tracking-wider text-muted-foreground">Subject</Label>
                <Input data-testid="tpl-subject" value={active.subject} onChange={(e) => setActive({ ...active, subject: e.target.value })} className="mt-1.5 rounded-sm border-ink/20" />
              </div>
              <div>
                <Label className="text-xs uppercase tracking-wider text-muted-foreground">Headline</Label>
                <Input data-testid="tpl-title" value={active.title} onChange={(e) => setActive({ ...active, title: e.target.value })} className="mt-1.5 rounded-sm border-ink/20" />
              </div>
              <div>
                <Label className="text-xs uppercase tracking-wider text-muted-foreground">Body (HTML allowed)</Label>
                <Textarea data-testid="tpl-body" value={active.body} onChange={(e) => setActive({ ...active, body: e.target.value })} rows={7} className="mt-1.5 rounded-sm border-ink/20" />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <Label className="text-xs uppercase tracking-wider text-muted-foreground">CTA text</Label>
                  <Input data-testid="tpl-cta-text" value={active.cta_text || ""} onChange={(e) => setActive({ ...active, cta_text: e.target.value })} className="mt-1.5 rounded-sm border-ink/20" />
                </div>
                <div>
                  <Label className="text-xs uppercase tracking-wider text-muted-foreground">CTA url</Label>
                  <Input data-testid="tpl-cta-url" value={active.cta_url || ""} onChange={(e) => setActive({ ...active, cta_url: e.target.value })} className="mt-1.5 rounded-sm border-ink/20" />
                </div>
              </div>
              <div className="flex flex-wrap gap-2 pt-2">
                <Button onClick={save} disabled={saving} data-testid="save-template-btn" className="rounded-sm bg-ink hover:bg-green-deep text-cream"><Save className="h-4 w-4 mr-2" />Save</Button>
                <Button onClick={testSend} variant="outline" data-testid="test-send-btn" className="rounded-sm border-ink/20"><Mail className="h-4 w-4 mr-2" />Test to me</Button>
                <Button onClick={broadcast} variant="outline" data-testid="broadcast-btn" className="rounded-sm border-ink/20"><Megaphone className="h-4 w-4 mr-2" />Broadcast to waitlist</Button>
              </div>
            </div>

            {/* preview */}
            <div className="rounded-md overflow-hidden border border-ink/10 kpi-shadow self-start">
              <div className="bg-green-deep px-6 py-5">
                <div className="font-serif text-xl text-cream">Bürokratix</div>
                <div className="text-[10px] uppercase tracking-[0.2em] text-cream/60 mt-1">German bureaucracy, made quiet.</div>
              </div>
              <div className="bg-white p-6">
                <div className="font-serif text-2xl text-ink mb-3">{active.title}</div>
                <div className="text-sm text-muted-foreground leading-relaxed" dangerouslySetInnerHTML={{ __html: active.body }} />
                {active.cta_text && <div className="mt-5"><span className="inline-block bg-green-deep text-cream text-sm px-5 py-2.5 rounded-sm">{active.cta_text}</span></div>}
              </div>
            </div>
          </div>
        </TabsContent>

        <TabsContent value="sends">
          <div className="bg-white border border-ink/10 rounded-md kpi-shadow overflow-hidden" data-testid="sends-table">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-left text-[11px] uppercase tracking-wider text-muted-foreground border-b border-ink/10">
                  <th className="py-3 px-5">Campaign</th><th className="px-5">Recipient</th><th className="px-5">Status</th><th className="px-5">Opens</th><th className="px-5">Clicks</th>
                </tr>
              </thead>
              <tbody>
                {sends.slice(0, 40).map((s) => (
                  <tr key={s.id} className="border-b border-ink/5 hover:bg-cream/40">
                    <td className="py-3 px-5">{s.campaign}</td>
                    <td className="px-5 text-muted-foreground">{s.recipient}</td>
                    <td className="px-5"><Badge variant="outline" className={`rounded-sm ${s.status === "sent" ? "border-green-accent text-green-deep" : s.status === "scheduled" ? "border-ink/20 text-muted-foreground" : "border-destructive text-destructive"}`}>{s.status}</Badge></td>
                    <td className="px-5">{s.open_count || 0}</td>
                    <td className="px-5">{s.click_count || 0}</td>
                  </tr>
                ))}
                {sends.length === 0 && <tr><td colSpan={5} className="py-10 text-center text-muted-foreground">No sends yet.</td></tr>}
              </tbody>
            </table>
          </div>
        </TabsContent>
      </Tabs>
    </div>
  );
}
