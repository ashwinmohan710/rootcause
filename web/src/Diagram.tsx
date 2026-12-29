import type { ReactNode } from "react";

type Props = { blame: Record<string, number>; selected: string | null; onPick: (key: string) => void };

const PIPES = [
  "M128 92 H236 V190 H262",
  "M128 170 H262",
  "M128 248 H236 V200 H262",
  "M352 150 H430",
  "M490 150 H548",
  "M588 108 V54 H512",
  "M462 54 H308 V118",
  "M630 108 H726",
  "M778 108 H876",
  "M590 262 V298 H722 V314",
  "M128 456 H700",
  "M756 316 V280 H380 V56",
  "M780 456 H876",
];

export function Diagram({ blame, selected, onPick }: Props) {
  const worst = Object.entries(blame).sort((a, b) => b[1] - a[1])[0];
  const part = (key: string, label: string, x: number, y: number, shape: ReactNode) => {
    const share = blame[key] ?? 0;
    const heat = Math.min(share * 2.4, 1);
    const classes = ["part", selected === key && "selected", worst?.[0] === key && share > 0.15 && "worst"].filter(Boolean).join(" ");
    return (
      <g className={classes} onClick={() => onPick(key)} role="button" aria-label={label} tabIndex={0} onKeyDown={(e) => e.key === "Enter" && onPick(key)}>
        <g className="shell" style={{ fill: `color-mix(in srgb, #e4572e ${Math.round(heat * 100)}%, #fffdf7)` }}>{shape}</g>
        <text x={x} y={y}>{label}</text>
        {share >= 0.05 && <text className="share" x={x} y={y + 15}>{Math.round(share * 100)}%</text>}
      </g>
    );
  };
  return (
    <svg viewBox="0 0 960 500" className="diagram" aria-label="Plant diagram">
      <defs>
        <marker id="tip" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto">
          <path d="M0 0L10 5L0 10z" className="tip" />
        </marker>
      </defs>
      {PIPES.map((d) => <path key={d} d={d} className="pipe" markerEnd="url(#tip)" />)}
      {part("feed_a", "A feed", 70, 88, <rect x="14" y="68" width="112" height="46" rx="4" />)}
      {part("feed_d", "D feed", 70, 166, <rect x="14" y="146" width="112" height="46" rx="4" />)}
      {part("feed_e", "E feed", 70, 244, <rect x="14" y="224" width="112" height="46" rx="4" />)}
      {part("feed_c", "A and C feed", 70, 452, <rect x="14" y="432" width="112" height="46" rx="4" />)}
      {part("reactor", "Reactor", 308, 172, <rect x="264" y="120" width="88" height="200" rx="40" />)}
      <path className="coil" d="M372 232 H280 L332 248 L280 264 L332 280 L280 296 H372" />
      <text className="note" x="268" y="342">cooling water</text>
      {part("condenser", "Condenser", 460, 196, <circle cx="460" cy="150" r="30" />)}
      <path className="coil" d="M442 162 L452 138 L460 162 L468 138 L478 162" />
      {part("separator", "Separator", 590, 182, <rect x="550" y="110" width="80" height="150" rx="32" />)}
      {part("compressor", "Compressor", 488, 30, <circle cx="488" cy="54" r="24" />)}
      {part("purge", "Purge", 752, 80, <path d="M728 92 L752 108 L728 124 Z M776 92 L752 108 L776 124 Z" />)}
      <text className="note" x="884" y="112">to purge</text>
      {part("stripper", "Stripper", 740, 372, <rect x="702" y="314" width="76" height="164" rx="24" />)}
      <text className="note" x="786" y="340">steam heated</text>
      {part("product", "Product", 918, 452, <rect x="878" y="432" width="78" height="46" rx="4" />)}
    </svg>
  );
}
