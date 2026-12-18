"use client";

import { useCallback, useRef, useState } from "react";

/** Fichier image choisi + son URL d'aperçu (l'ancienne est libérée quand on en change). */
export function useImageFile() {
  const [state, setState] = useState<{ file: File | null; preview: string | null }>({ file: null, preview: null });
  const current = useRef<string | null>(null);

  const setFile = useCallback((file: File) => {
    if (current.current) URL.revokeObjectURL(current.current);
    const preview = URL.createObjectURL(file);
    current.current = preview;
    setState({ file, preview });
  }, []);

  // Pas de libération au démontage : Next garde la page en mémoire quand on navigue
  // (<Activity>), et l'aperçu doit encore s'afficher quand on revient dessus.
  return { file: state.file, preview: state.preview, setFile };
}
