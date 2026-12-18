"use client";

import type { Cell, Grid, RepairedCell } from "@/lib/api";
import { LOW_CONFIDENCE } from "@/lib/sudoku";

interface Props {
  /** Chiffres de départ (lus sur l'image ou saisis) : affichés en noir. */
  givens: Grid;
  /** Solution : les chiffres ajoutés sont affichés en couleur. */
  solution?: Grid | null;
  conflicts?: Cell[];
  /** Confiance du CNN par case : les cases peu sûres sont soulignées. */
  confidences?: number[][];
  repaired?: RepairedCell[];
  /** Mode saisie : chaque case est un champ. */
  onChange?: (row: number, col: number, value: number) => void;
}

export function SudokuBoard({ givens, solution, conflicts = [], confidences, repaired = [], onChange }: Props) {
  const conflict = new Set(conflicts.map(([r, c]) => `${r},${c}`));
  const fixed = new Map(repaired.map((cell) => [`${cell.row},${cell.col}`, cell]));

  return (
    <div
      className="grid aspect-square w-full max-w-md grid-cols-9 border-2 border-slate-900 bg-white"
      role="grid"
      aria-label="Grille de Sudoku"
    >
      {givens.map((row, r) =>
        row.map((given, c) => {
          const key = `${r},${c}`;
          const value = given || solution?.[r]?.[c] || 0;
          const isAdded = !given && value > 0;
          const isConflict = conflict.has(key);
          const repair = fixed.get(key);
          const isUnsure = !!given && !!confidences && confidences[r][c] < LOW_CONFIDENCE;

          const borders = [
            c % 3 === 2 && c < 8 ? "border-r-2 border-r-slate-900" : c < 8 ? "border-r border-r-slate-300" : "",
            r % 3 === 2 && r < 8 ? "border-b-2 border-b-slate-900" : r < 8 ? "border-b border-b-slate-300" : "",
          ].join(" ");
          const tone = isConflict
            ? "bg-red-100 text-red-700"
            : repair
              ? "bg-amber-100 text-slate-900"
              : isAdded
                ? "text-indigo-600"
                : "text-slate-900";
          const title = repair
            ? `Lu ${repair.old}, corrigé en ${repair.new}`
            : isUnsure
              ? `Lecture incertaine (${Math.round(confidences![r][c] * 100)} %)`
              : undefined;

          return (
            <div
              key={key}
              role="gridcell"
              title={title}
              className={`relative flex items-center justify-center text-[clamp(1rem,4vw,1.6rem)] ${borders} ${tone} ${
                given ? "font-semibold" : "font-normal"
              }`}
            >
              {onChange ? (
                <input
                  aria-label={`Ligne ${r + 1}, colonne ${c + 1}`}
                  inputMode="numeric"
                  maxLength={1}
                  value={given ? String(given) : ""}
                  placeholder={isAdded ? String(value) : ""}
                  onChange={(event) => {
                    const digit = event.target.value.replace(/[^1-9]/g, "").slice(-1);
                    onChange(r, c, digit ? Number(digit) : 0);
                  }}
                  className={`h-full w-full bg-transparent text-center outline-none focus:bg-indigo-50 ${
                    isAdded ? "placeholder:text-indigo-600" : ""
                  }`}
                />
              ) : (
                value > 0 && <span>{value}</span>
              )}
              {isUnsure && !repair && (
                <span className="absolute inset-x-2 bottom-1 h-0.5 rounded bg-amber-500" aria-hidden />
              )}
            </div>
          );
        }),
      )}
    </div>
  );
}
