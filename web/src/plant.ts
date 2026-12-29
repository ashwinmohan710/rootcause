export type Sensor = { equipment: string; name: string; unit: string };
export type Metric = { fault: number; right: number; found_runs: number; median_minutes: number | null };
export type Plant = {
  equipment: Record<string, string>;
  sensors: Sensor[];
  faults: { fault: number; name: string }[];
  shifts: number;
  metrics: { faults: Metric[]; overall: number; false_alarm: number; test_runs_per_fault: number };
};
export type Check = { sample: number; call: number; top: { fault: number; name: string; p: number }[] };
export type Shift = { shift: number; minutes_per_sample: number; checks: Check[]; z: number[][]; latest: number[][] };
export type Why = {
  call: number;
  name: string;
  check: string;
  confidence: number;
  blame: Record<string, number>;
  evidence: { sensor: number; share: number; z: number; swing: number }[];
};
export type Answer = { fault: number; name: string; covered: boolean; onset_sample: number | null };

export function clock(sample: number): string {
  const minutes = sample * 3;
  return `${String(Math.floor(minutes / 60)).padStart(2, "0")}:${String(minutes % 60).padStart(2, "0")}`;
}

/** Where to open a shift: a little after the first alarm that holds, or the end if none does. */
export function openingIndex(checks: Check[]): number {
  const held = checks.findIndex((c, i) => i >= 2 && c.call !== 0 && checks[i - 1].call === c.call && checks[i - 2].call === c.call);
  return held === -1 ? checks.length - 1 : Math.min(held + 24, checks.length - 1);
}

/** The model's verdict for a whole shift: its most common call over the last two and a half days of checks. */
export function verdict(checks: Check[]): number {
  const counts = new Map<number, number>();
  for (const { call } of checks.slice(-150)) counts.set(call, (counts.get(call) ?? 0) + 1);
  return [...counts.entries()].sort((a, b) => b[1] - a[1])[0]?.[0] ?? 0;
}
