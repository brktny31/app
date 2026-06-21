import { useEffect, useState } from "react";
import api from "@/api";
import PageHeader from "@/components/PageHeader";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { toast } from "sonner";
import { Sparkles, Copy, Clock } from "lucide-react";

const PLATFORM_COLOR = {
  Instagram: "border-pink-700/30 text-pink-800",
  LinkedIn: "border-blue-800/30 text-blue-900",
  TikTok: "border-ink/30 text-ink",
};

export default function SocialPage() {
  const [days, setDays] = useState([]);
  const [loading, setLoading] = useState(false);

  const load = () => api.get("/social/calendar").then((r) => setDays(r.data.days || [])).catch(() => {});
  useEffect(() => { load(); }, []);

  const generate = async () => {
    setLoading(true);
    try {
      const r = await api.post("/social/calendar", { include_turkish: true });
      setDays(r.data.days || []);
      toast.success("7-day calendar generated");
    } catch (e) { toast.error(e.response?.data?.detail || "Generation failed"); }
    finally { setLoading(false); }
  };

  const copy = (d) => {
    const txt = `${d.copy}\n\n${d.copy_tr ? d.copy_tr + "\n\n" : ""}${(d.hashtags || []).join(" ")}`;
    navigator.clipboard.writeText(txt);
    toast.success("Post copied");
  };

  return (
    <div className="px-8 lg:px-12 py-10" data-testid="social-page">
      <PageHeader
        overline="Content Scheduler"
        title="One quiet week."
        subtitle="A 7-day calendar across Instagram, LinkedIn and TikTok — copy, hashtags and the best time to post."
        action={
          <Button onClick={generate} disabled={loading} data-testid="generate-calendar-btn" className="rounded-sm bg-ink hover:bg-green-deep text-cream h-11">
            <Sparkles className="h-4 w-4 mr-2" />{loading ? "Planning…" : days.length ? "Regenerate" : "Generate week"}
          </Button>
        }
      />

      {days.length === 0 ? (
        <div className="bg-white border border-dashed border-ink/20 rounded-md p-16 text-center text-muted-foreground" data-testid="social-empty">
          No calendar yet. Generate your first week.
        </div>
      ) : (
        <div className="grid sm:grid-cols-2 xl:grid-cols-3 gap-4">
          {days.map((d, i) => (
            <div key={i} data-testid={`social-day-${d.day}`} className="bg-white border border-ink/10 rounded-md p-5 kpi-shadow flex flex-col hover:-translate-y-0.5 transition-transform">
              <div className="flex items-center justify-between mb-3">
                <div className="text-[11px] uppercase tracking-wider text-muted-foreground">Day {d.day} · {d.weekday}</div>
                <Badge variant="outline" className={`rounded-sm font-normal ${PLATFORM_COLOR[d.platform] || "border-ink/20"}`}>{d.platform}</Badge>
              </div>
              <div className="text-[11px] uppercase tracking-wider text-green-deep mb-2">{d.topic_type}</div>
              <p className="text-sm text-ink leading-relaxed flex-1">{d.copy}</p>
              {d.copy_tr && <p className="text-sm text-muted-foreground leading-relaxed mt-2 pt-2 border-t border-ink/5">{d.copy_tr}</p>}
              <div className="flex flex-wrap gap-1 mt-3">
                {(d.hashtags || []).slice(0, 6).map((h, j) => <span key={j} className="text-xs text-green-deep">{h}</span>)}
              </div>
              <div className="flex items-center justify-between mt-4 pt-3 border-t border-ink/10">
                <span className="flex items-center gap-1.5 text-xs text-muted-foreground"><Clock className="h-3.5 w-3.5" />{d.best_time}</span>
                <Button size="sm" variant="ghost" data-testid={`copy-day-${d.day}`} onClick={() => copy(d)}><Copy className="h-3.5 w-3.5 mr-1" />Copy</Button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
