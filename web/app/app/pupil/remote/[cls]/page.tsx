"use client";

import { use } from "react";
import { RemoteDay } from "@/components/remote-day";

export default function PupilRemote({ params }: { params: Promise<{ cls: string }> }) {
  return <RemoteDay cls={use(params).cls} />;
}
