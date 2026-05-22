"use client";

import { FormEvent, useState } from "react";
import { useRouter } from "next/navigation";

import { setAccessToken } from "@/lib/auth";

type AuthResponse = { access_token: string; token_type: string };

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

export default function LoginPage() {
  const router = useRouter();
  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("admin@devbuilder.local");
  const [password, setPassword] = useState("devbuilder123");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function authenticate(path: "/api/v1/auth/login" | "/api/v1/auth/register") {
    setLoading(true);
    setError("");
    try {
      const response = await fetch(`${API_BASE}${path}`, {
        method: "POST",
        credentials: "include",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, password })
      });
      if (!response.ok) {
        throw new Error(await response.text());
      }
      const data = (await response.json()) as AuthResponse;
      setAccessToken(data.access_token);
      router.push("/");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Falha ao autenticar");
    } finally {
      setLoading(false);
    }
  }

  function onLogin(event: FormEvent) {
    event.preventDefault();
    void authenticate(mode === "login" ? "/api/v1/auth/login" : "/api/v1/auth/register");
  }

  return (
    <main className="ds-shell">
      <section className="ds-wrap relative max-w-md">
        <div className="ds-card animate-[fadeIn_320ms_ease-out] p-7 shadow-[0_10px_50px_rgba(0,0,0,0.45)]">
          <div className="mb-6">
            <p className="text-xs uppercase tracking-wide text-zinc-400">DEVBUILDER</p>
            <h1 className="mt-2 text-2xl font-semibold">
              {mode === "login" ? "Entrar na plataforma" : "Criar nova conta"}
            </h1>
            <p className="mt-2 text-sm text-zinc-300">
              {mode === "login"
                ? "Use sua conta para acessar o console operacional."
                : "Crie a conta e entre automaticamente no console."}
            </p>
          </div>

          <div className="ds-segment mb-5 grid-cols-2 text-sm">
            <button
              type="button"
              onClick={() => {
                setMode("login");
                setError("");
              }}
              className={`ds-segment-btn px-3 py-2 transition ${
                mode === "login" ? "ds-segment-btn-active" : "text-zinc-300 hover:bg-zinc-800"
              }`}
            >
              Entrar
            </button>
            <button
              type="button"
              onClick={() => {
                setMode("register");
                setError("");
              }}
              className={`ds-segment-btn px-3 py-2 transition ${
                mode === "register" ? "ds-segment-btn-active" : "text-zinc-300 hover:bg-zinc-800"
              }`}
            >
              Criar conta
            </button>
          </div>

          <form className="space-y-4" onSubmit={onLogin}>
            <div className="space-y-1.5">
              <label className="text-xs text-zinc-400">Email</label>
              <input
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                placeholder="voce@empresa.com"
                className="ds-input px-3 py-2.5 text-sm"
              />
            </div>

            <div className="space-y-1.5">
              <label className="text-xs text-zinc-400">Senha</label>
              <input
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                type="password"
                placeholder="********"
                className="ds-input px-3 py-2.5 text-sm"
              />
            </div>

            <div className="grid grid-cols-1 gap-2 pt-1">
              <button
                disabled={loading}
                className="ds-btn ds-btn-primary px-4 py-2.5 text-sm font-medium transition hover:bg-white disabled:opacity-60"
              >
                {loading ? "Aguarde..." : mode === "login" ? "Entrar" : "Criar conta"}
              </button>
            </div>

            {error && <p className="rounded-lg border border-red-900/60 bg-red-950/30 px-3 py-2 text-xs text-red-300">{error}</p>}
          </form>
        </div>
      </section>
    </main>
  );
}
