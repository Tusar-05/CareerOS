import React, { useEffect, useMemo, useRef, useState } from 'react';
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import type { GraphEdge, GraphNode, SkillEvidenceGraph, SkillStatus } from '../../types/api';
import { StatusBadge } from '../StatusBadge';
import { isWebGLAvailable } from './webgl';

function nodeColor(node: GraphNode): number {
  if (node.type === 'student') return 0x6366f1;
  if (node.type === 'project') return 0x14b8a6;
  if (node.type === 'certificate') return 0x0ea5e9;
  if (node.type === 'experience') return 0x8b5cf6;
  if (node.type === 'role') return 0xec4899;
  const st: SkillStatus | null | undefined = node.status;
  switch (st) {
    case 'ASSESSED':
      return 0x10b981;
    case 'DEMONSTRATED':
      return 0x14b8a6;
    case 'CERTIFIED':
      return 0x0ea5e9;
    case 'SELF_REPORTED':
      return 0xf59e0b;
    case 'UNVERIFIED':
      return 0xf97316;
    case 'CONFIRMED_GAP':
      return 0xf43f5e;
    default:
      return 0x64748b;
  }
}

export const EvidenceGraph3D: React.FC<{
  graph: SkillEvidenceGraph;
  showUnknowns: boolean;
}> = ({ graph, showUnknowns }) => {
  const mountRef = useRef<HTMLDivElement | null>(null);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [autoRotate, setAutoRotate] = useState(true);
  const [webgl] = useState(() => isWebGLAvailable());
  const controlsRef = useRef<OrbitControls | null>(null);
  const cameraRef = useRef<THREE.PerspectiveCamera | null>(null);

  const visibleNodes = useMemo(
    () => graph.nodes.filter((n) => showUnknowns || !(n.type === 'skill' && n.status === 'UNKNOWN')),
    [graph.nodes, showUnknowns]
  );
  const visibleNodeIds = useMemo(() => new Set(visibleNodes.map((n) => n.id)), [visibleNodes]);
  const visibleEdges = useMemo(
    () => graph.edges.filter((e) => visibleNodeIds.has(e.source) && visibleNodeIds.has(e.target)),
    [graph.edges, visibleNodeIds]
  );

  // Compute 3D cylindrical constellation positions by layer
  const nodePositions = useMemo(() => {
    const pos: Record<string, THREE.Vector3> = {};
    const evidence = visibleNodes.filter(
      (n) => n.type === 'project' || n.type === 'certificate' || n.type === 'experience'
    );
    const skills = visibleNodes.filter((n) => n.type === 'skill');
    const roles = visibleNodes.filter((n) => n.type === 'role');

    visibleNodes
      .filter((n) => n.type === 'student')
      .forEach((n) => {
        pos[n.id] = new THREE.Vector3(0, 2.2, 0);
      });

    evidence.forEach((n, i) => {
      const angle = (i / Math.max(evidence.length, 1)) * Math.PI * 2;
      pos[n.id] = new THREE.Vector3(Math.cos(angle) * 2.8, 0.9, Math.sin(angle) * 2.8);
    });

    skills.forEach((n, i) => {
      const angle = (i / Math.max(skills.length, 1)) * Math.PI * 2;
      const ring = 4.6 + (i % 2) * 1.1;
      const y = -0.8 + ((i % 3) - 1) * 0.7;
      pos[n.id] = new THREE.Vector3(Math.cos(angle) * ring, y, Math.sin(angle) * ring);
    });

    roles.forEach((n, i) => {
      const angle = (i / Math.max(roles.length, 1)) * Math.PI * 2 + 0.4;
      pos[n.id] = new THREE.Vector3(Math.cos(angle) * 7.2, -2.5, Math.sin(angle) * 7.2);
    });

    return pos;
  }, [visibleNodes]);

  useEffect(() => {
    const container = mountRef.current;
    if (!container || !webgl) return;

    const width = container.clientWidth || 640;
    const height = 470;

    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(48, width / height, 0.1, 150);
    camera.position.set(0, 5.5, 13.5);
    cameraRef.current = camera;

    const renderer = new THREE.WebGLRenderer({ alpha: true, antialias: true });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.setSize(width, height);
    container.innerHTML = '';
    container.appendChild(renderer.domElement);

    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.autoRotate = autoRotate;
    controls.autoRotateSpeed = 0.7;
    controlsRef.current = controls;

    scene.add(new THREE.AmbientLight(0xffffff, 0.8));
    const pLight = new THREE.PointLight(0x818cf8, 2.4, 50);
    pLight.position.set(8, 10, 8);
    scene.add(pLight);

    // Subtle ground reference grid
    const grid = new THREE.GridHelper(18, 18, 0x4f46e5, 0x334155);
    grid.position.y = -3.4;
    (grid.material as THREE.Material).transparent = true;
    (grid.material as THREE.Material).opacity = 0.25;
    scene.add(grid);

    const meshes: THREE.Mesh[] = [];
    const labelSprites: THREE.Sprite[] = [];

    visibleNodes.forEach((node) => {
      const p = nodePositions[node.id];
      if (!p) return;
      const col = nodeColor(node);
      const isSelected = selectedId === node.id;

      let geo: THREE.BufferGeometry;
      if (node.type === 'student') geo = new THREE.IcosahedronGeometry(0.55, 1);
      else if (node.type === 'role') geo = new THREE.OctahedronGeometry(0.48, 0);
      else if (node.type === 'project' || node.type === 'experience' || node.type === 'certificate')
        geo = new THREE.BoxGeometry(0.5, 0.5, 0.5);
      else geo = new THREE.SphereGeometry(0.32, 18, 18);

      const mat = new THREE.MeshStandardMaterial({
        color: col,
        emissive: col,
        emissiveIntensity: isSelected ? 0.85 : 0.3,
        roughness: 0.25,
        metalness: 0.3,
      });
      const mesh = new THREE.Mesh(geo, mat);
      mesh.position.copy(p);
      if (isSelected) mesh.scale.setScalar(1.35);
      mesh.userData = { nodeId: node.id };
      scene.add(mesh);
      meshes.push(mesh);

      // Crisp canvas sprite label
      const canvas = document.createElement('canvas');
      canvas.width = 256;
      canvas.height = 64;
      const ctx = canvas.getContext('2d');
      if (ctx) {
        ctx.font = '600 22px Inter, system-ui, sans-serif';
        ctx.textAlign = 'center';
        ctx.fillStyle = isSelected ? '#ffffff' : '#e2e8f0';
        const txt = node.label.length > 20 ? `${node.label.slice(0, 18)}...` : node.label;
        ctx.fillText(txt, 128, 38);
      }
      const tex = new THREE.CanvasTexture(canvas);
      const spriteMat = new THREE.SpriteMaterial({ map: tex, transparent: true, opacity: isSelected ? 1 : 0.82 });
      const sprite = new THREE.Sprite(spriteMat);
      sprite.position.set(p.x, p.y + 0.62, p.z);
      sprite.scale.set(2.4, 0.6, 1);
      scene.add(sprite);
      labelSprites.push(sprite);
    });

    // 3D Edges
    const edgeObjects: THREE.Line[] = [];
    visibleEdges.forEach((e) => {
      const s = nodePositions[e.source];
      const t = nodePositions[e.target];
      if (!s || !t) return;
      const highlighted = selectedId === e.source || selectedId === e.target;
      const lineGeo = new THREE.BufferGeometry().setFromPoints([s, t]);
      const lineMat = new THREE.LineBasicMaterial({
        color: highlighted ? 0x818cf8 : 0x64748b,
        transparent: true,
        opacity: selectedId && !highlighted ? 0.1 : highlighted ? 0.95 : 0.35,
      });
      const line = new THREE.Line(lineGeo, lineMat);
      scene.add(line);
      edgeObjects.push(line);
    });

    const raycaster = new THREE.Raycaster();
    const pointer = new THREE.Vector2();
    let downPos = { x: 0, y: 0 };

    const onDown = (ev: PointerEvent) => {
      downPos = { x: ev.clientX, y: ev.clientY };
    };
    const onUp = (ev: PointerEvent) => {
      const dist = Math.hypot(ev.clientX - downPos.x, ev.clientY - downPos.y);
      if (dist > 6) return; // Ignore orbit drags
      const rect = renderer.domElement.getBoundingClientRect();
      pointer.x = ((ev.clientX - rect.left) / Math.max(rect.width, 1)) * 2 - 1;
      pointer.y = -((ev.clientY - rect.top) / Math.max(rect.height, 1)) * 2 + 1;
      raycaster.setFromCamera(pointer, camera);
      const hits = raycaster.intersectObjects(meshes);
      if (hits.length > 0) {
        setSelectedId(hits[0].object.userData.nodeId as string);
      }
    };
    renderer.domElement.addEventListener('pointerdown', onDown);
    renderer.domElement.addEventListener('pointerup', onUp);

    const onResize = () => {
      const w = container.clientWidth || 640;
      camera.aspect = w / height;
      camera.updateProjectionMatrix();
      renderer.setSize(w, height);
    };
    window.addEventListener('resize', onResize);

    let raf = 0;
    const animate = () => {
      raf = requestAnimationFrame(animate);
      controls.update();
      renderer.render(scene, camera);
    };
    animate();

    return () => {
      cancelAnimationFrame(raf);
      window.removeEventListener('resize', onResize);
      renderer.domElement.removeEventListener('pointerdown', onDown);
      renderer.domElement.removeEventListener('pointerup', onUp);
      controls.dispose();
      meshes.forEach((m) => {
        m.geometry.dispose();
        (m.material as THREE.Material).dispose();
      });
      labelSprites.forEach((sp) => {
        (sp.material as THREE.SpriteMaterial).map?.dispose();
        sp.material.dispose();
      });
      edgeObjects.forEach((l) => {
        l.geometry.dispose();
        (l.material as THREE.Material).dispose();
      });
      renderer.dispose();
    };
  }, [visibleNodes, visibleEdges, nodePositions, selectedId, autoRotate, webgl]);

  const selectedNode = visibleNodes.find((n) => n.id === selectedId) || null;
  const connectedEdges: GraphEdge[] = selectedNode
    ? visibleEdges.filter((e) => e.source === selectedNode.id || e.target === selectedNode.id)
    : [];

  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
      <div className="lg:col-span-2 rounded-2xl border border-slate-200 dark:border-slate-800 bg-slate-950/85 p-3 space-y-2 shadow-xl">
        <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-slate-300 px-1">
          <span>3D Interactive Constellation (drag to orbit, scroll to zoom, click node)</span>
          <div className="flex gap-2">
            <button
              type="button"
              onClick={() => setAutoRotate((v) => !v)}
              className="px-2.5 py-1 rounded-lg border border-slate-700 hover:border-indigo-400"
            >
              {autoRotate ? 'Pause Orbit' : 'Auto-Orbit'}
            </button>
            <button
              type="button"
              onClick={() => {
                if (cameraRef.current && controlsRef.current) {
                  cameraRef.current.position.set(0, 5.5, 13.5);
                  controlsRef.current.target.set(0, 0, 0);
                  controlsRef.current.update();
                }
              }}
              className="px-2.5 py-1 rounded-lg border border-slate-700 hover:border-indigo-400"
            >
              Reset View
            </button>
          </div>
        </div>

        {webgl ? (
          <div ref={mountRef} className="w-full h-[470px] rounded-xl overflow-hidden" />
        ) : (
          <div className="w-full h-[470px] rounded-xl border border-dashed border-slate-700 flex items-center justify-center text-xs text-slate-400">
            WebGL unavailable in this headless environment ({visibleNodes.length} nodes).
          </div>
        )}
      </div>

      <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white/80 dark:bg-slate-900/75 backdrop-blur-xl p-4 space-y-3 shadow-xl">
        <h3 className="font-semibold text-sm">3D Node Inspector</h3>
        {!selectedNode ? (
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Click any 3D node (Student, Project, Certificate, Experience, Skill, or Role) to highlight its connections.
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
              <ul className="space-y-1 max-h-56 overflow-y-auto">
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
  );
};
