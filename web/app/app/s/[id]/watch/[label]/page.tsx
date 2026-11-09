"use client";

import { use } from "react";
import { WatchView } from "@/components/watch-view";

export default function Watch({ params }: { params: Promise<{ id: string; label: string }> }) {
  const { id, label } = use(params);
  return <WatchView id={id} label={label} area="learn" />;
}
