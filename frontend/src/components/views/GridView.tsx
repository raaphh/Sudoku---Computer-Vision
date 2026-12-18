"use client";

import { useSearchParams } from "next/navigation";
import { useState } from "react";

import { ErrorBox } from "@/components/Feedback";
import { SudokuBoard } from "@/components/SudokuBoard";
import { api, type GridSolveResponse } from "@/lib/api";
import { EXAMPLE, STATUS_HELP, STATUS_LABEL, downloadText, emptyGrid, gridFromString, gridToText } from "@/lib/sudoku";

export function GridView() {
  // Une grille peut arriver de la page Résoudre (« Corriger à la main ») : /grid?g=<81 chiffres>
  const initial = gridFromString(useSearchParams().get("g"));
  const [grid, setGrid] = useState(() => initial ?? emptyGrid());
  const [result, setResult] = useState<GridSolveResponse | null>(null);
  const [error, setError] = useState<unknown>(null);
  const [loading, setLoading] = useState(false);

  const update = (next: number[][]) => {
    setGrid(next);
    setResult(null);
    setError(null);
  };

  const setCell = (r: number, c: number, value: number) =>
    update(grid.map((row, i) => (i === r ? row.map((v, j) => (j === c ? value : v)) : row)));

  const solve = async () => {
    setLoading(true);
    setError(null);
    try {
      setResult(await api.solveGrid(grid));
    } catch (err) {
      setError(err);
    } finally {
      setLoading(false);
    }
  };

  const button = "rounded-md border border-slate-300 px-3 py-1.5 text-sm hover:bg-slate-50";

  return (
    <div className="flex flex-col gap-6">
      <header>
        <h1 className="text-2xl font-semibold text-slate-900">Saisir une grille</h1>
        <p className="text-slate-600">Tapez les chiffres connus, laissez les autres cases vides, puis résolvez.</p>
      </header>

      <div className="flex flex-col gap-6 md:flex-row md:items-start">
        <SudokuBoard givens={grid} solution={result?.solution} conflicts={result?.conflicts} onChange={setCell} />

        <div className="flex flex-col gap-3 md:w-72">
          <button
            type="button"
            onClick={solve}
            disabled={loading}
            className="rounded-md bg-indigo-600 px-4 py-2 font-medium text-white hover:bg-indigo-500 disabled:opacity-50"
          >
            {loading ? "Résolution…" : "Résoudre"}
          </button>
          <div className="flex flex-wrap gap-2">
            <button type="button" className={button} onClick={() => update(emptyGrid())}>
              Effacer
            </button>
            <button type="button" className={button} onClick={() => update(EXAMPLE)}>
              Exemple
            </button>
            {result?.solution && (
              <button type="button" className={button} onClick={() => downloadText("sudoku.txt", gridToText(result.solution!))}>
                Exporter
              </button>
            )}
          </div>

          {error != null && <ErrorBox error={error} />}
          {result && (
            <div className="rounded-lg border border-slate-200 bg-white p-4 text-sm">
              <p className="font-semibold text-slate-900">{STATUS_LABEL[result.status]}</p>
              <p className="text-slate-600">{STATUS_HELP[result.status]}</p>
              <p className="mt-2 tabular-nums text-slate-500">
                {result.latency_ms.toFixed(1)} ms
                {result.stats.nodes != null &&
                  ` · ${result.stats.nodes} nœud${result.stats.nodes > 1 ? "s" : ""} exploré${result.stats.nodes > 1 ? "s" : ""}`}
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
