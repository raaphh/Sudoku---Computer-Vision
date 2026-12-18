import type { Metadata } from "next";

import { CompareView } from "@/components/views/CompareView";

export const metadata: Metadata = { title: "Comparer" };

export default function ComparePage() {
  return <CompareView />;
}
