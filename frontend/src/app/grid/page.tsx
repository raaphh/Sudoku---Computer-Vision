import type { Metadata } from "next";
import { Suspense } from "react";

import { GridView } from "@/components/views/GridView";

export const metadata: Metadata = { title: "Grille" };

export default function GridPage() {
  // GridView lit l'URL (?g=…) : Suspense est requis autour de useSearchParams.
  return (
    <Suspense>
      <GridView />
    </Suspense>
  );
}
