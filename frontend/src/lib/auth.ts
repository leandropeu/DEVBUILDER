export const ACCESS_TOKEN_KEY = "devbuilder_access_token";

export function getAccessToken(): string {
  if (typeof window === "undefined") return "";
  return window.localStorage.getItem(ACCESS_TOKEN_KEY) ?? "";
}

export function setAccessToken(token: string): void {
  if (typeof window === "undefined") return;
  window.localStorage.setItem(ACCESS_TOKEN_KEY, token);
}

export function clearAccessToken(): void {
  if (typeof window === "undefined") return;
  window.localStorage.removeItem(ACCESS_TOKEN_KEY);
}

export async function refreshAccessToken(apiBase: string): Promise<string> {
  const response = await fetch(`${apiBase}/api/v1/auth/refresh`, {
    method: "POST",
    credentials: "include"
  });
  if (!response.ok) {
    clearAccessToken();
    return "";
  }
  const data = (await response.json()) as { access_token: string };
  setAccessToken(data.access_token);
  return data.access_token;
}
