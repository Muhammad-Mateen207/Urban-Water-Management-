import { useFrame, useThree } from "@react-three/fiber";
import { OrbitControls } from "@react-three/drei/core/OrbitControls.js";
import { useLayoutEffect, useRef, type ComponentRef, type RefObject } from "react";
import { OrthographicCamera, Vector3 } from "three";
import type { Household } from "../api/snapshot";

export type Action = "reset" | "plan" | "in" | "out" | "left" | "right" | "north" | "south" | "west" | "east" | { focus: Household[] };
export type CameraRef = RefObject<((action: Action) => void) | null>;

export function centroid(homes: Household[]) {
  const center = new Vector3();
  homes.forEach(h => { center.x += h.x; center.z += h.z; });
  return center.divideScalar(homes.length);
}

export function Camera({ commands, stage, onPlan }: {
  commands: CameraRef;
  stage: RefObject<HTMLDivElement | null>;
  onPlan: (plan: boolean) => void;
}) {
  const orbit = useRef<ComponentRef<typeof OrbitControls>>(null);
  const { camera, size, invalidate } = useThree();
  const point = useRef(new Vector3());
  useLayoutEffect(() => {
    if (!(camera instanceof OrthographicCamera)) return;
    const controls = orbit.current!;
    const pad = size.width >= 900 ? 270 : 0;
    const space = size.width - pad;
    // Rotate the long axis of the island towards the screen's long axis on phones.
    const portrait = size.height > size.width * 1.18;
    const fit = Math.max(0.5, portrait ? Math.min(space / 99, (size.height - 100) / 116)
      : Math.min(space / 139, (size.height - 82) / 83));
    const min = fit * 0.52;
    const max = Math.max(fit * 6, 26);
    camera.setViewOffset(size.width, size.height, -pad / 2, size.width < 900 ? -20 : 10, size.width, size.height);
    controls.minZoom = min;
    controls.maxZoom = max;
    commands.current = action => {
      const t = controls.target;
      if (action === "reset" || action === "plan") {
        const plan = action === "plan";
        t.set(0, 0, 0);
        if (plan) camera.position.set(0, 200, 0.02);
        else if (portrait) camera.position.set(155, 225, 33);
        else camera.position.set(84, 148, 154);
        camera.zoom = plan ? Math.max(min, Math.min(space / 145, (size.height - 96) / 100)) : fit;
        onPlan(plan);
      } else if (typeof action === "object") {
        const offset = camera.position.clone().sub(t);
        t.copy(centroid(action.focus));
        t.y = 2;
        camera.position.copy(t).add(offset);
        camera.zoom = Math.min(max, action.focus.length === 1 ? Math.min(space, size.height) / 22 : fit * 1.65);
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
    return () => { commands.current = null; };
  }, [camera, size.width, size.height, commands, invalidate, onPlan]);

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
    onChange={() => {
      const ctrl = orbit.current;
      if (ctrl && (ctrl.getPolarAngle() > 0.001 || Math.abs(ctrl.getAzimuthalAngle()) > 0.001)) onPlan(false);
    }}
    minPolarAngle={0.0001} maxPolarAngle={Math.PI * 0.445} rotateSpeed={0.64} />;
}
