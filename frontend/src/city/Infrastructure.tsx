import { Line } from "@react-three/drei";
import { useFrame, useThree } from "@react-three/fiber";
import { useEffect, useMemo, useRef } from "react";
import { type Group, type InstancedMesh, Object3D } from "three";
import type { RunEvent, RunSnapshot } from "../api/runs";

function Tanker({ source, event, speed, onSelect }: {source: RunSnapshot["sources"][number]; event: RunEvent | null; speed: number; onSelect:(id:string)=>void}) {
  const group = useRef<Group>(null);
  const elapsed = useRef(0);
  const {invalidate} = useThree();
  const routes = event?.payload.tanker_routes as Record<string, [number,number][]> | undefined;
  const trips = Object.entries(routes ?? {}).filter(([key]) => key.startsWith(source.id + "/")).map(([,path]) => path);
  useEffect(() => { elapsed.current = 0; invalidate(); }, [event?.sequence, invalidate]);
  useFrame((_, delta) => {
    const vehicle = group.current;
    if (!vehicle || trips.length === 0) return;
    elapsed.current += Math.min(delta,.25) * speed;
    const tripIndex = Math.floor(elapsed.current / 7);
    if (tripIndex >= trips.length) {
      vehicle.position.set(source.site[0],.75,source.site[1]);
      vehicle.rotation.y = 0;
      return;
    }
    const route = trips[tripIndex]!;
    if (route.length < 2) return;
    const stage = ((elapsed.current % 7) / 7) * 2;
    const distance = stage <= 1 ? stage : 2 - stage;
    const place = distance * (route.length - 1);
    const index = Math.min(Math.floor(place), route.length - 2);
    const fraction = place - index;
    const [ax,az] = route[index]!, [bx,bz] = route[index + 1]!;
    vehicle.position.set(ax + (bx-ax)*fraction, 0.75, az + (bz-az)*fraction);
    vehicle.rotation.y = Math.atan2(bx-ax, bz-az) + (stage > 1 ? Math.PI : 0);
    invalidate();
  });
  return <group ref={group} position={[source.site[0], .75, source.site[1]]} onClick={e=>{e.stopPropagation();onSelect(source.id);}}>
    <mesh castShadow><boxGeometry args={[2.2, .85, 3.4]}/><meshStandardMaterial color="#ecf7ff" roughness={.5}/></mesh>
    <mesh position={[0,.55,-.5]} rotation={[Math.PI/2,0,0]} castShadow><cylinderGeometry args={[.84,.84,2.1,16]}/><meshStandardMaterial color="#1B4332"/></mesh>
    <mesh position={[0,.83,1.13]}><boxGeometry args={[1.85,.5,1.05]}/><meshStandardMaterial color="#9fc7b4"/></mesh>
    {[-1,1].flatMap(x => [-1,1].map(z => <mesh key={`${x}/${z}`} position={[x*1.07,-.43,z*1.06]} rotation={[0,0,Math.PI/2]}><cylinderGeometry args={[.37,.37,.22,10]}/><meshStandardMaterial color="#25313c"/></mesh>))}
  </group>;
}

// Follow the schematic grid between verified endpoints. A pulse is one transfer.
function FlowPulses({city,speed}:{city:RunSnapshot;speed:number}) {
  const markers=useRef<InstancedMesh>(null);
  const elapsed=useRef(0);
  const transform=useMemo(()=>new Object3D(),[]);
  const paths=useMemo(()=>{
    const paths:number[][][]=[];
    for(const move of city.latest?.transfers ?? []) {
      const source=city.sources.find(s=>s.id===move.source);
      const home=city.households.find(h=>h.id===move.destination);
      const target=home?[home.x,home.z]:city.sources.find(s=>s.id===move.destination)?.site;
      if(!source || source.kind==="tanker" || !target || move.litres<=0) continue;
      const x=Math.sign(source.site[0])*72;
      const z=Math.round(target[1]!/16)*16;
      paths.push([source.site,[x,source.site[1]],[x,z],[target[0]!,z],target]);
    }
    return paths;
  },[city]);
  useFrame(({invalidate},delta)=>{
    const mesh=markers.current;
    if(!mesh || elapsed.current>=1) return;
    elapsed.current=Math.min(1,elapsed.current+Math.min(delta,.25)*speed/7);
    mesh.visible=elapsed.current<1;
    if(!mesh.visible) return;
    const step=elapsed.current*4;
    const index=Math.floor(step);
    paths.forEach((path,i)=>{
      const a=path[index]!, b=path[index+1]!;
      transform.position.set(a[0]!+(b[0]!-a[0]!)*(step-index),.6,a[1]!+(b[1]!-a[1]!)*(step-index));
      transform.updateMatrix();
      mesh.setMatrixAt(i,transform.matrix);
    });
    mesh.instanceMatrix.needsUpdate=true;
    invalidate();
  });
  return paths.length?<instancedMesh ref={markers} args={[undefined,undefined,paths.length]} frustumCulled={false} raycast={()=>null}>
    <sphereGeometry args={[.68,8,6]}/><meshBasicMaterial color="#84ffc2"/>
  </instancedMesh>:null;
}

export function Infrastructure({city, pipes, routes, event, speed, onSelect}: {routes:boolean;city: RunSnapshot | null; pipes:boolean; event:RunEvent|null; speed:number; onSelect:(id:string)=>void}) {
  if (!city) return null;
  return <>
    {event && event.day===city.day && <FlowPulses key={event.sequence} city={city} speed={speed}/>}
    {routes && Object.entries(city.latest?.tanker_routes ?? {}).map(([id,path])=>
      <Line key={id} points={path.map(([x,z])=>[x,.4,z])} color="#CA8A04" lineWidth={2.4}/>)}
    {city.sources.map(source => source.kind === "tanker" ? <Tanker key={source.id} source={source} event={event} speed={speed} onSelect={onSelect}/> :
      <group key={source.id} position={[source.site[0],0,source.site[1]]} onClick={e=>{e.stopPropagation();onSelect(source.id);}}>
        <mesh position={[3.1,2,0]}><boxGeometry args={[.65,4,.4]}/><meshStandardMaterial color="#203849"/></mesh>
        {source.capacity > 0 && source.current_stock_l > 0 && <mesh position={[3.1,2*source.current_stock_l/source.capacity,.24]} scale={[1,source.current_stock_l/source.capacity,1]}><boxGeometry args={[.48,4,.12]}/><meshStandardMaterial color="#40916C"/></mesh>}
        {source.kind === "municipal" ? <>
          <mesh position={[0,.55,0]} castShadow><cylinderGeometry args={[4.4,4.8,1.1,32]}/><meshStandardMaterial color="#d8e8ed"/></mesh>
          <mesh position={[0,1.11+.48*source.current_stock_l/source.capacity,0]}><cylinderGeometry args={[4.1,4.1,.08,32]}/><meshStandardMaterial color="#6ca88c" metalness={.15} roughness={.2}/></mesh>
          <mesh position={[0,1.65,0]}><torusGeometry args={[4.25,.16,8,32]}/><meshStandardMaterial color="#1B4332"/></mesh>
        </> : <>
          <mesh position={[0,1.3,0]} castShadow><cylinderGeometry args={[2.25,2.25,2.6,18]}/><meshStandardMaterial transparent opacity={.35} color="#b7d5df" metalness={.3} roughness={.45}/></mesh>
          <mesh position={[0,1.3*source.current_stock_l/source.capacity,0]} scale={[1,source.current_stock_l/source.capacity,1]}>
            <cylinderGeometry args={[2.15,2.15,2.6,18]}/><meshStandardMaterial color="#40916C"/>
          </mesh>
          <mesh position={[0,2.66,0]}><cylinderGeometry args={[2.36,2.36,.22,18]}/><meshStandardMaterial color="#1B4332"/></mesh>
        </>}
      </group>)}
    {pipes && <group>
      <Line points={[[-72,.12,-32],[-72,.12,0],[72,.12,0]]} color="#1B4332" lineWidth={2.4} transparent opacity={.85}/>
      <Line points={[[-90,.12,-16],[-72,.12,-16]]} color="#1B4332" lineWidth={1.5}/>
      <Line points={[[72,.12,-16],[90,.12,-16]]} color="#1B4332" lineWidth={1.5}/>
      {[-48,-32,-16,16,32,48].map(z => <Line key={z} points={[[-72,.12,z],[72,.12,z]]} color="#1B4332" lineWidth={1.3} transparent opacity={.55}/>)}
      {[-72,-54,-36,-18,0,18,36,54,72].map(x => <Line key={x} points={[[x,.12,-48],[x,.12,56]]} color="#1B4332" lineWidth={1.3} transparent opacity={.55}/>)}
    </group>}
  </>;
}
