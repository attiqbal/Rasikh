"use client";

import { use } from "react";
import { WatchView } from "@/components/watch-view";

// Exam-guide videos (how the digital SAT works, test-day skills) play under the Mock tab.
export default function MockWatch({ params }: { params: Promise<{ id: string; label: string }> }) {
  const { id, label } = use(params);
  return <WatchView id={id} label={label} area="mock" />;
}
