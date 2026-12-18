"use client";

import { useState } from "react";

interface Props {
  src: string;
  /** Les 4 coins de chaque grille, en pixels de l'image d'origine. */
  grids: number[][][];
  alt: string;
}

/** Affiche l'image avec le contour de chaque grille détectée, numérotée. */
export function ImageWithGrids({ src, grids, alt }: Props) {
  const [size, setSize] = useState<{ w: number; h: number } | null>(null);

  return (
    <div className="relative w-full overflow-hidden rounded-lg border border-slate-200 bg-slate-100">
      {/* Image locale (blob:), pas besoin de next/image. */}
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img
        src={src}
        alt={alt}
        className="block h-auto w-full"
        onLoad={(event) => setSize({ w: event.currentTarget.naturalWidth, h: event.currentTarget.naturalHeight })}
      />
      {size && grids.length > 0 && (
        // viewBox = taille réelle de l'image : les coins renvoyés par l'API s'y placent tels quels.
        <svg className="absolute inset-0 h-full w-full" viewBox={`0 0 ${size.w} ${size.h}`} aria-hidden>
          {grids.map((corners, i) => {
            const stroke = Math.max(2, size.w / 250);
            const [x, y] = corners[0];
            return (
              <g key={i}>
                <polygon
                  points={corners.map((p) => p.join(",")).join(" ")}
                  fill="rgb(79 70 229 / 0.12)"
                  stroke="rgb(79 70 229)"
                  strokeWidth={stroke}
                  strokeLinejoin="round"
                />
                <circle cx={x} cy={y} r={stroke * 6} fill="rgb(79 70 229)" />
                <text
                  x={x}
                  y={y}
                  fill="white"
                  fontSize={stroke * 7}
                  fontWeight={700}
                  textAnchor="middle"
                  dominantBaseline="central"
                >
                  {i + 1}
                </text>
              </g>
            );
          })}
        </svg>
      )}
    </div>
  );
}
