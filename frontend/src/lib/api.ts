/**
 * Client de l'API Python (FastAPI). Les types reprennent api/app/schemas.py :
 * si un schéma change côté API, il faut le changer ici aussi.
 *
 * L'URL est figée au build (NEXT_PUBLIC_API_URL, voir README).
 */

export const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export type Grid = number[][];
export type SolveStatus = "solved" | "invalid" | "unsolvable" | "multiple_solutions";
export type Cell = [number, number];

export interface AlgorithmInfo {
  name: string;
  available: boolean;
  error: string | null;
}

export interface ModelsResponse {
  detectors: AlgorithmInfo[];
  classifiers: AlgorithmInfo[];
  solvers: AlgorithmInfo[];
  defaults: { detector: string; classifier: string; solver: string };
}

export interface RepairedCell {
  row: number;
  col: number;
  old: number;
  new: number;
}

export interface GridOut {
  corners: number[][];
  detection_confidence: number;
  read_grid: Grid;
  cell_confidences: number[][];
  status: SolveStatus;
  solution: Grid | null;
  conflicts: Cell[];
  repaired_cells: RepairedCell[];
}

export interface SolveResponse {
  grids: GridOut[];
  overlay_png_base64: string | null;
  timings_ms: Record<string, number>;
  algorithms: Record<string, string>;
}

export interface GridSolveResponse {
  status: SolveStatus;
  solution: Grid | null;
  conflicts: Cell[];
  stats: Record<string, number>;
  latency_ms: number;
}

export interface CompareItem {
  detector: string;
  available: boolean;
  error: string | null;
  grids: { corners: number[][]; confidence: number }[];
  latency_ms: number | null;
}

/** Erreur renvoyée par l'API ({error, message}) ou erreur réseau (status 0). */
export class ApiError extends Error {
  constructor(
    public status: number,
    public code: string,
    message: string,
  ) {
    super(message);
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${API_URL}${path}`, init);
  } catch {
    throw new ApiError(0, "NetworkError", `Impossible de joindre l'API (${API_URL}). Est-elle lancée ?`);
  }
  if (response.ok) return (await response.json()) as T;

  let code = `HTTP${response.status}`;
  let message = response.statusText || "Erreur inconnue";
  try {
    const body = await response.json();
    if (body.error) code = body.error;
    if (typeof body.message === "string") {
      message = body.message;
    } else if (Array.isArray(body.detail)) {
      // Erreur de validation FastAPI (422) : liste de problèmes.
      message = body.detail.map((d: { msg: string }) => d.msg).join(" ; ");
    }
  } catch {
    // réponse sans JSON : on garde le statut HTTP
  }
  throw new ApiError(response.status, code, message);
}

function imageForm(file: File): FormData {
  const form = new FormData();
  form.append("file", file);
  return form;
}

export const api = {
  models: () => request<ModelsResponse>("/models"),

  solve: (file: File, options: { detector?: string; useRepair?: boolean } = {}) => {
    const params = new URLSearchParams();
    if (options.detector) params.set("detector", options.detector);
    if (options.useRepair !== undefined) params.set("use_repair", String(options.useRepair));
    return request<SolveResponse>(`/solve?${params}`, { method: "POST", body: imageForm(file) });
  },

  solveGrid: (grid: Grid) =>
    request<GridSolveResponse>("/solve/grid", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ grid }),
    }),

  compare: (file: File) =>
    request<{ results: CompareItem[] }>("/compare", { method: "POST", body: imageForm(file) }),
};
