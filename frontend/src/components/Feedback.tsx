import { ApiError } from "@/lib/api";

const STEP_LABEL: Record<string, string> = {
  decode: "Décodage",
  detection: "Détection",
  rectification: "Redressement",
  recognition: "Lecture (CNN)",
  solving: "Résolution",
  rendering: "Superposition",
  total: "Total",
};

/** Latence de chaque étape du pipeline (renvoyée par l'API). */
export function Timings({ timings }: { timings: Record<string, number> }) {
  const steps = Object.entries(timings).filter(([step]) => step !== "total");
  return (
    <dl className="grid grid-cols-2 gap-x-6 gap-y-1 text-sm sm:grid-cols-3">
      {steps.map(([step, ms]) => (
        <div key={step} className="flex justify-between gap-2">
          <dt className="text-slate-500">{STEP_LABEL[step] ?? step}</dt>
          <dd className="tabular-nums text-slate-900">{ms.toFixed(1)} ms</dd>
        </div>
      ))}
      {"total" in timings && (
        <div className="flex justify-between gap-2 font-semibold">
          <dt>Total</dt>
          <dd className="tabular-nums">{timings.total.toFixed(1)} ms</dd>
        </div>
      )}
    </dl>
  );
}

/** Message d'erreur lisible, avec une explication pour les cas connus. */
export function ErrorBox({ error }: { error: unknown }) {
  const apiError = error instanceof ApiError ? error : null;
  const hint =
    apiError?.status === 501
      ? "Cette étape du pipeline n'est pas encore codée côté Python."
      : apiError?.status === 0
        ? "Lancez l'API (make api ou make up) puis réessayez."
        : null;
  return (
    <div role="alert" className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-800">
      <p className="font-medium">{apiError?.message ?? String(error)}</p>
      {hint && <p className="mt-1 text-red-700">{hint}</p>}
    </div>
  );
}
