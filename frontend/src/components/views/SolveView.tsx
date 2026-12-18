"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { ErrorBox, Timings } from "@/components/Feedback";
import { ImagePicker } from "@/components/ImagePicker";
import { ImageWithGrids } from "@/components/ImageWithGrids";
import { SudokuBoard } from "@/components/SudokuBoard";
import { api, type GridOut, type ModelsResponse, type SolveResponse } from "@/lib/api";
import { STATUS_HELP, STATUS_LABEL, downloadText, gridToString, gridToText } from "@/lib/sudoku";
import { useImageFile } from "@/lib/useImageFile";

const STATUS_TONE: Record<GridOut["status"], string> = {
  solved: "bg-emerald-100 text-emerald-800",
  multiple_solutions: "bg-amber-100 text-amber-800",
  invalid: "bg-red-100 text-red-800",
  unsolvable: "bg-red-100 text-red-800",
};

export function SolveView() {
  const { file, preview, setFile } = useImageFile();
  const [models, setModels] = useState<ModelsResponse | null>(null);
  const [detector, setDetector] = useState("");
  const [useRepair, setUseRepair] = useState(true);
  const [result, setResult] = useState<SolveResponse | null>(null);
  const [showOverlay, setShowOverlay] = useState(true);
  const [error, setError] = useState<unknown>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    api
      .models()
      .then((m) => {
        setModels(m);
        setDetector(m.defaults.detector);
      })
      .catch(setError);
  }, []);

  const choose = (picked: File) => {
    setFile(picked);
    setResult(null);
    setError(null);
  };

  const solve = async () => {
    if (!file) return;
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      setResult(await api.solve(file, { detector, useRepair }));
    } catch (err) {
      setError(err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex flex-col gap-6">
      <header>
        <h1 className="text-2xl font-semibold text-slate-900">Résoudre une grille</h1>
        <p className="text-slate-600">
          Importez une photo ou une capture : toutes les grilles sont détectées, lues et résolues.
        </p>
      </header>

      <section className="grid gap-4 lg:grid-cols-[1fr_18rem]">
        <ImagePicker onPick={choose} disabled={loading} />
        <div className="flex flex-col gap-3 rounded-lg border border-slate-200 bg-white p-4">
          <label className="flex flex-col gap-1 text-sm">
            <span className="font-medium text-slate-700">Algorithme de détection</span>
            <select
              value={detector}
              onChange={(event) => setDetector(event.target.value)}
              className="rounded-md border border-slate-300 px-2 py-1.5"
            >
              {models?.detectors.map((d) => (
                <option key={d.name} value={d.name} disabled={!d.available}>
                  {d.name}
                  {d.available ? "" : " (indisponible)"}
                </option>
              ))}
            </select>
          </label>
          <label className="flex items-center gap-2 text-sm text-slate-700">
            <input type="checkbox" checked={useRepair} onChange={(e) => setUseRepair(e.target.checked)} />
            Corriger les erreurs de lecture
          </label>
          <button
            type="button"
            onClick={solve}
            disabled={!file || loading}
            className="mt-auto rounded-md bg-indigo-600 px-4 py-2 font-medium text-white hover:bg-indigo-500 disabled:opacity-50"
          >
            {loading ? "Résolution…" : "Lancer la résolution"}
          </button>
        </div>
      </section>

      {error != null && <ErrorBox error={error} />}

      {preview && (
        <section className="flex flex-col gap-3">
          {result?.overlay_png_base64 && (
            <label className="flex items-center gap-2 text-sm text-slate-700">
              <input type="checkbox" checked={showOverlay} onChange={(e) => setShowOverlay(e.target.checked)} />
              Afficher la solution sur l&apos;image
            </label>
          )}
          <ImageWithGrids
            src={
              result?.overlay_png_base64 && showOverlay
                ? `data:image/png;base64,${result.overlay_png_base64}`
                : preview
            }
            grids={result?.grids.map((g) => g.corners) ?? []}
            alt="Image importée"
          />
        </section>
      )}

      {result && (
        <>
          <section className="grid gap-6 md:grid-cols-2">
            {result.grids.map((grid, i) => (
              <GridCard key={i} index={i} grid={grid} />
            ))}
          </section>
          <section className="rounded-lg border border-slate-200 bg-white p-4">
            <h2 className="mb-2 font-medium text-slate-900">
              Latence <span className="font-normal text-slate-500">({Object.values(result.algorithms).join(" · ")})</span>
            </h2>
            <Timings timings={result.timings_ms} />
          </section>
        </>
      )}
    </div>
  );
}

function GridCard({ index, grid }: { index: number; grid: GridOut }) {
  const exportGrid = grid.solution ?? grid.read_grid;
  return (
    <article className="flex flex-col gap-3 rounded-lg border border-slate-200 bg-white p-4">
      <div className="flex items-center justify-between gap-2">
        <h2 className="font-semibold text-slate-900">Grille {index + 1}</h2>
        <span className={`rounded-full px-2.5 py-0.5 text-xs font-medium ${STATUS_TONE[grid.status]}`}>
          {STATUS_LABEL[grid.status]}
        </span>
      </div>
      <p className="text-sm text-slate-600">{STATUS_HELP[grid.status]}</p>
      <SudokuBoard
        givens={grid.read_grid}
        solution={grid.solution}
        conflicts={grid.conflicts}
        confidences={grid.cell_confidences}
        repaired={grid.repaired_cells}
      />
      {grid.repaired_cells.length > 0 && (
        <p className="text-sm text-amber-800">
          {grid.repaired_cells.length} chiffre(s) corrigé(s) automatiquement (fond orange, survolez pour le détail).
        </p>
      )}
      <div className="flex flex-wrap gap-2">
        <button
          type="button"
          onClick={() => downloadText(`sudoku-${index + 1}.txt`, gridToText(exportGrid))}
          className="rounded-md border border-slate-300 px-3 py-1.5 text-sm hover:bg-slate-50"
        >
          Exporter
        </button>
        <Link
          href={`/grid?g=${gridToString(grid.read_grid)}`}
          className="rounded-md border border-slate-300 px-3 py-1.5 text-sm hover:bg-slate-50"
        >
          Corriger à la main
        </Link>
      </div>
    </article>
  );
}
