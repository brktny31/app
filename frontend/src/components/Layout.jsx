import { NavLink, Outlet, useLocation } from "react-router-dom";
import { useAuth } from "@/context/AuthContext";
import { LayoutDashboard, Mail, Clapperboard, CalendarDays, Star, Home, LogOut } from "lucide-react";

const NAV = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard, end: true, id: "dashboard" },
  { to: "/email", label: "Email", icon: Mail, id: "email" },
  { to: "/video", label: "Video Ads", icon: Clapperboard, id: "video" },
  { to: "/social", label: "Social", icon: CalendarDays, id: "social" },
  { to: "/reviews", label: "Reviews", icon: Star, id: "reviews" },
  { to: "/house", label: "House Finder", icon: Home, id: "house" },
];

export default function Layout() {
  const { logout, user } = useAuth();
  const location = useLocation();

  return (
    <div className="min-h-screen flex bg-cream">
      {/* sidebar */}
      <aside className="w-60 shrink-0 border-r border-ink/10 bg-cream/80 backdrop-blur-xl flex flex-col fixed h-screen">
        <div className="px-6 py-7 border-b border-ink/10">
          <div className="font-serif text-2xl text-ink leading-none">Bürokratix</div>
          <div className="text-[10px] uppercase tracking-[0.22em] text-green-deep mt-1.5">Marketing Console</div>
        </div>
        <nav className="flex-1 px-3 py-5 space-y-1">
          {NAV.map((n) => {
            const Icon = n.icon;
            return (
              <NavLink
                key={n.to}
                to={n.to}
                end={n.end}
                data-testid={`nav-${n.id}`}
                className={({ isActive }) =>
                  `flex items-center gap-3 px-3 py-2.5 rounded-sm text-sm transition-colors ${
                    isActive ? "bg-green-deep text-cream" : "text-ink/70 hover:bg-ink/5 hover:text-ink"
                  }`
                }
              >
                <Icon className="h-4 w-4" />
                {n.label}
              </NavLink>
            );
          })}
        </nav>
        <div className="px-3 py-4 border-t border-ink/10">
          <div className="px-3 mb-3">
            <div className="text-xs text-ink/80 truncate">{user?.name || "Admin"}</div>
            <div className="text-[11px] text-muted-foreground truncate">{user?.email}</div>
          </div>
          <button
            onClick={logout}
            data-testid="logout-btn"
            className="flex items-center gap-3 px-3 py-2.5 w-full rounded-sm text-sm text-ink/70 hover:bg-ink/5 transition-colors"
          >
            <LogOut className="h-4 w-4" /> Sign out
          </button>
        </div>
      </aside>

      {/* content */}
      <main className="flex-1 ml-60 min-h-screen">
        <div key={location.pathname} className="fade-up">
          <Outlet />
        </div>
      </main>
    </div>
  );
}
