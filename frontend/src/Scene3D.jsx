import { useEffect, useRef } from "react";
import * as THREE from "three";

/**
 * Subtle light architectural 3D scene in burnished brass & deep forest slate
 * (zero purple gradients). Respects reduced motion and Pause/Play control.
 */
export default function Scene3D({ paused = false }) {
  const containerRef = useRef(null);
  const pausedRef = useRef(paused);

  useEffect(() => {
    pausedRef.current = paused;
  }, [paused]);

  useEffect(() => {
    const container = containerRef.current;
    if (!container) return undefined;

    let renderer;
    try {
      renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    } catch {
      return undefined;
    }

    const prefersReduced =
      window.matchMedia?.("(prefers-reduced-motion: reduce)").matches ?? false;

    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(
      44,
      window.innerWidth / Math.max(window.innerHeight, 1),
      0.1,
      100
    );
    camera.position.set(0, 0.2, 13);

    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.setSize(window.innerWidth, window.innerHeight);
    renderer.setClearColor(0x000000, 0);
    container.appendChild(renderer.domElement);

    const geometries = [];
    const materials = [];

    // Subtle brass & forest-slate architectural gyroscope off to the top-right.
    const assembly = new THREE.Group();
    assembly.position.set(5.6, 1.4, -3.5);
    scene.add(assembly);

    const outerGeo = new THREE.TorusGeometry(2.8, 0.02, 12, 96);
    const outerMat = new THREE.MeshBasicMaterial({
      color: 0xa67c2e,
      transparent: true,
      opacity: 0.26,
    });
    const outerRing = new THREE.Mesh(outerGeo, outerMat);
    outerRing.rotation.x = Math.PI * 0.35;
    assembly.add(outerRing);
    geometries.push(outerGeo);
    materials.push(outerMat);

    const innerGeo = new THREE.TorusGeometry(2.15, 0.015, 12, 84);
    const innerMat = new THREE.MeshBasicMaterial({
      color: 0x142320,
      transparent: true,
      opacity: 0.16,
    });
    const innerRing = new THREE.Mesh(innerGeo, innerMat);
    innerRing.rotation.y = Math.PI * 0.3;
    innerRing.rotation.x = -Math.PI * 0.2;
    assembly.add(innerRing);
    geometries.push(innerGeo);
    materials.push(innerMat);

    const prismGeo = new THREE.OctahedronGeometry(1.15, 0);
    const prismWireGeo = new THREE.EdgesGeometry(prismGeo);
    const prismMat = new THREE.LineBasicMaterial({
      color: 0xa67c2e,
      transparent: true,
      opacity: 0.24,
    });
    const prism = new THREE.LineSegments(prismWireGeo, prismMat);
    assembly.add(prism);
    geometries.push(prismGeo, prismWireGeo);
    materials.push(prismMat);

    // Subtle floating document sheet outlines in stone/slate.
    const sheetGeo = new THREE.PlaneGeometry(1.5, 2.0);
    const sheetEdges = new THREE.EdgesGeometry(sheetGeo);
    const sheetMat = new THREE.LineBasicMaterial({
      color: 0x64746f,
      transparent: true,
      opacity: 0.16,
    });
    geometries.push(sheetGeo, sheetEdges);
    materials.push(sheetMat);

    const sheets = [];
    for (const [x, y, z, rx, ry] of [
      [-6.8, -2.1, -4.2, 0.2, 0.35],
      [7.4, -2.8, -5.0, -0.15, -0.4],
      [-5.2, 3.0, -6.5, 0.1, 0.25],
    ]) {
      const mesh = new THREE.LineSegments(sheetEdges, sheetMat);
      mesh.position.set(x, y, z);
      mesh.rotation.set(rx, ry, 0.08);
      scene.add(mesh);
      sheets.push({ mesh, baseY: y, baseRy: ry });
    }

    let targetX = 0;
    let targetY = 0;
    let curX = 0;
    let curY = 0;

    function onMove(e) {
      targetX = (e.clientX / Math.max(window.innerWidth, 1) - 0.5) * 1.4;
      targetY = (e.clientY / Math.max(window.innerHeight, 1) - 0.5) * 1.0;
    }

    function onResize() {
      camera.aspect = window.innerWidth / Math.max(window.innerHeight, 1);
      camera.updateProjectionMatrix();
      renderer.setSize(window.innerWidth, window.innerHeight);
    }

    window.addEventListener("pointermove", onMove, { passive: true });
    window.addEventListener("resize", onResize);

    renderer.render(scene, camera);

    let rafId = 0;
    const clock = new THREE.Clock();

    function animate() {
      rafId = window.requestAnimationFrame(animate);
      if (pausedRef.current || prefersReduced) return;

      const t = clock.getElapsedTime();
      curX += (targetX - curX) * 0.04;
      curY += (targetY - curY) * 0.04;

      camera.position.x = curX * 0.65;
      camera.position.y = 0.2 - curY * 0.45;
      camera.lookAt(0, 0, -2);

      assembly.rotation.y = t * 0.08 + curX * 0.12;
      assembly.position.y = 1.4 + Math.sin(t * 0.5) * 0.18;
      outerRing.rotation.z = t * 0.16;
      innerRing.rotation.z = -t * 0.2;
      prism.rotation.x = t * 0.18;
      prism.rotation.y = t * 0.22;

      sheets.forEach((s, i) => {
        s.mesh.position.y = s.baseY + Math.sin(t * 0.35 + i * 1.4) * 0.2;
        s.mesh.rotation.y = s.baseRy + Math.sin(t * 0.2 + i) * 0.08;
      });

      renderer.render(scene, camera);
    }

    rafId = window.requestAnimationFrame(animate);

    return () => {
      window.cancelAnimationFrame(rafId);
      window.removeEventListener("pointermove", onMove);
      window.removeEventListener("resize", onResize);
      geometries.forEach((g) => g.dispose());
      materials.forEach((m) => m.dispose());
      renderer.dispose();
      if (renderer.domElement.parentNode === container) {
        container.removeChild(renderer.domElement);
      }
    };
  }, []);

  return (
    <div
      ref={containerRef}
      aria-hidden="true"
      className="pointer-events-none fixed inset-0 z-0 overflow-hidden"
    />
  );
}
