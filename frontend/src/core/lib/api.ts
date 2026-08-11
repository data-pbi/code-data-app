/** Cliente HTTP mínimo — todas as rotas passam pelo proxy /api do Vite. */

export type QueryParams = Record<
  string,
  string | number | (string | number)[] | null | undefined
>;

const TOKEN_KEY = "lutiner-token";
export const EVENTO_SESSAO_EXPIRADA = "auth:sessao-expirada";

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token: string | null): void {
  if (token) localStorage.setItem(TOKEN_KEY, token);
  else localStorage.removeItem(TOKEN_KEY);
}

export function buildQuery(params: QueryParams): string {
  const q = new URLSearchParams();
  for (const [chave, valor] of Object.entries(params)) {
    if (valor == null) continue;
    if (Array.isArray(valor)) valor.forEach((v) => q.append(chave, String(v)));
    else q.append(chave, String(valor));
  }
  const s = q.toString();
  return s ? `?${s}` : "";
}

function cabecalhos(comCorpo: boolean): Record<string, string> {
  const h: Record<string, string> = {};
  if (comCorpo) h["Content-Type"] = "application/json";
  const token = getToken();
  if (token) h["Authorization"] = `Bearer ${token}`;
  return h;
}

/** 401 com token presente = sessão expirou/invalidou → avisa o AuthContext. */
function tratar401(resp: Response, tinhaToken: boolean): void {
  if (resp.status === 401 && tinhaToken) {
    window.dispatchEvent(new Event(EVENTO_SESSAO_EXPIRADA));
  }
}

export async function apiGet<T>(
  rota: string,
  params: QueryParams = {},
  signal?: AbortSignal,
): Promise<T> {
  const tinhaToken = getToken() != null;
  const resp = await fetch(`${rota}${buildQuery(params)}`, {
    signal,
    headers: cabecalhos(false),
  });
  if (!resp.ok) {
    tratar401(resp, tinhaToken);
    const corpo = await resp.json().catch(() => null);
    throw new Error(corpo?.detail ?? `Erro ${resp.status} em ${rota}`);
  }
  return resp.json();
}

interface Resposta<T> {
  status: number;
  body: T | null;
}

async function enviar<T>(
  rota: string,
  metodo: "POST" | "PUT" | "DELETE",
  corpo?: unknown,
): Promise<Resposta<T>> {
  const tinhaToken = getToken() != null;
  const resp = await fetch(rota, {
    method: metodo,
    headers: cabecalhos(corpo !== undefined),
    body: corpo !== undefined ? JSON.stringify(corpo) : undefined,
  });
  tratar401(resp, tinhaToken);
  const body = (await resp.json().catch(() => null)) as T | null;
  return { status: resp.status, body };
}

export function apiPost<T>(rota: string, corpo?: unknown): Promise<Resposta<T>> {
  return enviar<T>(rota, "POST", corpo);
}

export function apiPut<T>(rota: string, corpo?: unknown): Promise<Resposta<T>> {
  return enviar<T>(rota, "PUT", corpo);
}

export function apiDelete<T>(rota: string): Promise<Resposta<T>> {
  return enviar<T>(rota, "DELETE");
}
