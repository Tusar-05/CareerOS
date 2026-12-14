import React, { useEffect, useRef, useState } from 'react';
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import type { ExtractedSkill, SkillStatus } from '../../types/api';
import { StatusBadge } from '../StatusBadge';
import { isWebGLAvailable } from './webgl';

function statusColor(status: SkillStatus): number {
  switch (status) {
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

export const CareerTwin3DOrb: React.FC<{
  studentId: string;
  skills: ExtractedSkill[];
  compatibility?: number;
}> = ({ studentId, skills, compatibility }) => {
  const mountRef = useRef<HTMLDivElement | null>(null);
  const [hovered, setHovered] = useState<ExtractedSkill | null>(null);
  const [webgl] = useState(() => isWebGLAvailable());

  useEffect(() => {
    const container = mountRef.current;
    if (!container || !webgl) return;

    const width = container.clientWidth || 380;
    const height = 270;

    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(45, width / height, 0.1, 100);
    camera.position.set(0, 2.4, 8.2);

    const renderer = new THREE.WebGLRenderer({ alpha: true, antialias: true });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.setSize(width, height);
    container.innerHTML = '';
    container.appendChild(renderer.domElement);

    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.enablePan = false;
    controls.autoRotate = true;
    controls.autoRotateSpeed = 1.2;

    scene.add(new THREE.AmbientLight(0xffffff, 0.75));
    const keyLight = new THREE.PointLight(0x818cf8, 2.2, 30);
    keyLight.position.set(5, 6, 6);
    scene.add(keyLight);
    const rimLight = new THREE.PointLight(0x2dd4bf, 1.8, 30);
    rimLight.position.set(-5, -4, -4);
    scene.add(rimLight);

    // Central Career Twin Core
    const coreGeo = new THREE.IcosahedronGeometry(1.15, 2);
    const coreMat = new THREE.MeshStandardMaterial({
      color: 0x4f46e5,
      emissive: 0x312e81,
      emissiveIntensity: 0.6,
      roughness: 0.25,
      metalness: 0.6,
      wireframe: true,
    });
    const core = new THREE.Mesh(coreGeo, coreMat);
    scene.add(core);

    const innerGeo = new THREE.SphereGeometry(0.72, 24, 24);
    const innerMat = new THREE.MeshStandardMaterial({
      color: 0x6366f1,
      emissive: 0x4338ca,
      emissiveIntensity: 0.5,
      roughness: 0.2,
      metalness: 0.3,
    });
    const innerSphere = new THREE.Mesh(innerGeo, innerMat);
    scene.add(innerSphere);

    // Orbit rings
    const ringGeo = new THREE.TorusGeometry(2.6, 0.015, 12, 72);
    const ringMat = new THREE.MeshBasicMaterial({ color: 0x6366f1, transparent: true, opacity: 0.35 });
    const ring1 = new THREE.Mesh(ringGeo, ringMat);
    ring1.rotation.x = Math.PI / 2.3;
    scene.add(ring1);

    const ring2 = new THREE.Mesh(ringGeo, ringMat);
    ring2.rotation.x = -Math.PI / 3;
    ring2.rotation.y = Math.PI / 5;
    scene.add(ring2);

    // Skill satellite nodes
    const satellites: Array<{ mesh: THREE.Mesh; skill: ExtractedSkill; angle: number; radius: number; tilt: number; speed: number }> = [];
    const displaySkills = skills.slice(0, 18);
    displaySkills.forEach((sk, idx) => {
      const isGap = sk.evidence_status === 'CONFIRMED_GAP';
      const geo = isGap ? new THREE.OctahedronGeometry(0.22, 0) : new THREE.SphereGeometry(0.2, 16, 16);
      const col = statusColor(sk.evidence_status);
      const mat = new THREE.MeshStandardMaterial({
        color: col,
        emissive: col,
        emissiveIntensity: 0.35,
        roughness: 0.3,
        metalness: 0.2,
      });
      const mesh = new THREE.Mesh(geo, mat);
      const radius = 2.3 + (idx % 3) * 0.55;
      const angle = (idx / Math.max(displaySkills.length, 1)) * Math.PI * 2;
      const tilt = idx % 2 === 0 ? 0.45 : -0.45;
      mesh.userData = { skill: sk };
      scene.add(mesh);
      satellites.push({
        mesh,
        skill: sk,
        angle,
        radius,
        tilt,
        speed: 0.004 + (idx % 4) * 0.001,
      });
    });

    const raycaster = new THREE.Raycaster();
    const pointer = new THREE.Vector2();
    const onPointerMove = (ev: PointerEvent) => {
      const rect = renderer.domElement.getBoundingClientRect();
      pointer.x = ((ev.clientX - rect.left) / Math.max(rect.width, 1)) * 2 - 1;
      pointer.y = -((ev.clientY - rect.top) / Math.max(rect.height, 1)) * 2 + 1;
      raycaster.setFromCamera(pointer, camera);
      const hits = raycaster.intersectObjects(satellites.map((s) => s.mesh));
      if (hits.length > 0) {
        const hitSkill = hits[0].object.userData.skill as ExtractedSkill;
        setHovered(hitSkill);
        renderer.domElement.style.cursor = 'pointer';
      } else {
        renderer.domElement.style.cursor = 'grab';
      }
    };
    renderer.domElement.addEventListener('pointermove', onPointerMove);

    const onResize = () => {
      const w = container.clientWidth || 380;
      camera.aspect = w / height;
      camera.updateProjectionMatrix();
      renderer.setSize(w, height);
    };
    window.addEventListener('resize', onResize);

    let raf = 0;
    const animate = () => {
      raf = requestAnimationFrame(animate);
      core.rotation.y += 0.004;
      core.rotation.x += 0.002;
      satellites.forEach((sat) => {
        sat.angle += sat.speed;
        const x = Math.cos(sat.angle) * sat.radius;
        const z = Math.sin(sat.angle) * sat.radius;
        sat.mesh.position.set(x, Math.sin(sat.angle) * sat.radius * Math.sin(sat.tilt), z);
      });
      controls.update();
      renderer.render(scene, camera);
    };
    animate();

    return () => {
      cancelAnimationFrame(raf);
      window.removeEventListener('resize', onResize);
      renderer.domElement.removeEventListener('pointermove', onPointerMove);
      controls.dispose();
      coreGeo.dispose();
      coreMat.dispose();
      innerGeo.dispose();
      innerMat.dispose();
      ringGeo.dispose();
      ringMat.dispose();
      satellites.forEach((s) => {
        s.mesh.geometry.dispose();
        (s.mesh.material as THREE.Material).dispose();
      });
      renderer.dispose();
    };
  }, [skills, webgl]);

  return (
    <div className="rounded-2xl border border-indigo-500/30 bg-white/75 dark:bg-slate-900/70 backdrop-blur-xl p-4 shadow-xl">
      <div className="flex items-center justify-between gap-2 mb-2">
        <div>
          <h3 className="font-bold text-sm">3D Career Twin Hologram — {studentId}</h3>
          <p className="text-[11px] text-slate-500 dark:text-slate-400">
            Drag to orbit · Scroll to zoom · Hover any orbiting skill node
          </p>
        </div>
        {typeof compatibility === 'number' && (
          <span className="px-2.5 py-1 rounded-full text-xs font-bold bg-indigo-500/15 text-indigo-500 border border-indigo-500/30">
            Top Fit {compatibility.toFixed(1)}%
          </span>
        )}
      </div>

      {webgl ? (
        <div ref={mountRef} className="w-full h-[270px] rounded-xl overflow-hidden bg-slate-950/20" />
      ) : (
        <div className="w-full h-[180px] rounded-xl border border-dashed border-slate-700 flex items-center justify-center text-xs text-slate-500">
          3D Career Twin Orb ({skills.length} skills tracked)
        </div>
      )}

      <div className="mt-2 min-h-[26px] flex items-center justify-between text-xs">
        {hovered ? (
          <div className="flex items-center gap-2">
            <span className="font-semibold">{hovered.canonical_skill}</span>
            <StatusBadge status={hovered.evidence_status} />
            <span className="text-slate-500 truncate max-w-[260px]">{hovered.evidence_description}</span>
          </div>
        ) : (
          <span className="text-slate-500">
            Showing {Math.min(skills.length, 18)} of {skills.length} extracted skill nodes in 3D orbit.
          </span>
        )}
      </div>
    </div>
  );
};
