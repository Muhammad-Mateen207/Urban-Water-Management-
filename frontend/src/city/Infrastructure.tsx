import { Line } from "@react-three/drei";
import { useFrame, useThree } from "@react-three/fiber";
import { useEffect, useRef } from "react";
import type { Group } from "three";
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
    elapsed.current += delta * speed;
    const tripIndex = Math.floor(elapsed.current / 7);
    if (tripIndex >= trips.length) return;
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
    <mesh position={[0,.35,-.5]} castShadow><boxGeometry args={[2.25,1,1.85]}/><meshStandardMaterial color="#0878ac"/></mesh>
    <mesh position={[0,.83,1.13]}><boxGeometry args={[1.85,.5,1.05]}/><meshStandardMaterial color="#a9def1"/></mesh>
    {[-1,1].flatMap(x => [-1,1].map(z => <mesh key={`${x}/${z}`} position={[x*1.07,-.43,z*1.06]} rotation={[0,0,Math.PI/2]}><cylinderGeometry args={[.37,.37,.22,10]}/><meshStandardMaterial color="#25313c"/></mesh>))}
  </group>;
}

export function Infrastructure({city, pipes, event, speed, onSelect}: {city: RunSnapshot | null; pipes:boolean; event:RunEvent|null; speed:number; onSelect:(id:string)=>void}) {
  if (!city) return null;
  return <>
    {city.sources.map(source => source.kind === "tanker" ? <Tanker key={source.id} source={source} event={event} speed={speed} onSelect={onSelect}/> :
      <group key={source.id} position={[source.site[0],0,source.site[1]]} onClick={e=>{e.stopPropagation();onSelect(source.id);}}>
        {source.kind === "municipal" ? <>
          <mesh position={[0,.55,0]} castShadow><cylinderGeometry args={[4.4,4.8,1.1,32]}/><meshStandardMaterial color="#d8e8ed"/></mesh>
          <mesh position={[0,1.13,0]}><cylinderGeometry args={[4.1,4.1,.08,32]}/><meshStandardMaterial color="#51b8cf" metalness={.15} roughness={.2}/></mesh>
          <mesh position={[0,1.65,0]}><torusGeometry args={[4.25,.16,8,32]}/><meshStandardMaterial color="#2d8a9f"/></mesh>
        </> : <>
          <mesh position={[0,1.3,0]} castShadow><cylinderGeometry args={[2.25,2.25,2.6,18]}/><meshStandardMaterial color="#b7d5df" metalness={.3} roughness={.45}/></mesh>
          <mesh position={[0,2.66,0]}><cylinderGeometry args={[2.36,2.36,.22,18]}/><meshStandardMaterial color="#2389a6"/></mesh>
        </>}
      </group>)}
    {pipes && <group>
      <Line points={[[-72,.12,-32],[-72,.12,0],[72,.12,0]]} color="#159fc7" lineWidth={2.4} transparent opacity={.85}/>
      <Line points={[[-90,.12,-16],[-72,.12,-16]]} color="#159fc7" lineWidth={1.5}/>
      <Line points={[[72,.12,-16],[90,.12,-16]]} color="#159fc7" lineWidth={1.5}/>
      {[-48,-32,-16,16,32,48].map(z => <Line key={z} points={[[-72,.12,z],[72,.12,z]]} color="#19a8ce" lineWidth={1.3} transparent opacity={.55}/>)}
      {[-72,-54,-36,-18,0,18,36,54,72].map(x => <Line key={x} points={[[x,.12,-48],[x,.12,56]]} color="#19a8ce" lineWidth={1.3} transparent opacity={.55}/>)}
    </group>}
  </>;
}
