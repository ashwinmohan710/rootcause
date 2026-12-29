/** One sensor's history up to now, in standard deviations from normal. The shaded band is normal. */
export function Trace({ values, upTo }: { values: number[]; upTo: number }) {
  const shown = values.slice(0, upTo + 1);
  const limit = Math.max(4, ...shown.map(Math.abs));
  const y = (z: number) => 20 - (z / limit) * 19;
  const points = shown.map((z, i) => `${((i / Math.max(values.length - 1, 1)) * 200).toFixed(1)},${y(z).toFixed(1)}`).join(" ");
  return (
    <svg viewBox="0 0 200 40" preserveAspectRatio="none" className="trace">
      <rect x="0" width="200" y={y(2)} height={y(-2) - y(2)} />
      <polyline points={points} />
    </svg>
  );
}
