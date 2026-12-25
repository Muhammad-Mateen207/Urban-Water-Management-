import { useLayoutEffect, useMemo, useRef, useState } from "react";
import { Color, InstancedMesh, Object3D } from "three";
import type { Household } from "../api/snapshot";
import { height, type Part } from "./model";
import { cityModel } from "./terrain";

function Batch({ parts, shape }: { parts: Part[]; shape: "box" | "drum" | "crown" }) {
  const ref = useRef<InstancedMesh>(null);
  useLayoutEffect(() => {
    const mesh = ref.current!;
    const object = new Object3D();
    const color = new Color();
    parts.forEach(({ x, y, z, w, h, d, color: fill, yaw, tilt }, i) => {
      object.position.set(x, y, z);
      object.rotation.set(0, yaw, tilt);
      object.scale.set(w, h, d);
      object.updateMatrix();
      mesh.setMatrixAt(i, object.matrix);
      mesh.setColorAt(i, color.set(fill));
    });
    mesh.instanceMatrix.needsUpdate = true;
    mesh.instanceColor!.needsUpdate = true;
    mesh.computeBoundingSphere();
  }, [parts]);
  return <instancedMesh ref={ref} args={[undefined, undefined, parts.length]} castShadow receiveShadow>
    {shape === "box" ? <boxGeometry /> : shape === "drum" ?
      <cylinderGeometry args={[0.5, 0.5, 1, 10]} /> : <dodecahedronGeometry args={[0.56]} />}
    <meshLambertMaterial flatShading />
  </instancedMesh>;
}

function Bay() {
  return <mesh rotation-x={-Math.PI / 2} position-y={-1.12}>
    <planeGeometry args={[4000, 4000]} />
    <shaderMaterial vertexShader={`
      varying vec2 pos;
      void main(){
        pos=position.xy;
        gl_Position=projectionMatrix * modelViewMatrix * vec4(position,1.);
      }
    `} fragmentShader={`
      varying vec2 pos;
      float hash(vec2 p) {return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453);}
      void main(){
        vec2 cell=pos*vec2(.35,1.5);
        float fleck=hash(floor(cell));
        vec2 t=fract(cell)-.5;
        float light=smoothstep(.32,.43,.5-length(t*vec2(.34,1.)))
                    *step(.94,fleck)*.19;
        float deep=smoothstep(30.,115.,length(pos*vec2(.84,1.)));
        vec3 water=mix(vec3(.33,.79,.80),vec3(.13,.55,.69),deep);
        gl_FragColor=vec4(water+light+.018*hash(floor(pos*.7)),1.);
        #include <colorspace_fragment>
      }
    `} />
  </mesh>;
}

interface Props {
  homes: Household[];
  selected: Household | null;
  onSelect: (h: Household) => void;
}

export function Island({ homes, selected, onSelect }: Props) {
  const model = useMemo(() => cityModel(homes), [homes]);
  const [hover, setHover] = useState<Household | null>(null);
  const ref = useRef<InstancedMesh>(null);
  // A single proxy per house makes every detail on a roof or façade selectable.
  useLayoutEffect(() => {
    const transform = new Object3D();
    homes.forEach((home, i) => {
      const h = height(i) + 1.6;
      transform.position.set(home.x, h / 2, home.z);
      transform.scale.set(5.95, h, 5.23);
      transform.updateMatrix();
      ref.current!.setMatrixAt(i, transform.matrix);
    });
    ref.current!.instanceMatrix.needsUpdate = true;
    ref.current!.computeBoundingSphere();
  }, [homes]);
  return <>
    <hemisphereLight args={["#fffaf3", "#d2e4fc", 1.77]} />
    <directionalLight position={[-55, 92, 54]} intensity={2.25}
      castShadow shadow-autoUpdate={false} shadow-needsUpdate={true}
      shadow-mapSize={[2048, 2048]} shadow-normalBias={0.09}
      shadow-camera-left={-80} shadow-camera-right={80} shadow-camera-top={80}
      shadow-camera-bottom={-80} shadow-camera-far={250} />
    <Bay />
    <Batch shape="box" parts={model.boxes} />
    <Batch shape="drum" parts={model.cylinders} />
    <Batch shape="crown" parts={model.foliage} />
    <instancedMesh ref={ref} args={[undefined, undefined, homes.length]}
      onPointerMove={e => {
        e.stopPropagation();
        if (e.buttons || e.instanceId === undefined) return;
        setHover(homes[e.instanceId]!);
        (e.nativeEvent.target as HTMLElement).style.cursor = "pointer";
      }}
      onPointerOut={e => {
        setHover(null);
        (e.nativeEvent.target as HTMLElement).style.cursor = "";
      }}
      onClick={e => {
        e.stopPropagation();
        if (e.delta <= 4 && e.button === 0 && e.instanceId !== undefined) onSelect(homes[e.instanceId]!);
      }}>
      <boxGeometry />
      <meshBasicMaterial colorWrite={false} depthWrite={false} />
    </instancedMesh>
    {[selected, hover === selected ? null : hover].map((house, i) => house &&
      <mesh key={house.id} position={[house.x, height(homes.indexOf(house)) / 2 + 0.8, house.z]}>
        <boxGeometry args={[6.12, height(homes.indexOf(house)) + 1.8, 5.43]} />
        <meshBasicMaterial transparent opacity={i === 0 ? 0.47 : 0.28}
          color={i === 0 ? "#0066ff" : "#3bc3ff"} depthWrite={false} />
      </mesh>)}
  </>;
}
