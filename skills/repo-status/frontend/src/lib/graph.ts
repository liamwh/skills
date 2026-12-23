// Lays merge waves out as columns so dependency edges read left to right. Deterministic, no layout engine.
import type { Dependency, Wave } from './schema/analysis';

export const NODE = { width: 200, height: 46, gapX: 56, gapY: 12 };

export interface Node { pr: number; x: number; y: number; column: number }
export interface Edge { from: Node; to: Node; dependency: Dependency }

export function layout(waves: Wave[], dependencies: Dependency[]) {
  const column = new Map<number, number>();
  [...waves].sort((a, b) => a.wave - b.wave).forEach((wave, index) => wave.prs.forEach((pr) => column.set(pr, index)));
  // Pull requests outside every wave sit one column after whatever they wait on.
  const loose = [...new Set(dependencies.flatMap((d) => [d.on, d.from]))].filter((pr) => !column.has(pr));
  for (let pass = 0; pass <= loose.length; pass++) {
    for (const pr of loose) {
      const depth = dependencies.filter((d) => d.from === pr).map((d) => (column.get(d.on) ?? -1) + 1);
      column.set(pr, Math.min(Math.max(0, ...depth), loose.length + waves.length));
    }
  }
  const counts = new Map<number, number>();
  const nodes: Node[] = [...column.entries()]
    .sort((a, b) => a[1] - b[1] || a[0] - b[0])
    .map(([pr, c]) => {
      const row = counts.get(c) ?? 0;
      counts.set(c, row + 1);
      return { pr, column: c, x: c * (NODE.width + NODE.gapX), y: row * (NODE.height + NODE.gapY) };
    });
  const byPr = new Map(nodes.map((n) => [n.pr, n]));
  const edges: Edge[] = dependencies.flatMap((dependency) => {
    const from = byPr.get(dependency.on);
    const to = byPr.get(dependency.from);
    return from && to ? [{ from, to, dependency }] : [];
  });
  return {
    nodes,
    edges,
    width: Math.max(0, ...nodes.map((n) => n.x + NODE.width)),
    height: Math.max(0, ...nodes.map((n) => n.y + NODE.height)),
  };
}
