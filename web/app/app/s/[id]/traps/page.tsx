"use client";

import { use, useEffect, useState } from "react";
import { ApiError, get, type MyTraps } from "@/lib/api";
import { Bar } from "@/components/progress";
import { Card, ErrorNote } from "@/components/ui";

// "Traps that catch me": counts from the student's own practice answers. A study aid, not a score.
export default function MyTrapsPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const [data, setData] = useState<MyTraps | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    get<MyTraps>(`/students/${id}/traps`)
      .then(setData)
      .catch((e) => setError(e instanceof ApiError ? e.message : "Could not load your traps."));
  }, [id]);

  if (error) return <ErrorNote message={error} />;
  if (!data) return <p>Loading…</p>;
  const caught = data.traps.filter((t) => t.caught > 0);
  const top = data.traps.filter((t) => data.top.includes(t.code));
  return (
    <div className="flex flex-col gap-5">
      <h1 className="font-display text-3xl font-bold">Traps that catch me</h1>
      <Card className="flex flex-col gap-3 border-primary">
        <h2 className="font-display text-xl font-bold">Spot the trap</h2>
        <p className="text-sm text-muted-foreground">
          Answer a question, then name the trap behind each wrong choice. Quick rounds, great on a phone.
        </p>
        <a href={`/app/s/${id}/spot`} className="inline-flex min-h-11 items-center justify-center rounded-md bg-primary px-5 font-semibold text-primary-foreground">
          Play a round
        </a>
      </Card>
      {top.length > 0 && (
        <Card className="flex flex-col gap-2">
          <h2 className="font-display text-xl font-bold">Your top traps</h2>
          <p className="text-sm text-muted-foreground">These caught you at least {data.min_caught} times. Learn the check for each one.</p>
          <ul className="flex flex-col gap-2">
            {top.map((t) => (
              <li key={t.code}>
                <TrapLink row={t} />
              </li>
            ))}
          </ul>
        </Card>
      )}
      <Card className="flex flex-col gap-3">
        <h2 className="font-display text-xl font-bold">All traps you have met</h2>
        {caught.length === 0 ? (
          <p className="text-sm text-muted-foreground">
            No trap has caught you yet in Reading and Writing practice. Keep practising and this fills in.
          </p>
        ) : (
          <ul className="flex flex-col gap-4">
            {caught.map((t) => (
              <li key={t.code} className="flex flex-col gap-1">
                <div className="flex justify-between gap-2 text-sm">
                  <TrapLink row={t} />
                  <span className="shrink-0 tabular-nums">caught {t.caught} of {t.offered}</span>
                </div>
                <Bar value={t.caught} max={Math.max(t.offered, 1)} label={`${t.name ?? t.code} caught you`} />
                {t.spot_asked > 0 && (
                  <p className="text-xs text-muted-foreground">Spotted {t.spot_named} of {t.spot_asked} times in Spot the trap</p>
                )}
              </li>
            ))}
          </ul>
        )}
        <p className="text-xs text-muted-foreground">
          Counts come from your Reading and Writing practice answers. Math traps are added once Math questions are tagged.
        </p>
      </Card>
      <a href="/app/traps" className="font-semibold text-primary underline">Browse the trap library</a>
    </div>
  );
}

function TrapLink({ row }: { row: MyTraps["traps"][number] }) {
  if (!row.has_page) return <span className="font-semibold">Trap page coming soon</span>;
  return (
    <a href={`/app/traps/${row.code}`} className="font-semibold text-primary underline">
      {row.name}
    </a>
  );
}
