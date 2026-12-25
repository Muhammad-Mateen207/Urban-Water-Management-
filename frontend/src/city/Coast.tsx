import { useEffect, useMemo } from "react";
import { Color, DataTexture, Float32BufferAttribute, LinearFilter, PlaneGeometry, RedFormat } from "three";
import { variation } from "./model";
import type { Site } from "./terrain";

const width = 176, depth = 144;

// Smooth union of city blocks. One field shapes both the land mesh and the surf.
function distance(x: number, z: number, blocks: Site[]) {
  let d = 1000;
  for (const [cx, cz] of blocks) {
    const a = Math.abs(x - cx) - 6;
    const b = Math.abs(z - cz) - 5;
    const next = Math.sqrt(Math.max(0,a)**2 + Math.max(0,b)**2) + Math.min(0, Math.max(a,b)) - 3;
    const blend = Math.max(0, 7 - Math.abs(next - d));
    d = Math.min(d, next) - blend * blend / 28;
  }
  return d + 0.36 * Math.sin(x * 0.8 + z * 0.4) + 0.37 * Math.sin(z * 1.2 - x * 0.14);
}

function makeCoast(blocks: Site[]) {
  const land = new PlaneGeometry(width, depth, width * 2, depth * 2);
  land.rotateX(-Math.PI / 2);
  const position = land.getAttribute("position");
  const data = new Uint8Array(position.count);
  const colors = [];
  const indices: number[] = [];
  const stride = width * 2 + 1;
  const grass = new Color("#91a74e"), sand = new Color("#f2d195"), wet = new Color("#c49c69");
  for (let i = 0; i < position.count; i++) {
    const d = distance(position.getX(i), position.getZ(i), blocks);
    const noise = variation(i);
    data[i] = Math.round(255 * Math.min(1, Math.max(0, d / 20)));
    // A low grassy berm falls away to a narrow strip of wet sand.
    const y = d < -0.1 ? -0.27 : Math.min(-0.025, -0.25 + d * 0.28) - Math.max(0, d - 2) * 0.39;
    position.setY(i, Math.max(-2.1, y) - 0.065 * noise);
    // Only render the sloping strip. Interior is covered by the streets and
    // the outer seabed is hidden by opaque water.
    if (i >= stride && i % stride && d > -3.5 && d < 7.5) {
      indices.push(i - stride - 1, i - 1, i - stride, i - 1, i, i - stride);
    }
    const color = (d < 2.08 + 0.4 * noise ? grass : d > 4.03 ? wet : sand).clone();
    colors.push(...color.multiplyScalar(0.8 + 0.26 * noise).toArray());
  }
  land.setAttribute("color", new Float32BufferAttribute(colors, 3));
  land.setIndex(indices);
  land.computeVertexNormals();
  const field = new DataTexture(data, width * 2 + 1, depth * 2 + 1, RedFormat);
  field.minFilter = field.magFilter = LinearFilter;
  field.needsUpdate = true;
  return { land, field };
}

const vertex = `
  varying vec2 p;
  void main(){
    p=vec2(position.x,-position.y);
    gl_Position=projectionMatrix * modelViewMatrix * vec4(position,1.);
  }`;

const fragment = `
  varying vec2 p;
  uniform sampler2D field;
  uniform vec2 extent;
  uniform float evening;
  float rand(vec2 p){
    vec3 k=fract(vec3(p.xyx)*vec3(.1031,.1030,.0973));
    k+=dot(k,k.yzx+33.33);
    return fract((k.x+k.y)*k.z);
  }
  float noise(vec2 p) {
    vec2 u=fract(p);
    u=u*u*(3.-2.*u);
    vec2 i=floor(p);
    return mix(mix(rand(i),rand(i+vec2(1,0)),u.x),
               mix(rand(i+vec2(0,1)),rand(i+1.),u.x),u.y);
  }
  void main(){
    vec2 coord=p/extent+.5;
    float shore=texture2D(field,coord).r*20.-4.7;
    float ripple=noise(p*vec2(.89,4.1)+noise(p*.72)*1.4);
    float crest=noise(p*vec2(1.94,11.)+ripple*1.7);
    float cloud=noise(p*.091)*.64+noise(p*.28)*.36;
    float depth=smoothstep(-2.,17.,shore+cloud*3.);
    vec3 water=mix(vec3(.14,.76,.65),vec3(.016,.29,.45),depth);
    water*=.7+.44*cloud+.19*ripple+.11*crest;
    float line=shore+ripple*.62+crest*.33;
    float wash=1.-smoothstep(.26,1.04,abs(line-.57));
    float swell=1.-smoothstep(.04,.48,abs(line-2.1-cloud));
    float sparkle=smoothstep(.77,.99,ripple*.65+crest*.35);
    float path=1.-smoothstep(0.,41.,abs(p.x*.62+p.y+34.+6.*cloud));
    water=mix(water,water*vec3(.53,.48,.7)+vec3(.75,.32,.11)*path*path*(ripple+.18),evening);
    water+=vec3(1.,.96,.86)*(sparkle*(.36+path)+.09*path*ripple);
    gl_FragColor=vec4(mix(water,vec3(.87,.99,1.),wash*(.42+.46*crest)+swell*.37*ripple),1.);
    #include <colorspace_fragment>
  }`;

export function Coast({blocks, evening}: {blocks: Site[]; evening: boolean}) {
  const {land, field} = useMemo(() => makeCoast(blocks), [blocks]);
  const uniforms = useMemo(() => ({
    field: {value: field}, extent: {value: [width, depth]}, evening: {value: Number(evening)},
  }), [field, evening]);
  useEffect(() => () => { field.dispose(); land.dispose(); }, [field, land]);
  return <>
    <mesh geometry={land} receiveShadow><meshLambertMaterial vertexColors /></mesh>
    <mesh renderOrder={2} rotation-x={-Math.PI / 2} position-y={-1.12}>
      <planeGeometry args={[4000, 4000]} />
      <shaderMaterial uniforms={uniforms} vertexShader={vertex} fragmentShader={fragment}/>
    </mesh>
  </>;
}
