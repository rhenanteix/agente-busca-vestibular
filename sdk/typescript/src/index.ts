export type PageResponse<T = Record<string, unknown>> = {
  data: T[];
  pagination: { page: number; page_size: number; total: number; total_pages: number };
};

export type RotaClientOptions = {
  baseUrl?: string;
  apiKey?: string;
  timeoutMs?: number;
  fetch?: typeof fetch;
};

export class RotaClient {
  readonly baseUrl: string;
  private readonly apiKey?: string;
  private readonly timeoutMs: number;
  private readonly fetcher: typeof fetch;

  constructor(options: RotaClientOptions = {}) {
    this.baseUrl = (options.baseUrl ?? "http://127.0.0.1:8000").replace(/\/$/, "");
    this.apiKey = options.apiKey;
    this.timeoutMs = options.timeoutMs ?? 20000;
    this.fetcher = options.fetch ?? fetch;
  }

  async get<T = unknown>(path: string, params: Record<string, string | number | boolean | undefined> = {}): Promise<T> {
    const url = new URL(this.baseUrl + path);
    for (const [key, value] of Object.entries(params)) {
      if (value !== undefined) url.searchParams.set(key, String(value));
    }
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), this.timeoutMs);
    try {
      const response = await this.fetcher(url, {
        headers: { Accept: "application/json", ...(this.apiKey ? { "X-API-Key": this.apiKey } : {}) },
        signal: controller.signal,
      });
      if (!response.ok) throw new Error(`Rota API ${response.status}`);
      return (await response.json()) as T;
    } finally {
      clearTimeout(timer);
    }
  }

  health() { return this.get("/health"); }
  institutions(params: Record<string, string | number | boolean | undefined> = {}) { return this.get<PageResponse>("/api/v1/instituicoes", params); }
  courses(params: Record<string, string | number | boolean | undefined> = {}) { return this.get<PageResponse>("/api/v1/cursos", params); }
  admissions(params: Record<string, string | number | boolean | undefined> = {}) { return this.get<PageResponse>("/api/v1/processos-seletivos", params); }
  opportunities(params: Record<string, string | number | boolean | undefined> = {}) { return this.get<PageResponse>("/api/v1/oportunidades", params); }
  scholarships(params: Record<string, string | number | boolean | undefined> = {}) { return this.get<PageResponse>("/api/v1/bolsas", params); }
  events(params: Record<string, string | number | boolean | undefined> = {}) { return this.get<PageResponse>("/api/v1/eventos", params); }
  datasets() { return this.get("/api/v1/datasets"); }
  changes(params: Record<string, string | number | boolean | undefined> = {}) { return this.get("/api/v1/changes", params); }
  regionalEvents(params: Record<string, string | number | boolean | undefined> = {}) { return this.get<PageResponse>("/api/v1/eventos", { regional_scope: "regional", ...params }); }
  freeEvents(params: Record<string, string | number | boolean | undefined> = {}) { return this.get<PageResponse>("/api/v1/eventos/gratuitos", params); }
  openAdmissions(params: Record<string, string | number | boolean | undefined> = {}) { return this.get<PageResponse>("/api/v1/processos-seletivos/abertos", params); }
  communityOpportunities(params: Record<string, string | number | boolean | undefined> = {}) { return this.get<PageResponse>("/api/v1/eventos/comunidade", params); }
  regionalCalendar(params: Record<string, string | number | boolean | undefined> = {}) { return this.get<PageResponse>("/api/v1/calendario/regional", params); }
  intelligence(params: Record<string, string | number | boolean | undefined> = {}) { return this.get("/api/v1/intelligence/overview", params); }
  transparencySummary(params: Record<string, string | number | boolean | undefined> = {}) { return this.get("/api/v1/transparency/summary", params); }
  transparencyQuality(params: Record<string, string | number | boolean | undefined> = {}) { return this.get("/api/v1/transparency/quality", params); }
  transparencyCoverage(params: Record<string, string | number | boolean | undefined> = {}) { return this.get("/api/v1/transparency/coverage", params); }
  transparencyFreshness(params: Record<string, string | number | boolean | undefined> = {}) { return this.get("/api/v1/transparency/freshness", params); }
  transparencySources(params: Record<string, string | number | boolean | undefined> = {}) { return this.get("/api/v1/transparency/sources", params); }
  transparencyHistory(params: Record<string, string | number | boolean | undefined> = {}) { return this.get("/api/v1/transparency/history", params); }
  transparencyUpdates(params: Record<string, string | number | boolean | undefined> = {}) { return this.get("/api/v1/transparency/updates", params); }
  transparencyMethodology() { return this.get("/api/v1/transparency/methodology"); }
  eventEvidences(eventoId: string) { return this.get(`/api/v1/eventos/${eventoId}/evidencias`); }
  eventHistory(eventoId: string) { return this.get(`/api/v1/eventos/${eventoId}/historico`); }
}