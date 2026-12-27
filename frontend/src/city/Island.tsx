import { useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import { BufferGeometry, Color, DoubleSide, Float32BufferAttribute, InstancedMesh, Object3D } from "three";
import type { Household } from "../api/snapshot";
import type { Zone } from "../api/snapshot";
import { height, type Part, type Shape } from "./model";
import { cityModel } from "./terrain";
import { bodyShell, palmLeaf, textureFor } from "./materials";
import { Coast } from "./Coast";
import { accents } from "./model";
import { Infrastructure } from "./Infrastructure";
import type { RunEvent, RunSnapshot } from "../api/runs";

export type Layer = "satisfaction"|"storage"|"budget"|"off";
function WaterStatus({city, homes,layer}: {layer:Layer;city: RunSnapshot; homes: Household[]}) {
  const ref = useRef<InstancedMesh>(null);
  useLayoutEffect(() => {
    const marker = new Object3D();
    const palette = {satisfied:"#40916C",partial:"#CA8A04",unmet:"#bd342f",not_run:"#8a9aab"};
    homes.forEach((home, index) => {
      marker.position.set(home.x, .26, home.z);
      marker.rotation.x = -Math.PI/2;
      marker.updateMatrix();
      ref.current!.setMatrixAt(index, marker.matrix);
      const water=city.household_state[index]!;
      const fraction=layer==="storage" ? water.current_stock_l/home.storage_capacity_l :
        home.water_budget_paisa && water.outcome ? water.outcome.remaining_budget_paisa/home.water_budget_paisa : null;
      const shade=layer==="satisfaction"?palette[water.satisfaction]:fraction==null?palette.not_run:
        fraction<=0?palette.unmet:fraction<.5?palette.partial:palette.satisfied;
      ref.current!.setColorAt(index,new Color(shade));
    });
    ref.current!.instanceMatrix.needsUpdate = true;
    ref.current!.instanceColor!.needsUpdate = true;
  }, [city, homes,layer]);
  return <instancedMesh ref={ref} args={[undefined,undefined,homes.length]} raycast={() => null} frustumCulled={false}>
    <torusGeometry args={[3.9,.16,5,28]}/><meshBasicMaterial/>
  </instancedMesh>;
}

function Highlight({ homes, zone, offline }: { homes: Household[]; zone?: Zone; offline?: boolean }) {
  const members = zone ? homes.filter(home => home.zone === zone) : homes;
  const ref = useRef<InstancedMesh>(null);
  useLayoutEffect(() => {
    const marker = new Object3D();
    members.forEach((home, index) => {
      marker.position.set(home.x, zone ? .28 : 7, home.z);
      marker.rotation.set(-Math.PI / 2, 0, 0);
      marker.updateMatrix();
      ref.current!.setMatrixAt(index, marker.matrix);
    });
    ref.current!.instanceMatrix.needsUpdate = true;
    ref.current!.computeBoundingSphere();
  }, [members]);
  return <instancedMesh ref={ref} args={[undefined, undefined, members.length]}
    raycast={() => null} frustumCulled={false}>
    {zone ? <torusGeometry args={[4.35, 0.12, 5, 32]}/> : <octahedronGeometry args={[1.15]}/>}
    <meshBasicMaterial color={zone ? accents[zone] : offline ? '#CA8A04' : '#E85D04'}/>
  </instancedMesh>;
}

function Geometry({shape}: {shape: Shape}) {
  const geometry = useMemo(() => {
    if (shape === "frond") return palmLeaf();
    if (shape === "sail") {
      const g = new BufferGeometry();
      g.setAttribute("position", new Float32BufferAttribute([
        0,0,0, 1,0,0, 0.32,0.36,0.31, 1,0,0, 0,1,0, 0.32,0.36,0.31,
        0,1,0, 0,0,0, 0.32,0.36,0.31,
      ], 3));
      g.computeVertexNormals();
      return g;
    }
    if (shape === "car") return bodyShell();
    return null;
  }, [shape]);
  useEffect(() => () => geometry?.dispose(), [geometry]);
  if (geometry) return <primitive object={geometry} attach="geometry"/>;
  if (shape === "drum" || shape === "tire") return <cylinderGeometry args={[0.5, 0.5, 1, 12]} />;
  if (shape === "shade" || shape === "pool") return <planeGeometry/>;
  if (shape === "leaf") return <dodecahedronGeometry args={[0.56]} />;
  return <boxGeometry/>;
}

function Batch({ parts, shape, evening }: { parts: Part[]; shape: Shape; evening: boolean }) {
  const ref = useRef<InstancedMesh>(null);
  const shade = shape === "shade" || shape === "pool";
  const light = shape === "litWindow" || shape === "lamp";
  const map = useMemo(() => textureFor(shape, evening), [shape, evening]);
  useEffect(() => () => map?.dispose(), [map]);
  useLayoutEffect(() => {
    const mesh = ref.current!;
    const object = new Object3D();
    const color = new Color();
    parts.forEach(({ x, y, z, w, h, d, color: fill, yaw, tilt }, i) => {
      object.position.set(x, y, z);
      object.rotation.set(shade ? -Math.PI / 2 : 0, yaw, tilt, "YXZ");
      object.scale.set(w, shade ? d : h, d);
      object.updateMatrix();
      mesh.setMatrixAt(i, object.matrix);
      mesh.setColorAt(i, color.set(fill));
    });
    mesh.instanceMatrix.needsUpdate = true;
    mesh.instanceColor!.needsUpdate = true;
    mesh.computeBoundingSphere();
  }, [parts, shade]);
  return <instancedMesh ref={ref} args={[undefined, undefined, parts.length]} castShadow={!shade} receiveShadow={!shade}>
    <Geometry shape={shape}/>
    {shade ? <meshBasicMaterial map={map} transparent depthWrite={false}/> :
      evening && light ? <meshBasicMaterial map={map}/> :
      <meshLambertMaterial map={map} flatShading={shape === "leaf"}
        side={shape === "frond" || shape === "sail" ? DoubleSide : 0} />}
  </instancedMesh>;
}

interface Props {
  offline: boolean;
  proposedHomes: Household[];
  homes: Household[];
  selected: Household | null;
  activeZone: Zone | null;
  evening: boolean;
  onSelect: (h: Household) => void;
  current?: RunSnapshot | null;
  layer: Layer;
  routes: boolean;
  pipes?: boolean;
  deliveryEvent?: RunEvent | null;
  speed?: number;
  onSourceSelect?: (id:string)=>void;
}

export function Island({ offline, proposedHomes, layer, routes, homes, selected, activeZone, onSelect, evening, current, pipes=false, deliveryEvent=null, speed=1, onSourceSelect=()=>{} }: Props) {
  const {m, blocks} = useMemo(() => cityModel(homes), [homes]);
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
    <hemisphereLight args={evening ? ["#b4c4ff", "#cab4c5", 1.02] : ["#d6eaff", "#ffdfba", 1.52]} />
    <directionalLight key={String(evening)} position={evening ? [-92, 43, 19] : [-54, 87, 44]}
      color={evening ? "#ffac67" : "#fff0d9"} intensity={evening ? 4.05 : 2.66}
      castShadow shadow-autoUpdate={false} shadow-needsUpdate={true}
      shadow-mapSize={[2048, 2048]} shadow-normalBias={0.055} shadow-bias={-0.00012}
      shadow-camera-left={-80} shadow-camera-right={80} shadow-camera-top={80}
      shadow-camera-bottom={-80} shadow-camera-far={250} />
    <Coast blocks={blocks} evening={evening}/>
    <Infrastructure routes={routes} city={current ?? null} pipes={pipes} event={deliveryEvent} speed={speed} onSelect={onSourceSelect}/>
    {current && layer!=="off" && (current.day>0 || layer==="storage") && <WaterStatus layer={layer} city={current} homes={homes}/>}
    {proposedHomes.length>0 && <Highlight homes={proposedHomes} offline={offline}/>}
    {activeZone && <Highlight homes={homes} zone={activeZone}/>}
    {(Object.keys(m) as Shape[]).map(shape => (shape !== "pool" || evening) && <Batch key={shape} shape={shape}
      parts={m[shape].parts} evening={evening && (shape === "litWindow" || shape === "lamp")}/>)}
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
      <group key={house.id} position={[house.x, 0.19, house.z]}>
        {[-1, 1].map(sign => <group key={sign}>
          <mesh position={[sign * 3.08, 0, 0]}>
            <boxGeometry args={[0.14, 0.15, 5.6]} />
            <meshBasicMaterial color={i === 0 ? "#1B4332" : "#90dbb1"} />
          </mesh>
          <mesh position={[0, 0, sign * 2.75]}>
            <boxGeometry args={[6.3, 0.15, 0.14]} />
            <meshBasicMaterial color={i === 0 ? "#1B4332" : "#90dbb1"} />
          </mesh>
        </group>)}
      </group>)}
  </>;
}
