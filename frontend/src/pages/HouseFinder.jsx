import { useEffect, useState } from "react";
import api from "@/api";
import PageHeader from "@/components/PageHeader";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Badge } from "@/components/ui/badge";
import { toast } from "sonner";
import { RefreshCw, Mail, MapPin, Maximize, Euro, ExternalLink } from "lucide-react";

const scoreColor = (s) => s >= 80 ? "bg-green-deep text-cream" : s >= 65 ? "bg-green-accent text-cream" : s >= 45 ? "bg-amber-600/90 text-white" : "bg-ink/70 text-cream";

export default function HouseFinderPage() {
  const [items, setItems] = useState([]);
  const [goodDeals, setGoodDeals] = useState(0);
  const [scanning, setScanning] = useState(false);
  const [settings, setSettings] = useState(null);
  const [savingSettings, setSavingSettings] = useState(false);

  const load = async () => {
    const [l, s] = await Promise.all([api.get("/house/listings"), api.get("/house/settings")]);
    setItems(l.data.items); setGoodDeals(l.data.good_deals); setSettings(s.data);
  };
  useEffect(() => { load(); }, []);

  const scan = async () => {
    setScanning(true);
    try { const r = await api.post("/house/scan"); setItems(r.data.items); setGoodDeals(r.data.good_deals); toast.success(`Scanned — ${r.data.good_deals} good deals found`); }
    catch { toast.error("Scan failed"); }
    finally { setScanning(false); }
  };

  const saveSettings = async () => {
    setSavingSettings(true);
    try { await api.put("/house/settings", { email: settings.email, min_deal_score: Number(settings.min_deal_score), max_price: Number(settings.max_price), districts: settings.districts || [] }); toast.success("Digest settings saved"); }
    catch { toast.error("Save failed"); }
    finally { setSavingSettings(false); }
  };

  const sendDigest = async () => {
    try { const r = await api.post("/house/digest"); toast.success(`${r.data.deals_count} deals emailed to ${r.data.email}${r.data.simulated ? " (simulated)" : ""}`); }
    catch { toast.error("Digest failed"); }
  };

  return (
    <div className="px-8 lg:px-12 py-10" data-testid="house-page">
      <PageHeader
        overline="Berlin House Finder"
        title="Good deals, found."
        subtitle="We scan listings across ImmoScout, WG-Gesucht, Kleinanzeigen, Howoge & more, score them, and email you the best."
        action={
          <Button onClick={scan} disabled={scanning} data-testid="scan-btn" className="rounded-sm bg-ink hover:bg-green-deep text-cream h-11">
            <RefreshCw className={`h-4 w-4 mr-2 ${scanning ? "animate-spin" : ""}`} />{scanning ? "Scanning…" : "Scan now"}
          </Button>
        }
      />

      <div className="grid lg:grid-cols-[1fr_320px] gap-8">
        {/* listings */}
        <div>
          <div className="flex items-center gap-3 mb-5">
            <span className="text-sm text-muted-foreground">{items.length} listings</span>
            <Badge className="rounded-sm bg-green-deep text-cream">{goodDeals} good deals</Badge>
            <span className="text-xs text-muted-foreground italic ml-auto">Sample feed · connect live sources anytime</span>
          </div>
          <div className="grid sm:grid-cols-2 gap-4" data-testid="listings-grid">
            {items.map((l) => (
              <div key={l.id} className="bg-white border border-ink/10 rounded-md overflow-hidden kpi-shadow hover:-translate-y-0.5 transition-transform">
                <div className="relative h-40">
                  <img src={l.image} alt={l.title} className="w-full h-full object-cover" />
                  <span className={`absolute top-3 left-3 text-[11px] font-medium px-2.5 py-1 rounded-sm ${scoreColor(l.deal_score)}`}>Deal {l.deal_score}</span>
                  <span className="absolute top-3 right-3 text-[10px] uppercase tracking-wider px-2 py-1 rounded-sm bg-ink/70 text-cream">{l.source}</span>
                </div>
                <div className="p-4">
                  <div className="font-serif text-lg text-ink leading-snug mb-2 line-clamp-1">{l.title}</div>
                  <div className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-muted-foreground mb-3">
                    <span className="flex items-center gap-1"><MapPin className="h-3 w-3" />{l.district}</span>
                    <span className="flex items-center gap-1"><Maximize className="h-3 w-3" />{Math.round(l.size_sqm)}m² · {l.rooms} rm</span>
                    <span className="flex items-center gap-1"><Euro className="h-3 w-3" />{l.price_per_sqm}/m²</span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="font-serif text-2xl text-green-deep">€{l.price}</span>
                    <a href={l.url} target="_blank" rel="noreferrer" className="flex items-center gap-1 text-xs text-ink/60 hover:text-green-deep">View<ExternalLink className="h-3 w-3" /></a>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* digest settings */}
        <aside className="self-start bg-white border border-ink/10 rounded-md p-6 kpi-shadow sticky top-8" data-testid="digest-panel">
          <div className="text-[11px] uppercase tracking-[0.2em] text-green-deep mb-1">Email digest</div>
          <h3 className="font-serif text-2xl text-ink mb-5">Deals to your inbox</h3>
          {settings && (
            <div className="space-y-4">
              <div>
                <Label className="text-xs uppercase tracking-wider text-muted-foreground">Send to</Label>
                <Input data-testid="digest-email" value={settings.email} onChange={(e) => setSettings({ ...settings, email: e.target.value })} className="mt-1.5 rounded-sm border-ink/20" />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <Label className="text-xs uppercase tracking-wider text-muted-foreground">Min score</Label>
                  <Input data-testid="digest-score" type="number" value={settings.min_deal_score} onChange={(e) => setSettings({ ...settings, min_deal_score: e.target.value })} className="mt-1.5 rounded-sm border-ink/20" />
                </div>
                <div>
                  <Label className="text-xs uppercase tracking-wider text-muted-foreground">Max € price</Label>
                  <Input data-testid="digest-maxprice" type="number" value={settings.max_price} onChange={(e) => setSettings({ ...settings, max_price: e.target.value })} className="mt-1.5 rounded-sm border-ink/20" />
                </div>
              </div>
              <Button onClick={saveSettings} disabled={savingSettings} variant="outline" data-testid="save-digest-btn" className="w-full rounded-sm border-ink/20">Save settings</Button>
              <Button onClick={sendDigest} data-testid="send-digest-btn" className="w-full rounded-sm bg-ink hover:bg-green-deep text-cream"><Mail className="h-4 w-4 mr-2" />Email me the deals</Button>
              <p className="text-xs text-muted-foreground leading-relaxed pt-1">Filters apply to the digest. Connect real ImmoScout / WG-Gesucht feeds later — the scoring & email pipeline is ready.</p>
            </div>
          )}
        </aside>
      </div>
    </div>
  );
}
