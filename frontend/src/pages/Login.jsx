import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "@/context/AuthContext";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { ArrowRight } from "lucide-react";

export default function Login() {
  const { login, user, ready } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("berketunayy@gmail.com");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (ready && user) navigate("/");
  }, [ready, user, navigate]);

  const submit = async (e) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      await login(email, password);
      navigate("/");
    } catch (err) {
      setError(err.response?.data?.detail || "Invalid email or password");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen grid lg:grid-cols-2">
      {/* left form */}
      <div className="flex items-center justify-center px-6 py-16 bg-cream">
        <form onSubmit={submit} className="w-full max-w-sm fade-up" data-testid="login-form">
          <div className="text-xs uppercase tracking-[0.25em] text-green-deep mb-10">Bürokratix · Console</div>
          <h1 className="font-serif text-4xl sm:text-5xl font-light leading-none text-ink mb-3">Welcome back.</h1>
          <p className="text-muted-foreground text-sm mb-10">Sign in to run your marketing.</p>

          <div className="space-y-5">
            <div>
              <Label htmlFor="email" className="text-xs uppercase tracking-wider text-muted-foreground">Email</Label>
              <Input id="email" data-testid="login-email" type="email" value={email}
                onChange={(e) => setEmail(e.target.value)} required
                className="mt-2 rounded-sm border-ink/20 bg-white focus-visible:ring-1 focus-visible:ring-green-deep" />
            </div>
            <div>
              <Label htmlFor="password" className="text-xs uppercase tracking-wider text-muted-foreground">Password</Label>
              <Input id="password" data-testid="login-password" type="password" value={password}
                onChange={(e) => setPassword(e.target.value)} required placeholder="••••••••"
                className="mt-2 rounded-sm border-ink/20 bg-white focus-visible:ring-1 focus-visible:ring-green-deep" />
            </div>
            {error && <p data-testid="login-error" className="text-sm text-destructive">{error}</p>}
            <Button type="submit" data-testid="login-submit" disabled={loading}
              className="w-full rounded-sm bg-ink hover:bg-green-deep text-cream h-11 transition-colors group">
              {loading ? "Signing in…" : "Sign in"}
              <ArrowRight className="ml-2 h-4 w-4 group-hover:translate-x-1 transition-transform" />
            </Button>
          </div>
        </form>
      </div>

      {/* right brand */}
      <div className="hidden lg:flex flex-col justify-between p-14 bg-green-deep text-cream">
        <div className="text-xs uppercase tracking-[0.3em] opacity-70">Marketing automation</div>
        <div>
          <h2 className="font-serif text-5xl xl:text-6xl font-light leading-[1.05]">
            German bureaucracy,<br />made quiet.
          </h2>
          <p className="mt-8 max-w-md text-cream/70 leading-relaxed">
            One console for waitlist emails, video scripts, social calendars, review requests —
            and good Berlin housing deals, straight to your inbox.
          </p>
        </div>
        <div className="text-cream/50 text-sm">Berke Tunay Aslan · Berlin</div>
      </div>
    </div>
  );
}
