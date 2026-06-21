import { useEffect, useState } from "react";
import api from "@/api";
import PageHeader from "@/components/PageHeader";
import { Badge } from "@/components/ui/badge";
import {
  AreaChart, Area, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid,
} from "recharts";
import { Users, Mail, Clapperboard, CalendarDays, Home, TrendingUp } from "lucide-react";

const KPI = ({ icon: Icon, label, value, hint }) => (
  <div className="bg-white border border-ink/10 rounded-md p-6 kpi-shadow hover:-translate-y-0.5 transition-transform">
    <div className="flex items-center justify-between mb-6">
      <Icon className="h-5 w-5 text-green-deep" />
      {hint && <span className="text-[11px] text-muted-foreground uppercase tracking-wider">{hint}</span>}
    </div>
    <div className="font-serif text-4xl text-ink leading-none">{value}</div>
    <div className="text-xs text-muted-foreground mt-2 uppercase tracking-wider">{label}</div>
  </div>
);

export default function Dashboard() {
  const [data, setData] = useState(null);

  useEffect(() => {
    api.get("/analytics/overview").then((r) => setData(r.data)).catch(() => {});
  }, []);

  const series = data?.signups_series || [];

  return (
    <div className="px-8 lg:px-12 py-10" data-testid="dashboard-page">
      <PageHeader
        overline="Overview"
        title="Good to see you, Berke."
        subtitle="Your marketing at a glance — waitlist growth, campaign performance, and what's queued."
        action={
          <Badge
            data-testid="email-provider-badge"
            className={`rounded-sm ${data?.email_provider_live ? "bg-green-deep" : "bg-ink/80"} text-cream`}
          >
            {data?.email_provider_live ? "Email: Live (Resend)" : "Email: Simulated"}
          </Badge>
        }
      />

      <div className="grid grid-cols-2 lg:grid-cols-3 xl:grid-cols-6 gap-4 mb-12">
        <KPI icon={Users} label="Waitlist signups" value={data?.waitlist_count ?? "—"} />
        <KPI icon={Mail} label="Emails sent" value={data?.emails_sent ?? "—"} />
        <KPI icon={TrendingUp} label="Open rate" value={data ? `${data.open_rate}%` : "—"} />
        <KPI icon={Clapperboard} label="Video scripts" value={data?.videos_generated ?? "—"} />
        <KPI icon={CalendarDays} label="Posts scheduled" value={data?.posts_scheduled ?? "—"} />
        <KPI icon={Home} label="Good deals" value={data?.good_deals ?? "—"} />
      </div>

      <div className="bg-white border border-ink/10 rounded-md p-8 kpi-shadow">
        <div className="flex items-center justify-between mb-8">
          <div>
            <div className="text-[11px] uppercase tracking-[0.25em] text-green-deep mb-2">Growth</div>
            <h2 className="font-serif text-2xl text-ink">Waitlist signups over time</h2>
          </div>
          <div className="font-serif text-3xl text-ink">{data?.waitlist_count ?? 0}</div>
        </div>
        <div style={{ width: "100%", height: 320 }} data-testid="signups-chart">
          <ResponsiveContainer>
            <AreaChart data={series} margin={{ top: 10, right: 10, left: -18, bottom: 0 }}>
              <defs>
                <linearGradient id="g" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor="#0F3823" stopOpacity={0.25} />
                  <stop offset="100%" stopColor="#0F3823" stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(15,15,15,0.06)" vertical={false} />
              <XAxis dataKey="date" tick={{ fontSize: 11, fill: "#4A4D49" }} tickFormatter={(d) => d?.slice(5)} axisLine={false} tickLine={false} />
              <YAxis tick={{ fontSize: 11, fill: "#4A4D49" }} axisLine={false} tickLine={false} allowDecimals={false} />
              <Tooltip contentStyle={{ borderRadius: 6, border: "1px solid rgba(15,15,15,0.1)", fontSize: 12 }} />
              <Area type="monotone" dataKey="signups" stroke="#0F3823" strokeWidth={2} fill="url(#g)" />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
}
