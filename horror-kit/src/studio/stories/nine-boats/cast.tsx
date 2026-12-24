import React from "react";
import { ease, mix, P, Pt, rnd, THEME, Tube } from "../../engine";
import { Feel, Head, Look, Person, Pose, POSE } from "../../rig";

export const BOY: Look = { skin: "#e8b994", sh: "#c08c69", hair: "#a5622f", hairStyle: "short", top: "#3f7a6e", topSh: "#2c5a51", bottom: "#4a5674", shoes: "#6b3f2c", wear: "shirt", child: true };
export const BOY_DAY: Look = { ...BOY, hat: "cap", hatC: "#22335c" };
export const BOY_PJ: Look = { ...BOY, top: "#7f9cc4", topSh: "#5f7aa3", bottom: "#7f9cc4", barefoot: true };
export const DAD: Look = { skin: "#d9a27c", sh: "#ad7855", hair: "#5a3420", hairStyle: "short", top: "#e8b52c", topSh: "#bd8a18", bottom: "#3a4660", shoes: "#2b2a2e", wear: "coat", beard: true, hat: "beanie", hatC: "#a8433a", wide: 1.12, size: 1.04 };
/** The copy. Same man, drained: no hat, hair flat with water, skin gone cold. */
export const DROWNED: Look = { ...DAD, skin: "#a9b7ab", sh: "#77897f", hair: "#2a221f", hat: "none", top: "#cfa42f", topSh: "#94751c" };
export const MOM: Look = { skin: "#ecc0a0", sh: "#c39272", hair: "#8a3f2a", hairStyle: "bun", top: "#8c4a5e", topSh: "#6b3446", bottom: "#6b3446", shoes: "#3b2a2c", wear: "dress", size: 0.97 };
export const MOM_WET: Look = { ...MOM, skin: "#b9c2b4", sh: "#86958a", hair: "#4a231c", hairStyle: "long", top: "#6e4150", topSh: "#4c2a38", barefoot: true };
export const WALT: Look = { skin: "#dba888", sh: "#b07d60", hair: "#e6e3dc", hairStyle: "short", top: "#55624a", topSh: "#3d4735", bottom: "#4b4136", shoes: "#2a221c", wear: "coat", beard: true, old: true, glasses: true, hat: "cap", hatC: "#394a5e", size: 0.95 };
export const BROTHER: Look = { skin: "#a6b8b0", sh: "#738880", hair: "#1f1d22", hairStyle: "short", top: "#34435c", topSh: "#243046", bottom: "#2a2f3c", shoes: "#1c1a1f", wear: "shirt", size: 0.98 };

/** Give this to Person as f to keep their eyes shut. */
export const SHUT = 97 - Math.round(rnd(13) * 60) + 1;

/** Drops running off something wet. */
export const Drips: React.FC<{ x: number; y: number; w: number; h: number; n?: number; f: number; c?: string }> = ({ x, y, w, h, n = 9, f, c = "#a9d3e0" }) => <g>{Array.from({ length: n }, (_, i) => { const T = 26 + rnd(i) * 34, u = ((f + rnd(i + 5) * T) % T) / T, px = x + (rnd(i + 9) - 0.5) * w; return <path key={i} transform={`translate(${px},${y + u * u * h}) scale(${0.7 + rnd(i + 3) * 0.7})`} d="M0,-14C6,-3 8,2 8,6A8,8 0 1 1 -8,6C-8,2 -6,-3 0,-14Z" fill={c} stroke={THEME.ink} strokeWidth={2.5} opacity={u < 0.1 ? u * 10 : 0.95} />; })}</g>;
export const Puddle: React.FC<{ x: number; y: number; r: number; f: number }> = ({ x, y, r, f }) => <g><ellipse cx={x} cy={y} rx={r} ry={r * 0.17} fill="#5d8ba0" opacity={0.75} stroke={THEME.ink} strokeWidth={4} /><ellipse cx={x - r * 0.2} cy={y - r * 0.03} rx={r * 0.55} ry={r * 0.06} fill="#bfe2ea" opacity={0.5} />{[0, 1].map((i) => { const u = ((f + i * 22) % 44) / 44; return <ellipse key={i} cx={x + r * 0.25} cy={y} rx={r * 0.55 * u} ry={r * 0.09 * u} fill="none" stroke="#d8f0f4" strokeWidth={3} opacity={1 - u} />; })}</g>;
export const Weed: React.FC<{ x: number; y: number; l: number; f: number; s?: number }> = ({ x, y, l, f, s = 1 }) => <g transform={`translate(${x},${y}) scale(${s})`}><P d={`M0,0C${20 + Math.sin(f * 0.06) * 6},${l * 0.3} ${-22},${l * 0.6} ${Math.sin(f * 0.05) * 12},${l}`} s="#3f5a34" w={12} />{[0.25, 0.45, 0.65, 0.85].map((u, i) => <P key={u} d={`M${i % 2 ? -4 : 6},${l * u}q${i % 2 ? -28 : 28},-4 ${i % 2 ? -34 : 34},20q${i % 2 ? 22 : -22},6 ${i % 2 ? 34 : -34},-20Z`} f="#52733f" w={3.5} />)}</g>;

/** Someone the sea sent back. */
export const Wet: React.FC<React.ComponentProps<typeof Person> & { weed?: boolean; puddle?: number }> = ({ weed = true, puddle = 150, ...p }) => { const { x = 0, y = 0, s = 1, f = 0 } = p; return <>{puddle > 0 && <Puddle x={x} y={y + 6} r={puddle * s} f={f} />}<Person feel="blank" blink={false} {...p} />{weed && <><Weed x={x - 52 * s} y={y - 500 * s} l={150} s={s} f={f} /><Weed x={x + 60 * s} y={y - 470 * s} l={90} s={s} f={f + 30} /></>}<Drips x={x} y={y - 330 * s} w={190 * s} h={330 * s} f={f} n={8} /></>; };

/** Two people holding each other: the child's ear is on the grown-up's chest. x,y: the grown-up's feet. */
export const Hug: React.FC<{ adult: Look; x: number; y: number; s: number; f: number; feel?: Feel; kidFeel?: Feel; jaw?: number; shut?: boolean; look?: Pt; kidLook?: Pt; tilt?: number; turn?: number; kid?: Look; wet?: boolean; near?: number; kidTilt?: number; dark?: number }> = ({ adult, x, y, s, f, feel = "blank", kidFeel = "worry", jaw = 0, shut, look, kidLook, tilt = 0, turn = 0.3, kid = BOY_PJ, wet = true, near = 1, kidTilt = 8, dark = 0 }) => {
  const kx = x - (84 + (1 - near) * 260) * s;
  return <g>
    <g style={dark ? { filter: `brightness(${1 - dark})` } : undefined}><Person k={adult} x={x} y={y} s={s} dir={-1} f={f} pose={near > 0.6 ? { ...POSE.stand, armR: [16, 34], armL: [12, 30], lean: 3 } : POSE.stand} feel={feel} jaw={jaw} look={look} tilt={tilt} turn={turn} blink={!wet && !dark} shadow={false} /></g>
    {wet && <Weed x={x + 66 * s} y={y - 500 * s} l={130} s={s} f={f} />}
    <Person k={kid} x={kx} y={y - 40 * s} s={s} dir={1} f={shut ? SHUT : f + 20} pose={{ ...POSE.hug, armR: [70, 88], armL: [66, 90] }} feel={kidFeel} turn={0.35} look={kidLook} tilt={kidTilt} shadow={false} />
    {near > 0.8 && <><Tube p={[[x + 66 * s, y - 462 * s], [x + 84 * s, y - 330 * s], [x - 150 * s, y - 268 * s]]} w={44 * s} c={adult.top} sh={adult.topSh} /><g transform={`translate(${x - 158 * s},${y - 266 * s}) scale(${s})`}><P d="M22,-22C-10,-30 -46,-22 -50,-6C-52,8 -30,8 -28,8C-46,14 -40,28 -22,26C0,28 18,24 24,16Z" f={adult.skin} w={5} /><P d="M-28,8L-6,6" s={adult.sh} w={4} /></g></>}
    {wet && <Drips x={x} y={y - 420 * s} w={170 * s} h={420 * s} f={f} n={10} />}
  </g>;
};

/** Seen from behind, talking to the wall. twist 0..1 turns the head further than a head should go. */
export const FromBehind: React.FC<{ x: number; y: number; s: number; f: number; twist?: number; nod?: number }> = ({ x, y, s, f, twist = 0, nod = 0 }) => { const D = DROWNED; return <g transform={`translate(${x},${y}) scale(${s})`}>
  {[-1, 1].map((q) => <g key={q}><Tube p={[[q * 34, -280], [q * 34, -20]]} w={46} c={D.bottom} /><P d={`M${q * 34 - 30},-30h60v32h-60Z`} f={D.shoes} /></g>)}
  {[-1, 1].map((q) => <g key={q}><Tube p={[[q * 78, -468], [q * 104, -340], [q * 96, -214]]} w={42} c={D.top} sh={D.topSh} /><P d={`M${q * 96 - 16},-216q-2,46 16,48q18,-2 16,-48Z`} f={D.skin} w={5} /></g>)}
  <P d="M-92,-486C-60,-520 60,-520 92,-486C112,-400 104,-280 118,-168Q0,-140 -118,-168C-104,-280 -112,-400 -92,-486Z" f={D.top} /><path d="M-90,-480C-110,-400 -102,-280 -114,-172L-70,-160C-66,-280 -72,-400 -62,-492Z" fill={D.topSh} opacity={0.8} /><P d="M0,-500V-158M-70,-330q70,26 140,0" s={D.topSh} w={6} />
  <g transform={`translate(0,-596) rotate(${nod})`}>{twist < 0.5 ? <g transform={`scale(${1 - twist * 0.3},1)`}><P d="M-92,-30C-104,40 -70,100 0,104C70,100 104,40 92,-30Z" f={D.sh} /><P d="M-100,-20C-122,-140 -50,-156 0,-154C50,-156 122,-140 100,-20C104,40 70,76 46,72L30,92L10,72L-8,96L-26,72L-48,86L-60,64C-88,50 -104,20 -100,-20Z" f={D.hair} />{[-50, -10, 34].map((q) => <P key={q} d={`M${q},-130q-14,90 0,180`} s="#4a3d38" w={5} />)}{twist > 0.2 && <P d="M84,-24C116,-34 118,30 84,24Z" f={D.sh} w={5} />}</g> : <Head k={D} feel="blank" turn={1.6 - twist * 1.5} blink={false} f={f} />}</g>
  <P d={`M-74,-508Q0,-${540 - Math.abs(nod)} 74,-508Q40,-470 0,-468Q-40,-470 -74,-508Z`} f={D.topSh} /><Weed x={-40} y={-500} l={170} f={f} /><Drips x={0} y={-300} w={210} h={300} f={f} n={9} />
</g>; };

/** The face it stops pretending with. open 0..1. Centre 0,0, about 200 wide before s. */
export const Maw: React.FC<{ k: Look; x: number; y: number; s: number; open: number; f: number; r?: number }> = ({ k, x, y, s, open, f, r = 0 }) => { const j = open * 118, T = 13;
  return <g transform={`translate(${x},${y}) rotate(${r}) scale(${s})`}>
    <Head k={{ ...k, beard: false }} feel="blank" turn={0} jaw={open * 4.4} f={f} blink={false} />
    {[-38, 38].map((q) => <g key={q}><ellipse cx={q} cy={-12} rx={24 + open * 3} ry={24 + open * 8} fill="#10141a" stroke={THEME.ink} strokeWidth={4} /><circle cx={q} cy={-12} r={4 + open * 2} fill="#e9f6f2" /></g>)}
    <P d={`M${-34 - open * 26},${42 - open * 6}C-20,${30 - open * 12} 20,${30 - open * 12} ${34 + open * 26},${42 - open * 6}C${44 + open * 26},${70 + j * 0.6} 30,${84 + j} 0,${86 + j}C-30,${84 + j} ${-44 - open * 26},${70 + j * 0.6} ${-34 - open * 26},${42 - open * 6}Z`} f="#06090d" w={5} />
    {open > 0.12 && <><path d={`M-30,${64 + j * 0.5}C-16,${50 + j * 0.45} 16,${50 + j * 0.45} 30,${64 + j * 0.5}L${40 + open * 20},${900 + j}H${-40 - open * 20}Z`} fill="#5f98ab" opacity={0.86} stroke={THEME.ink} strokeWidth={4} />{Array.from({ length: 6 }, (_, i) => <path key={i} d={`M${-26 + i * 10},${70 + j * 0.5 + ((f * 23 + i * 60) % 420)}v60`} stroke="#d6f0f4" strokeWidth={4} strokeLinecap="round" opacity={0.8} />)}</>}
    {Array.from({ length: T }, (_, i) => { const u = (i / (T - 1) - 0.5) * 2, X = u * (32 + open * 22), Y = 36 - open * 10 + u * u * 8, L = (13 + rnd(i) * 12) * open; return <g key={i}><path d={`M${X - 3.6},${Y}L${X + (rnd(i + 4) - 0.5) * 6},${Y + L}L${X + 3.6},${Y}Z`} fill="#e7eadb" stroke={THEME.ink} strokeWidth={1.4} /><path d={`M${X * 0.8 - 3.4},${82 + j - u * u * 22}L${X * 0.8},${82 + j - u * u * 22 - L * 0.9}L${X * 0.8 + 3.4},${82 + j - u * u * 22}Z`} fill="#e7eadb" stroke={THEME.ink} strokeWidth={1.4} /></g>; })}
  </g>; };
export const Radio: React.FC<{ on?: number }> = ({ on = 1 }) => <g><P d="M-30,-70H34V74H-30Z" f="#2f3a3a" /><P d="M16,-70V-168" w={9} /><P d="M-18,-54H22V-26H-18Z" f={on ? "#ff9d3b" : "#4a4f45"} w={4} />{[0, 1, 2, 3].map((i) => <P key={i} d={`M-16,${-6 + i * 14}H20`} s="#0f1516" w={5} />)}<P d="M-36,-40v44" s="#d9443a" w={9} /></g>;
export const Torch: React.FC<{ beam?: number }> = ({ beam = 0 }) => <g transform="translate(0,18)">{beam > 0 && <path d={`M30,-8L${beam},-${beam * 0.32}V${beam * 0.32}L30,8Z`} fill="#fff0bd" opacity={0.3} />}<P d="M-34,-9H20V9H-34Z" f="#5f6a72" w={5} /><P d="M20,-14L38,-18V18L20,14Z" f="#d9a13b" w={5} /></g>;
export type { Pose };
export { ease, mix };
