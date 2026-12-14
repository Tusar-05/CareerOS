import React, { useMemo, useState } from 'react';
import type { GraphEdge, GraphNode, SkillEvidenceGraph, SkillStatus } from '../types/api';
import { StatusBadge } from './StatusBadge';
import { EvidenceGraph3D } from './three/EvidenceGraph3D';

const NODE_COLORS: Record<GraphNode['type'], string> = {
  student: '#6366f1',
  project: '#14b8a6',
  certificate: '#0ea5e9',
  experience: '#8b5cf6',
  skill: '#f59e0b',
  role: '#ec4899',
};

function skillFill(status?: SkillStatus | null): string {
  switch (status) {
    case 'ASSESSED':
      return '#10b981';
    case 'DEMONSTRATED':
      return '#14b8a6';
    case 'CERTIFIED':
      return '#0ea5e9';
    case 'SELF_REPORTED':
      return '#f59e0b';
    case 'UNVERIFIED':
      return '#f97316';
    case 'CONFIRMED_GAP':
      return '#f43f5e';
    case 'UNKNOWN':
    default:
      return '#64748b';
  }
}

export const EvidenceGraphCanvas: React.FC<{ graph: SkillEvidenceGraph }> = ({ graph }) => {
  const [viewMode, setViewMode] = useState<'3d' | '2d'>('3d');
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [showUnknowns, setShowUnknowns] = useState(true);

  const visibleNodes = useMemo(
    () =>
      graph.nodes.filter((n) => showUnknowns || !(n.type === 'skill' && n.status === 'UNKNOWN')),
    [graph.nodes, showUnknowns]
  );

  const visibleNodeIds = useMemo(() => new Set(visibleNodes.map((n) => n.id)), [visibleNodes]);
  const visibleEdges = useMemo(
    () => graph.edges.filter((e) => visibleNodeIds.has(e.source) && visibleNodeIds.has(e.target)),
    [graph.edges, visibleNodeIds]
  );

  const positions = useMemo(() => {
    const colMap: Record<GraphNode['type'], GraphNode[]> = {
      student: [],
      project: [],
      certificate: [],
      experience: [],
      skill: [],
      role: [],
    };
    visibleNodes.forEach((n) => colMap[n.type].push(n));

    const evidenceCol = [...colMap.project, ...colMap.certificate, ...colMap.experience];
    const cols: Array<{ x: number; items: GraphNode[] }> = [
      { x: 95, items: colMap.student },
      { x: 310, items: evidenceCol },
      { x: 575, items: colMap.skill },
      { x: 840, items: colMap.role },
    ];

    const maxItems = Math.max(1, ...cols.map((c) => c.items.length));
    const height = Math.max(440, maxItems * 48 + 60);
    const pos: Record<string, { x: number; y: number }> = {};

    cols.forEach(({ x, items }) => {
      const gap = height / Math.max(items.length + 1, 2);
      items.forEach((n, idx) => {
        pos[n.id] = { x, y: gap * (idx + 1) };
      });
    });

    return { pos, height };
  }, [visibleNodes]);

  const selectedNode = visibleNodes.find((n) => n.id === selectedId) || null;
  const connectedEdges: GraphEdge[] = selectedNode
    ? visibleEdges.filter((e) => e.source === selectedNode.id || e.target === selectedNode.id)
    : [];

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap gap-2 text-xs">
          <span className="px-2 py-1 rounded bg-indigo-500/15 text-indigo-400">Student</span>
          <span className="px-2 py-1 rounded bg-teal-500/15 text-teal-400">Project / Exp / Cert</span>
          <span className="px-2 py-1 rounded bg-emerald-500/15 text-emerald-400">Verified Skill</span>
          <span className="px-2 py-1 rounded bg-amber-500/15 text-amber-400">Self-Reported</span>
          <span className="px-2 py-1 rounded bg-slate-500/15 text-slate-400">UNKNOWN</span>
          <span className="px-2 py-1 rounded bg-rose-500/15 text-rose-400">CONFIRMED_GAP</span>
          <span className="px-2 py-1 rounded bg-pink-500/15 text-pink-400">Target Role</span>
        </div>

        <div className="flex items-center gap-3">
          <div className="inline-flex rounded-xl border border-slate-300 dark:border-slate-700 p-0.5 text-xs">
            <button
              type="button"
              onClick={() => setViewMode('3d')}
              className={`px-3 py-1 rounded-lg font-semibold ${
                viewMode === '3d' ? 'bg-indigo-600 text-white' : 'text-slate-500 hover:text-slate-200'
              }`}
            >
              3D Orbit
            </button>
            <button
              type="button"
              onClick={() => setViewMode('2d')}
              className={`px-3 py-1 rounded-lg font-semibold ${
                viewMode === '2d' ? 'bg-indigo-600 text-white' : 'text-slate-500 hover:text-slate-200'
              }`}
            >
              2D Schematic
            </button>
          </div>
          <label className="inline-flex items-center gap-2 text-xs font-medium cursor-pointer">
            <input
              type="checkbox"
              checked={showUnknowns}
              onChange={(e) => setShowUnknowns(e.target.checked)}
              className="rounded border-slate-400"
            />
            Show UNKNOWN
          </label>
        </div>
      </div>

      {viewMode === '3d' ? (
        <EvidenceGraph3D graph={graph} showUnknowns={showUnknowns} />
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
          <div className="lg:col-span-2 overflow-auto rounded-xl border border-slate-200 dark:border-slate-800 bg-white/80 dark:bg-slate-900/75 backdrop-blur-xl p-2">
            <svg
              viewBox={`0 0 960 ${positions.height}`}
              className="w-full min-w-[680px]"
              style={{ height: Math.min(640, positions.height) }}
            >
              {visibleEdges.map((edge) => {
                const s = positions.pos[edge.source];
                const t = positions.pos[edge.target];
                if (!s || !t) return null;
                const isHighlighted = selectedId === edge.source || selectedId === edge.target;
                return (
                  <g key={edge.id}>
                    <line
                      x1={s.x}
                      y1={s.y}
                      x2={t.x}
                      y2={t.y}
                      stroke={isHighlighted ? '#6366f1' : '#94a3b8'}
                      strokeOpacity={selectedId && !isHighlighted ? 0.15 : isHighlighted ? 0.95 : 0.35}
                      strokeWidth={isHighlighted ? 2.2 : 1.2}
                    />
                  </g>
                );
              })}

              {visibleNodes.map((node) => {
                const p = positions.pos[node.id];
                if (!p) return null;
                const fill = node.type === 'skill' ? skillFill(node.status) : NODE_COLORS[node.type];
                const isSelected = selectedId === node.id;
                return (
                  <g key={node.id} onClick={() => setSelectedId(node.id)} className="cursor-pointer">
                    <circle
                      cx={p.x}
                      cy={p.y}
                      r={isSelected ? 14 : 10}
                      fill={fill}
                      stroke={isSelected ? '#ffffff' : 'transparent'}
                      strokeWidth={2.5}
                    />
                    <text
                      x={p.x}
                      y={p.y + 22}
                      textAnchor="middle"
                      className="fill-slate-700 dark:fill-slate-200 text-[11px] font-medium"
                    >
                      {node.label.length > 22 ? `${node.label.slice(0, 20)}...` : node.label}
                    </text>
                  </g>
                );
              })}
            </svg>
          </div>

          <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white/80 dark:bg-slate-900/75 backdrop-blur-xl p-4 space-y-3">
            <h3 className="font-semibold text-sm">Node Inspector</h3>
            {!selectedNode ? (
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Click any node in the graph to inspect its evidence chain, status, and connections.
              </p>
            ) : (
              <div className="space-y-3 text-xs">
                <div>
                  <div className="text-slate-500 uppercase tracking-wider text-[10px]">{selectedNode.type}</div>
                  <div className="font-semibold text-sm mt-0.5">{selectedNode.label}</div>
                  {selectedNode.status && (
                    <div className="mt-1">
                      <StatusBadge status={selectedNode.status} />
                    </div>
                  )}
                </div>
                {Object.keys(selectedNode.metadata).length > 0 && (
                  <div className="rounded-lg bg-slate-100 dark:bg-slate-800/70 p-2.5 space-y-1">
                    {Object.entries(selectedNode.metadata).map(([k, v]) => (
                      <div key={k}>
                        <span className="font-semibold">{k}:</span>{' '}
                        <span className="text-slate-600 dark:text-slate-300">{String(v)}</span>
                      </div>
                    ))}
                  </div>
                )}
                <div>
                  <div className="font-semibold mb-1">Connections ({connectedEdges.length})</div>
                  <ul className="space-y-1 max-h-48 overflow-y-auto">
                    {connectedEdges.map((e) => (
                      <li key={e.id} className="text-slate-600 dark:text-slate-300">
                        <span className="font-mono text-[10px] px-1 py-0.5 rounded bg-slate-200 dark:bg-slate-800">
                          {e.label}
                        </span>{' '}
                        {e.source === selectedNode.id ? e.target : e.source}
                      </li>
                    ))}
                  </ul>
                </div>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
