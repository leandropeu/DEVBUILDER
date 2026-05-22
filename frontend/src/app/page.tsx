"use client";

import { FormEvent, useEffect, useMemo, useState } from "react";
import { useRouter } from "next/navigation";

import { clearAccessToken, getAccessToken, refreshAccessToken, setAccessToken } from "@/lib/auth";

type TabKey = "ai" | "sandbox" | "history" | "team";
type ProjectRole = "owner" | "editor" | "viewer";
type Project = { id: number; name: string; role: ProjectRole };
type ProjectMember = { user_id: number; email: string; role: ProjectRole };
type MeResponse = { id: number; email: string };
type AiRun = {
  id: number;
  user_id: number;
  project_id: number;
  provider: string;
  model: string;
  purpose: string;
  estimated_input_tokens: number;
  estimated_output_tokens: number;
  degraded: boolean;
  error: string | null;
  created_at: string;
};
type SandboxRun = {
  id: number;
  user_id: number;
  project_id: number;
  language: string;
  exit_code: number;
  timed_out: boolean;
  stdout: string;
  stderr: string;
  created_at: string;
};
type ChatResponse = {
  provider: string;
  model: string;
  content: string;
  estimated_input_tokens: number;
  estimated_output_tokens: number;
  degraded: boolean;
};
type SandboxResponse = {
  exit_code: number;
  stdout: string;
  stderr: string;
  timed_out: boolean;
};

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";
const HISTORY_PAGE_SIZE = 10;

export default function Home() {
  const router = useRouter();
  const [token, setToken] = useState("");
  const [me, setMe] = useState<MeResponse | null>(null);
  const [tab, setTab] = useState<TabKey>("ai");
  const [loadingUser, setLoadingUser] = useState(true);

  const [projects, setProjects] = useState<Project[]>([]);
  const [projectName, setProjectName] = useState("Projeto MVP");
  const [projectId, setProjectId] = useState<number | null>(null);
  const [projectError, setProjectError] = useState("");

  const [members, setMembers] = useState<ProjectMember[]>([]);
  const [membersLoading, setMembersLoading] = useState(false);
  const [membersError, setMembersError] = useState("");
  const [memberEmail, setMemberEmail] = useState("");
  const [memberRole, setMemberRole] = useState<"editor" | "viewer">("editor");

  const [aiPrompt, setAiPrompt] = useState("responda apenas: ok");
  const [aiResult, setAiResult] = useState<ChatResponse | null>(null);
  const [aiLoading, setAiLoading] = useState(false);
  const [aiError, setAiError] = useState("");

  const [code, setCode] = useState('print("hello from sandbox")');
  const [sandboxResult, setSandboxResult] = useState<SandboxResponse | null>(null);
  const [sandboxLoading, setSandboxLoading] = useState(false);
  const [sandboxError, setSandboxError] = useState("");

  const [aiRuns, setAiRuns] = useState<AiRun[]>([]);
  const [sandboxRuns, setSandboxRuns] = useState<SandboxRun[]>([]);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [historyError, setHistoryError] = useState("");
  const [historyPage, setHistoryPage] = useState(0);
  const [historyMemberId, setHistoryMemberId] = useState<number | null>(null);

  const tabs = useMemo(
    () => [
      { key: "ai" as const, label: "Playground IA" },
      { key: "sandbox" as const, label: "Sandbox" },
      { key: "history" as const, label: "Historico" },
      { key: "team" as const, label: "Equipe" }
    ],
    []
  );

  const activeProject = projects.find((item) => item.id === projectId) ?? null;
  const canExecute = activeProject !== null && (activeProject.role === "owner" || activeProject.role === "editor");
  const isOwner = activeProject?.role === "owner";

  function formatApiError(raw: string): string {
    const text = raw.trim();
    try {
      const parsed = JSON.parse(text) as { detail?: unknown };
      const detail = typeof parsed.detail === "string" ? parsed.detail : text;
      const normalized = detail.toLowerCase();
      if (normalized.includes("insufficient_balance") || normalized.includes("insufficient_quota")) {
        return "Sem saldo/quota nas chaves de IA configuradas (DeepSeek/OpenAI). Atualize billing ou troque as chaves no backend/.env.";
      }
      if (normalized.includes("daily ai token budget exceeded")) {
        return "Limite diario de tokens do DEVBUILDER foi atingido. Ajuste AI_DAILY_TOKEN_BUDGET.";
      }
      return detail;
    } catch {
      const normalized = text.toLowerCase();
      if (normalized.includes("insufficient_balance") || normalized.includes("insufficient_quota")) {
        return "Sem saldo/quota nas chaves de IA configuradas (DeepSeek/OpenAI). Atualize billing ou troque as chaves no backend/.env.";
      }
      return text || "Falha inesperada na API";
    }
  }

  function roleBadgeClass(role: ProjectRole): string {
    if (role === "owner") return "bg-emerald-900/30 text-emerald-200 border-emerald-700/50";
    if (role === "editor") return "bg-sky-900/30 text-sky-200 border-sky-700/50";
    return "bg-zinc-800 text-zinc-200 border-zinc-600";
  }

  async function apiFetch(path: string, init?: RequestInit) {
    const headers = new Headers(init?.headers ?? {});
    headers.set("Authorization", `Bearer ${token}`);
    const firstAttempt = await fetch(`${API_BASE}${path}`, { ...init, headers, credentials: "include" });
    if (firstAttempt.status !== 401) return firstAttempt;

    const renewedToken = await refreshAccessToken(API_BASE);
    if (!renewedToken) return firstAttempt;

    setAccessToken(renewedToken);
    setToken(renewedToken);
    const retryHeaders = new Headers(init?.headers ?? {});
    retryHeaders.set("Authorization", `Bearer ${renewedToken}`);
    return fetch(`${API_BASE}${path}`, { ...init, headers: retryHeaders, credentials: "include" });
  }

  async function logout() {
    if (token) {
      await fetch(`${API_BASE}/api/v1/auth/logout`, {
        method: "POST",
        credentials: "include",
        headers: { Authorization: `Bearer ${token}` }
      }).catch(() => undefined);
    }
    clearAccessToken();
    router.push("/login");
  }

  async function loadUserAndProjects(currentToken: string) {
    setLoadingUser(true);
    try {
      const [meResp, projectsResp] = await Promise.all([
        fetch(`${API_BASE}/api/v1/auth/me`, {
          headers: { Authorization: `Bearer ${currentToken}` },
          credentials: "include"
        }),
        fetch(`${API_BASE}/api/v1/projects`, {
          headers: { Authorization: `Bearer ${currentToken}` },
          credentials: "include"
        })
      ]);
      if (!meResp.ok || !projectsResp.ok) throw new Error("Falha de autenticacao");
      const meData = (await meResp.json()) as MeResponse;
      const projectData = (await projectsResp.json()) as Project[];
      setMe(meData);
      setProjects(projectData);
      if (projectData.length > 0) setProjectId((prev) => prev ?? projectData[0].id);
    } catch {
      await logout();
    } finally {
      setLoadingUser(false);
    }
  }

  async function handleCreateProject(event: FormEvent) {
    event.preventDefault();
    if (!token) return;
    setProjectError("");
    try {
      const response = await apiFetch("/api/v1/projects", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name: projectName })
      });
      if (!response.ok) throw new Error(await response.text());
      const created = (await response.json()) as Project;
      setProjects((prev) => [created, ...prev]);
      setProjectId(created.id);
    } catch (err) {
      setProjectError(err instanceof Error ? err.message : "Falha ao criar projeto");
    }
  }

  async function loadMembers() {
    if (!token || projectId === null) return;
    setMembersLoading(true);
    setMembersError("");
    try {
      const response = await apiFetch(`/api/v1/projects/${projectId}/members`);
      if (!response.ok) throw new Error(await response.text());
      const data = (await response.json()) as ProjectMember[];
      setMembers(data);
      if (historyMemberId !== null && !data.some((m) => m.user_id === historyMemberId)) {
        setHistoryMemberId(null);
      }
    } catch (err) {
      setMembersError(err instanceof Error ? err.message : "Falha ao carregar membros");
    } finally {
      setMembersLoading(false);
    }
  }

  async function handleAddMember(event: FormEvent) {
    event.preventDefault();
    if (!isOwner || !token || projectId === null) return;
    setMembersError("");
    try {
      const response = await apiFetch(`/api/v1/projects/${projectId}/members`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email: memberEmail, role: memberRole })
      });
      if (!response.ok) throw new Error(await response.text());
      setMemberEmail("");
      await loadMembers();
    } catch (err) {
      setMembersError(err instanceof Error ? err.message : "Falha ao adicionar membro");
    }
  }

  async function handleUpdateMemberRole(memberUserId: number, role: ProjectRole) {
    if (!isOwner || !token || projectId === null) return;
    setMembersError("");
    try {
      const response = await apiFetch(`/api/v1/projects/${projectId}/members/${memberUserId}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ role })
      });
      if (!response.ok) throw new Error(await response.text());
      await loadMembers();
    } catch (err) {
      setMembersError(err instanceof Error ? err.message : "Falha ao atualizar papel");
    }
  }

  async function handleRemoveMember(memberUserId: number) {
    if (!isOwner || !token || projectId === null) return;
    setMembersError("");
    try {
      const response = await apiFetch(`/api/v1/projects/${projectId}/members/${memberUserId}`, {
        method: "DELETE"
      });
      if (!response.ok) throw new Error(await response.text());
      await loadMembers();
    } catch (err) {
      setMembersError(err instanceof Error ? err.message : "Falha ao remover membro");
    }
  }

  async function handleAiSubmit(event: FormEvent) {
    event.preventDefault();
    if (!token || projectId === null || !canExecute) return;
    setAiLoading(true);
    setAiError("");
    setAiResult(null);
    try {
      const response = await apiFetch("/api/v1/ai/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          project_id: projectId,
          purpose: "playground",
          messages: [{ role: "user", content: aiPrompt }]
        })
      });
      if (!response.ok) throw new Error(formatApiError(await response.text()));
      setAiResult((await response.json()) as ChatResponse);
    } catch (err) {
      setAiError(err instanceof Error ? err.message : "Falha ao chamar IA");
    } finally {
      setAiLoading(false);
    }
  }

  async function handleSandboxSubmit(event: FormEvent) {
    event.preventDefault();
    if (!token || projectId === null || !canExecute) return;
    setSandboxLoading(true);
    setSandboxError("");
    setSandboxResult(null);
    try {
      const response = await apiFetch("/api/v1/sandbox/python", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ project_id: projectId, code })
      });
      if (!response.ok) throw new Error(formatApiError(await response.text()));
      setSandboxResult((await response.json()) as SandboxResponse);
    } catch (err) {
      setSandboxError(err instanceof Error ? err.message : "Falha na sandbox");
    } finally {
      setSandboxLoading(false);
    }
  }

  async function loadHistory(page = historyPage) {
    if (!token || projectId === null) return;
    setHistoryLoading(true);
    setHistoryError("");
    try {
      const offset = page * HISTORY_PAGE_SIZE;
      const memberFilter = historyMemberId ? `&member_user_id=${historyMemberId}` : "";
      const [aiResp, sandboxResp] = await Promise.all([
        apiFetch(`/api/v1/ai/runs?project_id=${projectId}&limit=${HISTORY_PAGE_SIZE}&offset=${offset}${memberFilter}`),
        apiFetch(`/api/v1/sandbox/runs?project_id=${projectId}&limit=${HISTORY_PAGE_SIZE}&offset=${offset}${memberFilter}`)
      ]);
      if (!aiResp.ok || !sandboxResp.ok) {
        throw new Error(`Falha ao carregar historico (${aiResp.status}/${sandboxResp.status})`);
      }
      setAiRuns((await aiResp.json()) as AiRun[]);
      setSandboxRuns((await sandboxResp.json()) as SandboxRun[]);
    } catch (err) {
      setHistoryError(err instanceof Error ? err.message : "Falha no historico");
    } finally {
      setHistoryLoading(false);
    }
  }

  useEffect(() => {
    const stored = getAccessToken();
    if (!stored) {
      router.push("/login");
      return;
    }
    setToken(stored);
    void loadUserAndProjects(stored);
  }, []);

  useEffect(() => {
    if (projectId !== null) {
      setHistoryPage(0);
      void loadMembers();
    }
  }, [projectId]);

  useEffect(() => {
    if (tab === "history") {
      void loadHistory();
    }
  }, [tab, projectId, historyPage, historyMemberId]);

  if (loadingUser) {
    return <main className="ds-shell">Carregando...</main>;
  }

  return (
    <main className="ds-shell">
      <section className="ds-wrap flex flex-col gap-6">
        <header className="ds-card flex items-center justify-between p-6">
          <div>
            <h1 className="text-3xl font-semibold">DEVBUILDER Console</h1>
            <p className="mt-2 text-sm text-zinc-300">API: {API_BASE}</p>
            {me && <p className="text-xs text-zinc-400">usuario: {me.email}</p>}
          </div>
          <button onClick={() => void logout()} className="ds-btn px-3 py-2 text-sm">
            Sair
          </button>
        </header>

        <section className="ds-card space-y-3 p-4">
          <p className="text-sm font-medium">Projeto ativo</p>
          <select
            value={projectId ?? ""}
            onChange={(event) => setProjectId(Number(event.target.value))}
            className="ds-select px-3 py-2 text-sm"
          >
            <option value="" disabled>
              selecione
            </option>
            {projects.map((project) => (
              <option key={project.id} value={project.id}>
                #{project.id} {project.name} ({project.role})
              </option>
            ))}
          </select>
          <form className="flex gap-2" onSubmit={handleCreateProject}>
            <input
              value={projectName}
              onChange={(event) => setProjectName(event.target.value)}
              placeholder="Novo projeto"
              className="ds-input px-3 py-2 text-sm"
            />
            <button className="ds-btn px-3 py-2 text-sm">Criar</button>
          </form>
          {projectError && <p className="text-xs text-red-300">{projectError}</p>}
          {activeProject && (
            <p className="text-xs text-zinc-400">
              papel atual:{" "}
              <span className={`inline-flex rounded border px-2 py-0.5 ${roleBadgeClass(activeProject.role)}`}>
                {activeProject.role}
              </span>
            </p>
          )}
        </section>

        <nav className="ds-segment grid-cols-4">
          {tabs.map((item) => (
            <button
              key={item.key}
              type="button"
              onClick={() => setTab(item.key)}
              className={`ds-segment-btn px-3 py-2 text-sm ${tab === item.key ? "ds-segment-btn-active" : ""}`}
            >
              {item.label}
            </button>
          ))}
        </nav>

        {tab === "ai" && (
          <section className="ds-card p-6">
            <form className="space-y-3" onSubmit={handleAiSubmit}>
              <textarea
                value={aiPrompt}
                onChange={(event) => setAiPrompt(event.target.value)}
                rows={5}
                className="ds-textarea px-3 py-2 text-sm"
              />
              <button disabled={projectId === null || aiLoading || !canExecute} className="ds-btn ds-btn-primary px-4 py-2 text-sm disabled:opacity-60">
                {aiLoading ? "Executando..." : "Executar IA"}
              </button>
            </form>
            {!canExecute && <p className="mt-3 text-xs text-amber-300">Seu papel atual nao permite executar IA.</p>}
            {aiError && <p className="mt-3 text-sm text-red-300">{aiError}</p>}
            {aiResult && <pre className="mt-3 overflow-x-auto rounded bg-zinc-950 p-3 text-xs">{JSON.stringify(aiResult, null, 2)}</pre>}
          </section>
        )}

        {tab === "sandbox" && (
          <section className="ds-card p-6">
            <form className="space-y-3" onSubmit={handleSandboxSubmit}>
              <textarea
                value={code}
                onChange={(event) => setCode(event.target.value)}
                rows={8}
                className="ds-textarea px-3 py-2 font-mono text-sm"
              />
              <button disabled={projectId === null || sandboxLoading || !canExecute} className="ds-btn ds-btn-primary px-4 py-2 text-sm disabled:opacity-60">
                {sandboxLoading ? "Executando..." : "Executar Sandbox"}
              </button>
            </form>
            {!canExecute && <p className="mt-3 text-xs text-amber-300">Seu papel atual nao permite executar sandbox.</p>}
            {sandboxError && <p className="mt-3 text-sm text-red-300">{sandboxError}</p>}
            {sandboxResult && <pre className="mt-3 overflow-x-auto rounded bg-zinc-950 p-3 text-xs">{JSON.stringify(sandboxResult, null, 2)}</pre>}
          </section>
        )}

        {tab === "history" && (
          <section className="space-y-3">
            <div className="ds-card flex flex-wrap items-center justify-between gap-2 p-3">
              <p className="text-sm">Pagina {historyPage + 1}</p>
              <div className="flex items-center gap-2">
                <select
                  value={historyMemberId ?? ""}
                  onChange={(event) => {
                    setHistoryPage(0);
                    setHistoryMemberId(event.target.value ? Number(event.target.value) : null);
                  }}
                  className="ds-select px-2 py-1 text-xs"
                >
                  <option value="">todos os membros</option>
                  {members.map((member) => (
                    <option key={member.user_id} value={member.user_id}>
                      {member.email}
                    </option>
                  ))}
                </select>
                <button
                  type="button"
                  disabled={historyPage === 0 || historyLoading}
                  onClick={() => setHistoryPage((prev) => Math.max(0, prev - 1))}
                  className="ds-btn px-3 py-1 text-xs disabled:opacity-50"
                >
                  Anterior
                </button>
                <button
                  type="button"
                  disabled={historyLoading || (aiRuns.length < HISTORY_PAGE_SIZE && sandboxRuns.length < HISTORY_PAGE_SIZE)}
                  onClick={() => setHistoryPage((prev) => prev + 1)}
                  className="ds-btn px-3 py-1 text-xs disabled:opacity-50"
                >
                  Proxima
                </button>
              </div>
            </div>
            <div className="grid gap-4 lg:grid-cols-2">
              <div className="ds-card p-4">
                <p className="mb-2 text-sm font-medium">IA Runs</p>
                {aiRuns.map((run) => (
                  <pre key={run.id} className="mb-2 overflow-x-auto rounded bg-zinc-950 p-2 text-xs">{JSON.stringify(run, null, 2)}</pre>
                ))}
              </div>
              <div className="ds-card p-4">
                <p className="mb-2 text-sm font-medium">Sandbox Runs</p>
                {sandboxRuns.map((run) => (
                  <pre key={run.id} className="mb-2 overflow-x-auto rounded bg-zinc-950 p-2 text-xs">{JSON.stringify(run, null, 2)}</pre>
                ))}
              </div>
            </div>
            {historyLoading && <p className="text-sm text-zinc-300">Carregando...</p>}
            {historyError && <p className="text-sm text-red-300">{historyError}</p>}
          </section>
        )}

        {tab === "team" && (
          <section className="ds-card space-y-3 p-4">
            <div className="flex items-center justify-between">
              <p className="text-sm font-medium">Equipe do projeto</p>
              <button type="button" onClick={() => void loadMembers()} className="ds-btn px-2 py-1 text-xs">
                Atualizar
              </button>
            </div>

            {isOwner && (
              <form className="grid gap-2 sm:grid-cols-[1fr_auto_auto]" onSubmit={handleAddMember}>
                <input
                  value={memberEmail}
                  onChange={(event) => setMemberEmail(event.target.value)}
                  placeholder="email do membro"
                  className="ds-input px-3 py-2 text-sm"
                />
                <select
                  value={memberRole}
                  onChange={(event) => setMemberRole(event.target.value as "editor" | "viewer")}
                  className="ds-select px-3 py-2 text-sm"
                >
                  <option value="editor">editor</option>
                  <option value="viewer">viewer</option>
                </select>
                <button className="ds-btn px-3 py-2 text-sm">Adicionar</button>
              </form>
            )}

            <div className="space-y-2">
              {members.map((member) => (
                <div key={member.user_id} className="ds-card px-3 py-2">
                  <div className="flex items-center justify-between gap-3">
                    <p className="truncate text-sm">{member.email}</p>
                    <span className={`inline-flex rounded border px-2 py-0.5 text-xs ${roleBadgeClass(member.role)}`}>
                      {member.role}
                    </span>
                  </div>
                  {isOwner && me && member.user_id !== me.id && (
                    <div className="mt-2 flex items-center gap-2">
                      <select
                        value={member.role}
                        onChange={(event) => void handleUpdateMemberRole(member.user_id, event.target.value as ProjectRole)}
                        className="ds-select px-2 py-1 text-xs"
                      >
                        <option value="owner">owner</option>
                        <option value="editor">editor</option>
                        <option value="viewer">viewer</option>
                      </select>
                      <button
                        type="button"
                        onClick={() => void handleRemoveMember(member.user_id)}
                        className="ds-btn px-2 py-1 text-xs"
                      >
                        Remover
                      </button>
                    </div>
                  )}
                </div>
              ))}
              {!members.length && !membersLoading && <p className="text-xs text-zinc-400">Sem membros.</p>}
              {membersLoading && <p className="text-xs text-zinc-400">Carregando membros...</p>}
            </div>

            {membersError && <p className="text-xs text-red-300">{membersError}</p>}
          </section>
        )}
      </section>
    </main>
  );
}
