import { useEffect, useState } from "react";
import api from "@/api";
import PageHeader from "@/components/PageHeader";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Badge } from "@/components/ui/badge";
import { toast } from "sonner";
import { RefreshCw, Mail, MapPin, Maximize, Euro, ExternalLink, Zap, TrendingDown } from "lucide-react";
import { Switch } from "@/components/ui/switch";
import { Checkbox } from "@/components/ui/checkbox";

const SOURCES = ["ImmoScout24", "WG-Gesucht", "Kleinanzeigen", "Howoge", "Facebook Marketplace"];
const scoreColor = (s) => s >= 80 ? "bg-green-deep text-cream" : s >= 65 ? "bg-green-accent text-cream" : s >= 45 ? "bg-amber-600/90 text-white" : "bg-ink/70 text-cream";

export default function HouseFinderPage() {
  const [items, setItems] = useState([]);
  const [goodDeals, setGoodDeals] = useState(0);
  const [source, setSource] = useState("sample");
  const [liveAvailable, setLiveAvailable] = useState(false);
  const [scanning, setScanning] = useState(false);
  const [settings, setSettings] = useState(null);
  const [autoStatus, setAutoStatus] = useState(null);
  const [savingSettings, setSavingSettings] = useState(false);
  const [sourceFilter, setSourceFilter] = useState("all");
  const [dropsOnly, setDropsOnly] = useState(false);

  const load = async () => {
    const [l, s, a] = await Promise.all([api.get("/house/listings"), api.get("/house/settings"), api.get("/house/auto-status")]);
    setItems(l.data.items); setGoodDeals(l.data.good_deals); setSource(l.data.source); setLiveAvailable(l.data.live_available);
    setSettings(s.data); setAutoStatus(a.data);
  };
  useEffect(() => { load(); }, []);

  const refreshAuto = () => api.get("/house/auto-status").then((r) => setAutoStatus(r.data)).catch(() => {});

  const scan = async () => {
    setScanning(true);
    try { const r = await api.post("/house/scan"); setItems(r.data.items); setGoodDeals(r.data.good_deals); setSource(r.data.source); toast.success(`Scanned (${r.data.source}) — ${r.data.good_deals} good deals found`); }
    catch { toast.error("Scan failed"); }
    finally { setScanning(false); }
  };

  const saveSettings = async () => {
    setSavingSettings(true);
    try {
      await api.put("/house/settings", {
        email: settings.email, min_deal_score: Number(settings.min_deal_score), max_price: Number(settings.max_price),
        districts: settings.districts || [], sources: settings.sources || [],
        auto_digest_enabled: !!settings.auto_digest_enabled, digest_hour: Number(settings.digest_hour),
      });
      toast.success("Digest settings saved"); refreshAuto();
    }
    catch { toast.error("Save failed"); }
    finally { setSavingSettings(false); }
  };

  const sendDigest = async () => {
    try { const r = await api.post("/house/digest"); toast.success(`${r.data.deals_count} deals emailed to ${r.data.email}${r.data.simulated ? " (simulated)" : ""}`); }
    catch { toast.error("Digest failed"); }
  };

  const runNow = async () => {
    try { const r = await api.post("/house/auto-run"); toast.success(`Daily run sent ${r.data.deals_count} deals${r.data.drops_count ? ` + ${r.data.drops_count} price drops` : ""} to ${r.data.email}${r.data.simulated ? " (simulated)" : ""}`); load(); }
    catch { toast.error("Run failed"); }
  };

  const toggleDigestSource = (s) => {
    const cur = settings.sources || [];
    setSettings({ ...settings, sources: cur.includes(s) ? cur.filter((x) => x !== s) : [...cur, s] });
  };

  const dropCount = items.filter((l) => l.price_drop).length;
  const visible = items.filter((l) => (sourceFilter === "all" || l.source === sourceFilter) && (!dropsOnly || l.price_drop));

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
          <div className="flex items-center gap-3 mb-4 flex-wrap">
            <span className="text-sm text-muted-foreground">{visible.length}/{items.length} listings</span>
            <Badge className="rounded-sm bg-green-deep text-cream">{goodDeals} good deals</Badge>
            {dropCount > 0 && <Badge data-testid="drops-badge" className="rounded-sm bg-amber-700 text-white"><TrendingDown className="h-3 w-3 mr-1" />{dropCount} price drops</Badge>}
            <Badge data-testid="source-badge" variant="outline" className={`rounded-sm font-normal ${source === "apify" ? "border-green-accent text-green-deep" : "border-ink/20 text-muted-foreground"}`}>
              {source === "apify" ? "Live · Apify" : "Sample feed"}
            </Badge>
            <span className="text-xs text-muted-foreground italic ml-auto">{liveAvailable ? "Live ImmoScout/WG-Gesucht via Apify" : "Add APIFY_TOKEN to go live"}</span>
          </div>

          {/* source filter chips */}
          <div className="flex items-center gap-2 mb-5 flex-wrap" data-testid="source-filter">
            {["all", ...SOURCES].map((s) => (
              <button key={s} data-testid={`filter-${s}`} onClick={() => setSourceFilter(s)}
                className={`text-xs px-3 py-1.5 rounded-full border transition-colors ${sourceFilter === s ? "bg-ink text-cream border-ink" : "bg-white border-ink/15 text-ink/70 hover:border-ink/40"}`}>
                {s === "all" ? "All sources" : s}
              </button>
            ))}
            <button data-testid="drops-only-toggle" onClick={() => setDropsOnly((v) => !v)}
              className={`text-xs px-3 py-1.5 rounded-full border transition-colors flex items-center gap-1 ${dropsOnly ? "bg-amber-700 text-white border-amber-700" : "bg-white border-ink/15 text-ink/70 hover:border-ink/40"}`}>
              <TrendingDown className="h-3 w-3" />Price drops only
            </button>
          </div>

          <div className="grid sm:grid-cols-2 gap-4" data-testid="listings-grid">
            {visible.map((l) => (
              <div key={l.id} className="bg-white border border-ink/10 rounded-md overflow-hidden kpi-shadow hover:-translate-y-0.5 transition-transform">
                <div className="relative h-40">
                  <img src={l.image} alt={l.title} className="w-full h-full object-cover" />
                  <span className={`absolute top-3 left-3 text-[11px] font-medium px-2.5 py-1 rounded-sm ${scoreColor(l.deal_score)}`}>Deal {l.deal_score}</span>
                  <span className="absolute top-3 right-3 text-[10px] uppercase tracking-wider px-2 py-1 rounded-sm bg-ink/70 text-cream">{l.source}</span>
                  {l.price_drop && <span data-testid="price-drop-badge" className="absolute bottom-3 left-3 text-[11px] font-medium px-2.5 py-1 rounded-sm bg-amber-700 text-white flex items-center gap-1"><TrendingDown className="h-3 w-3" />-{l.drop_pct}%</span>}
                </div>
                <div className="p-4">
                  <div className="font-serif text-lg text-ink leading-snug mb-2 line-clamp-1">{l.title}</div>
                  <div className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-muted-foreground mb-3">
                    <span className="flex items-center gap-1"><MapPin className="h-3 w-3" />{l.district}</span>
                    <span className="flex items-center gap-1"><Maximize className="h-3 w-3" />{Math.round(l.size_sqm)}m² · {l.rooms} rm</span>
                    <span className="flex items-center gap-1"><Euro className="h-3 w-3" />{l.price_per_sqm}/m²</span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="font-serif text-2xl text-green-deep">€{l.price}{l.price_drop && <span className="text-sm text-muted-foreground line-through ml-2">€{l.prev_price}</span>}</span>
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
              <div>
                <Label className="text-xs uppercase tracking-wider text-muted-foreground">Include sources</Label>
                <div className="mt-2 space-y-1.5" data-testid="digest-sources">
                  {SOURCES.map((s) => {
                    const on = (settings.sources || []).includes(s);
                    return (
                      <label key={s} className="flex items-center gap-2 text-sm cursor-pointer">
                        <Checkbox data-testid={`source-cb-${s}`} checked={on} onCheckedChange={() => toggleDigestSource(s)} />
                        <span className={on ? "text-ink" : "text-muted-foreground"}>{s}</span>
                      </label>
                    );
                  })}
                  <p className="text-[11px] text-muted-foreground pt-1">None selected = all sources.</p>
                </div>
              </div>
              <Button onClick={saveSettings} disabled={savingSettings} variant="outline" data-testid="save-digest-btn" className="w-full rounded-sm border-ink/20">Save settings</Button>
              <Button onClick={sendDigest} data-testid="send-digest-btn" className="w-full rounded-sm bg-ink hover:bg-green-deep text-cream"><Mail className="h-4 w-4 mr-2" />Email me the deals</Button>

              <div className="pt-4 mt-2 border-t border-ink/10 space-y-3">
                <div className="flex items-center justify-between">
                  <div>
                    <div className="text-sm text-ink flex items-center gap-1.5"><Zap className="h-3.5 w-3.5 text-green-deep" />Daily auto-digest</div>
                    <div className="text-xs text-muted-foreground">Sent automatically each morning</div>
                  </div>
                  <Switch data-testid="auto-toggle" checked={!!settings.auto_digest_enabled} onCheckedChange={(v) => setSettings({ ...settings, auto_digest_enabled: v })} />
                </div>
                <div className="flex items-center gap-3">
                  <Label className="text-xs uppercase tracking-wider text-muted-foreground whitespace-nowrap">Send at</Label>
                  <Input data-testid="digest-hour" type="number" min={0} max={23} value={settings.digest_hour} onChange={(e) => setSettings({ ...settings, digest_hour: e.target.value })} className="rounded-sm border-ink/20 w-20" />
                  <span className="text-xs text-muted-foreground">:00 Berlin time</span>
                </div>
                <Button onClick={runNow} variant="outline" data-testid="run-now-btn" className="w-full rounded-sm border-ink/20"><RefreshCw className="h-4 w-4 mr-2" />Run daily digest now</Button>
                {autoStatus?.last_run && (
                  <p className="text-xs text-muted-foreground" data-testid="auto-status">Last auto-run: {new Date(autoStatus.last_run).toLocaleString()} · {autoStatus.last_deals} deals</p>
                )}
                <p className="text-xs text-muted-foreground" data-testid="scheduler-status">Scheduler: {autoStatus?.scheduler_running ? "running" : "stopped"}</p>
              </div>

              <p className="text-xs text-muted-foreground leading-relaxed pt-1">Real source: Apify (ImmoScout24 / WG-Gesucht). Add <span className="font-mono-b">APIFY_TOKEN</span> in backend to switch from sample to live.</p>
            </div>
          )}
        </aside>
      </div>
    </div>
  );
}
