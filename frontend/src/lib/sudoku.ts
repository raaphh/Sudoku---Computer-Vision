import type { Grid, SolveStatus } from "./api";

export const STATUS_LABEL: Record<SolveStatus, string> = {
  solved: "Résolue",
  invalid: "Grille invalide",
  unsolvable: "Sans solution",
  multiple_solutions: "Plusieurs solutions",
};

export const STATUS_HELP: Record<SolveStatus, string> = {
  solved: "La grille a une solution unique.",
  invalid: "Un même chiffre apparaît deux fois dans une ligne, une colonne ou un carré (cases en rouge).",
  unsolvable: "La grille est cohérente mais n'a aucune solution : un chiffre a sans doute été mal lu.",
  multiple_solutions: "Il manque des indices : une solution possible est affichée.",
};

/** Sous ce seuil, une case lue par le CNN est signalée comme incertaine. */
export const LOW_CONFIDENCE = 0.8;

export const emptyGrid = (): Grid => Array.from({ length: 9 }, () => Array(9).fill(0));

/** Grille <-> texte de 81 chiffres (0 = vide), pratique pour l'URL et l'export. */
export const gridToString = (grid: Grid) => grid.flat().join("");

export function gridFromString(text: string | null): Grid | null {
  if (!text || !/^[0-9]{81}$/.test(text)) return null;
  const digits = text.split("").map(Number);
  return Array.from({ length: 9 }, (_, r) => digits.slice(r * 9, r * 9 + 9));
}

/** Texte lisible : 9 lignes, « . » pour une case vide. */
export const gridToText = (grid: Grid) =>
  grid.map((row) => row.map((d) => (d ? String(d) : ".")).join(" ")).join("\n");

export function downloadText(filename: string, text: string) {
  const url = URL.createObjectURL(new Blob([text], { type: "text/plain" }));
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  URL.revokeObjectURL(url);
}

export const EXAMPLE = gridFromString(
  "530070000600195000098000060800060003400803001700020006060000280000419005000080079",
)!;
