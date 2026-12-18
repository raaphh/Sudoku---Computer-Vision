"use client";

import { useRef, useState } from "react";

interface Props {
  onPick: (file: File) => void;
  disabled?: boolean;
}

const ACCEPT = "image/jpeg,image/png,image/webp,image/bmp";

/** Choix d'une image : glisser-déposer, sélection de fichier, ou appareil photo sur mobile. */
export function ImagePicker({ onPick, disabled }: Props) {
  const input = useRef<HTMLInputElement>(null);
  const camera = useRef<HTMLInputElement>(null);
  const [dragging, setDragging] = useState(false);

  const pick = (files: FileList | null) => {
    const file = files?.[0];
    if (file && file.type.startsWith("image/")) onPick(file);
  };

  return (
    <div
      onDragOver={(event) => {
        event.preventDefault();
        setDragging(true);
      }}
      onDragLeave={() => setDragging(false)}
      onDrop={(event) => {
        event.preventDefault();
        setDragging(false);
        if (!disabled) pick(event.dataTransfer.files);
      }}
      className={`flex flex-col items-center gap-3 rounded-lg border-2 border-dashed p-6 text-center transition ${
        dragging ? "border-indigo-500 bg-indigo-50" : "border-slate-300 bg-white"
      }`}
    >
      <p className="text-sm text-slate-600">Glissez une photo ou une capture d&apos;écran de Sudoku ici</p>
      <div className="flex flex-wrap justify-center gap-2">
        <button
          type="button"
          disabled={disabled}
          onClick={() => input.current?.click()}
          className="rounded-md bg-slate-900 px-4 py-2 text-sm font-medium text-white hover:bg-slate-700 disabled:opacity-50"
        >
          Choisir une image
        </button>
        <button
          type="button"
          disabled={disabled}
          onClick={() => camera.current?.click()}
          className="rounded-md border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50 sm:hidden"
        >
          Prendre une photo
        </button>
      </div>
      <input ref={input} type="file" accept={ACCEPT} hidden onChange={(e) => pick(e.target.files)} />
      <input ref={camera} type="file" accept="image/*" capture="environment" hidden onChange={(e) => pick(e.target.files)} />
      <p className="text-xs text-slate-400">jpg, png, webp ou bmp, 10 Mo maximum</p>
    </div>
  );
}
