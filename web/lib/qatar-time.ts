// School times are Qatar times wherever the device is. Qatar has no summer time.

/** A school-local date and time (Qatar has no summer time) as an instant. */
export function qatarTime(date: string, time: string): Date {
  return new Date(`${date}T${time}:00+03:00`);
}

/** The date and time parts of an instant in Qatar, for date and time fields. */
export function qatarParts(iso: string): { date: string; time: string } {
  const local = new Date(new Date(iso).getTime() + 3 * 3_600_000).toISOString();
  return { date: local.slice(0, 10), time: local.slice(11, 16) };
}
