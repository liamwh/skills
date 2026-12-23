// All relative times are measured from the snapshot, never from now: the report is history.
import { differenceInSeconds, format, isValid, parseISO } from 'date-fns';

function parse(value: string | null | undefined): Date | null {
  if (!value) return null;
  const date = parseISO(value);
  return isValid(date) ? date : null;
}

export function duration(seconds: number): string {
  const s = Math.max(0, Math.round(seconds));
  if (s < 60) return `${s}s`;
  const m = Math.floor(s / 60);
  if (m < 60) return `${m}m`;
  const h = Math.floor(m / 60);
  if (h < 48) return m % 60 ? `${h}h ${m % 60}m` : `${h}h`;
  return `${Math.floor(h / 24)}d`;
}

export function secondsBetween(from: string | null | undefined, to: string | null | undefined): number | null {
  const a = parse(from);
  const b = parse(to);
  return a && b ? differenceInSeconds(b, a) : null;
}

/** "3h 4m before" style age against the snapshot, or null when the time is missing or unreadable. */
export function age(value: string | null | undefined, snapshot: string): string | null {
  const seconds = secondsBetween(value, snapshot);
  if (seconds === null) return null;
  if (Math.abs(seconds) < 60) return 'at snapshot';
  return seconds > 0 ? `${duration(seconds)} ago` : `${duration(-seconds)} after snapshot`;
}

export function absolute(value: string | null | undefined): string | null {
  const date = parse(value);
  return date ? format(date, "d MMM yyyy, HH:mm 'UTC'xxx") : null;
}
