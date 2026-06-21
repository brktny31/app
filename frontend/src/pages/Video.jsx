import { useEffect, useState } from "react";
import api from "@/api";
import PageHeader from "@/components/PageHeader";
import { Button } from "@/components/ui/button";
import { Label } from "@/components/ui/label";
import { Input } from "@/components/ui/input";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Badge } from "@/components/ui/badge";
import { toast } from "sonner";
import { Sparkles, Copy, Clapperboard, Trash2 } from "lucide-react";

const TOPICS = ["Anmeldung (address registration)", "Steuer-ID (tax ID)", "Visa & residence permit", "Krankenkasse (health insurance)", "Opening a German bank account", "Finding an apartment in Berlin", "SCHUFA credit score", "Bürgeramt appointments"];
const LANGS = [["EN", "English"], ["TR", "Türkçe"], ["AR", "العربية"], ["UK", "Українська"], ["RU", "Русский"], ["DE", "Deutsch"]];

const copy = (text) => { navigator.clipboard.writeText(text); toast.success("Copied to clipboard"); };

export default function VideoPage() {
  const [topic, setTopic] = useState(TOPICS[0]);
  const [language, setLanguage] = useState("EN");
  const [duration, setDuration] = useState(20);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [saved, setSaved] = useState([]);

  const loadSaved = () => api.get("/video/scripts").then((r) => setSaved(r.data.items)).catch(() => {});
  useEffect(() => { loadSaved(); }, []);

  const generate = async () => {
    setLoading(true);
    setResult(null);
    try {
      const r = await api.post("/video/script", { topic, language, duration: Number(duration) });
      setResult(r.data.script);
      toast.success("Script generated");
      loadSaved();
    } catch (e) {
      toast.error(e.response?.data?.detail || "Generation failed");
    } finally { setLoading(false); }
  };

  const remove = async (id) => { await api.delete(`/video/scripts/${id}`); loadSaved(); };

  return (
    <div className="px-8 lg:px-12 py-10" data-testid="video-page">
      <PageHeader overline="Video Ad Generator" title="Scripts that convert." subtitle="Pick a topic and language — get a 9:16 script, B-roll prompts, captions and a ready caption set." />

      <div className="grid lg:grid-cols-2 gap-6">
        {/* inputs */}
        <div className="bg-white border border-ink/10 rounded-md p-6 kpi-shadow space-y-5 self-start">
          <div>
            <Label className="text-xs uppercase tracking-wider text-muted-foreground">Topic</Label>
            <Select value={topic} onValueChange={setTopic}>
              <SelectTrigger data-testid="video-topic" className="mt-1.5 rounded-sm border-ink/20"><SelectValue /></SelectTrigger>
              <SelectContent>{TOPICS.map((t) => <SelectItem key={t} value={t}>{t}</SelectItem>)}</SelectContent>
            </Select>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <Label className="text-xs uppercase tracking-wider text-muted-foreground">Language</Label>
              <Select value={language} onValueChange={setLanguage}>
                <SelectTrigger data-testid="video-language" className="mt-1.5 rounded-sm border-ink/20"><SelectValue /></SelectTrigger>
                <SelectContent>{LANGS.map(([c, n]) => <SelectItem key={c} value={c}>{n}</SelectItem>)}</SelectContent>
              </Select>
            </div>
            <div>
              <Label className="text-xs uppercase tracking-wider text-muted-foreground">Duration (sec)</Label>
              <Input data-testid="video-duration" type="number" min={15} max={30} value={duration} onChange={(e) => setDuration(e.target.value)} className="mt-1.5 rounded-sm border-ink/20" />
            </div>
          </div>
          <Button onClick={generate} disabled={loading} data-testid="generate-video-btn" className="w-full rounded-sm bg-ink hover:bg-green-deep text-cream h-11">
            <Sparkles className="h-4 w-4 mr-2" />{loading ? "Writing script…" : "Generate script"}
          </Button>

          {saved.length > 0 && (
            <div className="pt-4 border-t border-ink/10">
              <div className="text-[11px] uppercase tracking-wider text-muted-foreground mb-3">Recent scripts</div>
              <div className="space-y-2 max-h-64 overflow-auto">
                {saved.map((s) => (
                  <button key={s.id} onClick={() => setResult(s.script)} className="w-full text-left flex items-center justify-between gap-2 p-3 rounded-sm border border-ink/10 hover:border-ink/30 text-sm">
                    <span className="truncate">{s.topic} <span className="text-muted-foreground">· {s.language}</span></span>
                    <Trash2 onClick={(e) => { e.stopPropagation(); remove(s.id); }} className="h-3.5 w-3.5 text-muted-foreground hover:text-destructive shrink-0" />
                  </button>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* preview */}
        <div>
          {/* phone mock */}
          <div className="bg-green-deep rounded-md p-8 min-h-[280px] flex flex-col justify-between elevated relative overflow-hidden" data-testid="video-preview">
            <div className="text-[10px] uppercase tracking-[0.25em] text-cream/50">9:16 · Reel / TikTok</div>
            {result ? (
              <>
                <div className="font-serif text-3xl sm:text-4xl text-cream leading-tight my-6">{result.headline}</div>
                <div className="bg-cream/10 backdrop-blur rounded-sm px-4 py-3 text-cream text-sm border border-cream/15">{result.hook}</div>
              </>
            ) : (
              <div className="font-serif text-2xl text-cream/40 my-6">Your headline appears here.</div>
            )}
            <div className="text-cream/40 text-xs mt-4">Bürokratix · burokratix.app</div>
          </div>

          {result && (
            <div className="mt-6 space-y-5">
              <div className="bg-white border border-ink/10 rounded-md p-5 kpi-shadow">
                <div className="flex items-center justify-between mb-4">
                  <div className="text-[11px] uppercase tracking-wider text-green-deep">Scenes</div>
                  <Clapperboard className="h-4 w-4 text-green-deep" />
                </div>
                <div className="space-y-4">
                  {(result.scenes || []).map((s, i) => (
                    <div key={i} className="border-l-2 border-green-deep/30 pl-4">
                      <div className="text-[11px] font-mono-b text-muted-foreground mb-1">{s.timecode}</div>
                      <div className="text-sm text-ink mb-1"><span className="text-muted-foreground">VO:</span> {s.voiceover}</div>
                      <div className="text-sm text-ink mb-1"><span className="text-muted-foreground">Caption:</span> {s.caption_overlay}</div>
                      <div className="text-xs text-muted-foreground italic">B-roll: {s.b_roll_prompt}</div>
                    </div>
                  ))}
                </div>
                {result.cta && <div className="mt-4 text-sm text-green-deep font-medium">CTA: {result.cta}</div>}
              </div>

              <div className="bg-white border border-ink/10 rounded-md p-5 kpi-shadow">
                <div className="flex items-center justify-between mb-3">
                  <div className="text-[11px] uppercase tracking-wider text-green-deep">Caption & hashtags</div>
                  <Button size="sm" variant="ghost" data-testid="copy-caption-btn" onClick={() => copy(`${result.caption_text}\n\n${(result.hashtags || []).join(" ")}`)}><Copy className="h-3.5 w-3.5 mr-1" />Copy</Button>
                </div>
                <p className="text-sm text-ink whitespace-pre-line">{result.caption_text}</p>
                <div className="flex flex-wrap gap-1.5 mt-3">
                  {(result.hashtags || []).map((h, i) => <Badge key={i} variant="outline" className="rounded-sm border-ink/15 text-green-deep font-normal">{h}</Badge>)}
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
