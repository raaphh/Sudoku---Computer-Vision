"use client";

import { useState } from "react";

import { ErrorBox } from "@/components/Feedback";
import { ImagePicker } from "@/components/ImagePicker";
import { ImageWithGrids } from "@/components/ImageWithGrids";
import { api, type CompareItem } from "@/lib/api";
import { useImageFile } from "@/lib/useImageFile";

export function CompareView() {
  const { preview, setFile } = useImageFile();
  const [results, setResults] = useState<CompareItem[] | null>(null);
  const [error, setError] = useState<unknown>(null);
  const [loading, setLoading] = useState(false);

  const compare = async (picked: File) => {
    setFile(picked);
    setResults(null);
    setError(null);
    setLoading(true);
    try {
      setResults((await api.compare(picked)).results);
    } catch (err) {
      setError(err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex flex-col gap-6">
      <header>
        <h1 className="text-2xl font-semibold text-slate-900">Comparer les détecteurs</h1>
        <p className="text-slate-600">
          La même image passe par chaque algorithme de détection : grilles trouvées et temps de calcul.
        </p>
      </header>

      <ImagePicker onPick={compare} disabled={loading} />
      {loading && <p className="text-sm text-slate-500">Comparaison en cours…</p>}
      {error != null && <ErrorBox error={error} />}

      {results && preview && (
        <section className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {results.map((item) => (
            <article key={item.detector} className="flex flex-col gap-3 rounded-lg border border-slate-200 bg-white p-4">
              <div className="flex items-baseline justify-between gap-2">
                <h2 className="font-semibold text-slate-900">{item.detector}</h2>
                {item.latency_ms != null && (
                  <span className="text-sm tabular-nums text-slate-500">{item.latency_ms.toFixed(1)} ms</span>
                )}
              </div>
              {item.error ? (
                <p className="rounded-md bg-slate-100 p-3 text-sm text-slate-600">
                  {item.available ? "Échec : " : "Indisponible : "}
                  {item.error}
                </p>
              ) : (
                <p className="text-sm text-slate-700">
                  {item.grids.length === 0
                    ? "Aucune grille trouvée"
                    : `${item.grids.length} grille(s), confiance ${item.grids
                        .map((g) => `${Math.round(g.confidence * 100)} %`)
                        .join(", ")}`}
                </p>
              )}
              <ImageWithGrids src={preview} grids={item.grids.map((g) => g.corners)} alt={`Détection ${item.detector}`} />
            </article>
          ))}
        </section>
      )}
    </div>
  );
}
