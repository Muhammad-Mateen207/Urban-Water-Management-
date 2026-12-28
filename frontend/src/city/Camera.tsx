import { useFrame, useThree } from "@react-three/fiber";
import { OrbitControls } from "@react-three/drei/core/OrbitControls.js";
import { useLayoutEffect, useRef, type ComponentRef, type RefObject } from "react";
import { MathUtils, OrthographicCamera, Vector3 } from "three";
import type { Household } from "../api/snapshot";

export type Action = "reset" | "plan" | "in" | "out" | "left" | "right" | "north" | "south" | "west" | "east" | { focus: Household[] };
export type CameraRef = RefObject<((action: Action) => void) | null>;

export function centroid(homes: Household[]) {
  const center = new Vector3();
  homes.forEach(h => { center.x += h.x; center.z += h.z; });
  return center.divideScalar(homes.length);
}

export function Camera({ lightweight, commands, stage, onPlan, orbiting, stopOrbit }: {
  lightweight: boolean;
  commands: CameraRef;
  stage: RefObject<HTMLDivElement | null>;
  onPlan: (plan: boolean) => void;
  orbiting: boolean;
  stopOrbit: () => void;
}) {
  const orbit = useRef<ComponentRef<typeof OrbitControls>>(null);
  const { camera, size, invalidate, setDpr, viewport: {initialDpr} } = useThree();
  const quality = useRef(initialDpr);
  useLayoutEffect(()=>{
    quality.current = lightweight ? Math.min(.85,initialDpr) : initialDpr;
    setDpr(orbiting ? Math.min(1,quality.current) : quality.current);
    invalidate();
  },[lightweight,orbiting,initialDpr,setDpr,invalidate]);
  const point = useRef(new Vector3());
  const flight = useRef<((time: number) => void) | null>(null);
  const timer = useRef<number | undefined>(undefined);
  const cancelFlight = () => {
    if (!flight.current) return;
    window.clearTimeout(timer.current);
    flight.current = null;
    stage.current?.removeAttribute("data-moving");
    setDpr(quality.current);
  };
  useLayoutEffect(() => {
    if (!(camera instanceof OrthographicCamera)) return;
    const controls = orbit.current!;
    const pad = size.width >= 900 ? 270 : 0;
    const space = size.width - pad;
    // Rotate the long axis of the island towards the screen's long axis on phones.
    const portrait = size.height > size.width * 1.18;
    const fit = Math.max(0.5, portrait ? Math.min(space / 182, (size.height - 100) / 178)
      : Math.min(space / 212, (size.height - 82) / 157));
    const min = fit * 0.52;
    const max = Math.max(fit * 6, 26);
    camera.setViewOffset(size.width, size.height, -pad / 2, size.width < 900 ? -20 : 10, size.width, size.height);
    controls.minZoom = min;
    controls.maxZoom = max;
    commands.current = action => {
      cancelFlight();
      const t = controls.target;
      if (action === "reset" || action === "plan") {
        const plan = action === "plan";
        t.set(0, 0, 0);
        if (plan) camera.position.set(0, 200, 0.02);
        else if (portrait) camera.position.set(155, 225, 33);
        else camera.position.set(84, 148, 154);
        camera.zoom = plan ? Math.max(min, Math.min(space / 208, (size.height - 96) / 188)) : fit;
        onPlan(plan);
      } else if (typeof action === "object") {
        const single = action.focus.length === 1;
        const home = action.focus[0]!;
        const start = t.clone();
        const end = centroid(action.focus);
        end.y = single ? 2.75 : 2;
        const zoom = Math.min(max, single ? Math.min(space, size.height) / 17.5 : fit * 1.65);
        const initialZoom = camera.zoom;
        const azimuth = controls.getAzimuthalAngle();
        const polar = controls.getPolarAngle();
        // Approach from the street-facing half of each block using the shorter arc.
        const south = home.z > Math.round(home.z / 16) * 16;
        const turn = (south ? 0.42 : Math.PI + 0.42) - azimuth;
        const arc = single ? Math.atan2(Math.sin(turn), Math.cos(turn)) : 0;
        const duration = window.matchMedia("(prefers-reduced-motion: reduce)").matches ? 0 : 900;
        const since = performance.now();
        const radius = camera.position.distanceTo(t);
        const pose = (now: number) => {
          const progress = duration ? MathUtils.smootherstep(now - since, 0, duration) : 1;
          t.lerpVectors(start, end, progress);
          camera.position.setFromSphericalCoords(radius, MathUtils.lerp(polar, single ? 0.94 : polar, progress),
            azimuth + arc * progress).add(t);
          camera.zoom = initialZoom * (zoom / initialZoom) ** progress;
          camera.updateProjectionMatrix();
        };
        if (!duration) pose(since);
        else {
          stage.current?.setAttribute("data-moving", "true");
          setDpr(Math.min(0.8, initialDpr));
          flight.current = pose;
          // Finish independently of the renderer's frame rate. A pointer gesture
          // cancels this timer as well as the interpolation.
          timer.current = window.setTimeout(() => {
            pose(since + duration);
            controls.update();
            camera.updateMatrixWorld();
            cancelFlight();
            invalidate();
          }, duration);
        }
      } else if (action === "in" || action === "out") {
        camera.zoom = Math.max(min, Math.min(max, camera.zoom * (action === "in" ? 1.3 : 1 / 1.3)));
      } else if (action === "left" || action === "right") {
        controls.setAzimuthalAngle(controls.getAzimuthalAngle() + (action === "left" ? -0.3 : 0.3));
      } else {
        const offset = new Vector3(
          Number(action === "east") - Number(action === "west"), 0,
          Number(action === "south") - Number(action === "north"),
        ).multiplyScalar(60 / camera.zoom);
        t.add(offset);
        camera.position.add(offset);
      }
      camera.updateProjectionMatrix();
      controls.update();
      invalidate();
    };
    commands.current("reset");
    return () => { cancelFlight(); commands.current = null; };
  }, [camera, size.width, size.height, commands, invalidate, onPlan, stage, setDpr, initialDpr]);

  useFrame((_, delta) => {
    const controls = orbit.current;
    if (!controls) return;
    if (flight.current) {
      flight.current(performance.now());
    } else if (orbiting) {
      controls.setAzimuthalAngle(controls.getAzimuthalAngle() + Math.min(0.12, delta) * 0.14);
    } else return;
    controls.update();
    camera.updateMatrixWorld();
    invalidate();
  }, -0.5);

  useFrame(() => {
    const root = stage.current;
    if (!root || !orbit.current) return;
    root.style.setProperty("--bearing", orbit.current.getAzimuthalAngle() + "rad");
    root.querySelectorAll<HTMLElement>("[data-anchor]").forEach(el => {
      const p = point.current.set(Number(el.dataset.x), Number(el.dataset.y), Number(el.dataset.z)).project(camera);
      const x = (p.x + 1) * size.width / 2;
      const y = (1 - p.y) * size.height / 2;
      el.style.left = x + "px";
      el.style.top = y + "px";
      el.hidden = x < 0 || x > size.width || y < 0 || y > size.height;
    });
  });
  return <OrbitControls ref={orbit} enableDamping={false}
    onStart={() => {
      cancelFlight();
      stopOrbit();
    }}
    onChange={() => {
      const ctrl = orbit.current;
      if (ctrl && (ctrl.getPolarAngle() > 0.001 || Math.abs(ctrl.getAzimuthalAngle()) > 0.001)) onPlan(false);
    }}
    minPolarAngle={0.0001} maxPolarAngle={Math.PI * 0.445} rotateSpeed={0.64} />;
}
