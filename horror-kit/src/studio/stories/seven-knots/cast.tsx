import React from "react";
import { P, Pt, rnd, THEME, Tube } from "../../engine";
import { Feel, Head, Look } from "../../rig";

export const GIRL: Look = { skin: "#c98f66", sh: "#a06a47", hair: "#2a1a18", hairStyle: "ponytail", top: "#d9a13b", topSh: "#b27c25", bottom: "#4a6a86", shoes: "#8a3b34", wear: "overalls", child: true };
export const GRANDMA: Look = { skin: "#bd855f", sh: "#91603f", hair: "#b9b4ac", hairStyle: "braids", top: "#5b3a63", topSh: "#432a4b", bottom: "#432a4b", shoes: "#2c2024", wear: "shawl", trim: "#a8433a", old: true, mole: true, size: 0.92 };
export const GRANDMA_DRESS: Look = { ...GRANDMA, wear: "apron", trim: "#d9c9a4" };
export const CLERK: Look = { skin: "#d6a682", sh: "#ad7b58", hair: "#5a2f22", hairStyle: "curly", top: "#3f7568", topSh: "#2c554b", bottom: "#333", shoes: "#222", wear: "shirt", glasses: true, wide: 1.12, size: 0.97 };
export const MAN: Look = { skin: "#a8704b", sh: "#7d4f33", hair: "#241a18", hairStyle: "short", top: "#6b5640", topSh: "#4d3d2c", bottom: "#38405a", shoes: "#2a1d15", wear: "coat", hat: "cowboy", beard: true };

const Feather: React.FC<{ x: number; y: number; r: number; l: number; w: number; c: string }> = ({ x, y, r, l, w, c }) => <g transform={`translate(${x},${y}) rotate(${r})`}><P d={`M0,0C${w},${l * 0.25} ${w * 0.8},${l * 0.8} 0,${l}C${-w * 0.8},${l * 0.8} ${-w},${l * 0.25} 0,0Z`} f={c} w={4} /><P d={`M0,${l * 0.12}V${l * 0.86}M0,${l * 0.4}l${w * 0.4},${l * 0.1}M0,${l * 0.6}l${-w * 0.4},${l * 0.1}`} s="#00000055" w={3} /></g>;

/** La Lechuza: talons at 0,0, about 620 tall. She has Grandma's face, mole included. wing 0 folded .. 1 spread. */
export const Lechuza: React.FC<{ x?: number; y?: number; s?: number; wing?: number; jaw?: number; feel?: Feel; turn?: number; tilt?: number; look?: Pt; dark?: number; f?: number; dir?: 1 | -1; tail?: boolean }> = ({ x = 0, y = 0, s = 1, tail = true, wing = 0, jaw = 0, feel = "blank", turn = 0, tilt = 0, look, dark = 0, f = 0, dir = 1 }) => {
  const br = Math.sin(f * 0.07) * 4, C = ["#8a745c", "#9f8a70", "#6f5b48", "#b7a58b"], face: Look = { ...GRANDMA, skin: "#a89d8c", sh: "#7a7062", hair: "#8d8678", hairStyle: "bald" };
  const W = (q: 1 | -1) => { const a = 12 + wing * 92; return <g transform={`translate(${q * 104},-400) scale(${q},1) rotate(${-a + 6 + Math.sin(f * 0.09) * 3 * wing})`}>{Array.from({ length: 9 }, (_, i) => <Feather key={i} x={6 + i * wing * 34} y={i * (wing * 4 + 6)} r={(4 - i) * (3 + wing * 7)} l={290 + Math.sin(i * 0.5) * 90 * (0.5 + wing)} w={38} c={C[i % 3]} />)}{Array.from({ length: 6 }, (_, i) => <Feather key={"b" + i} x={i * wing * 40 - 4} y={-12} r={(3 - i) * (4 + wing * 5)} l={150} w={32} c={C[(i + 1) % 4]} />)}</g>; };
  return (
    <g transform={`translate(${x},${y}) scale(${s * dir},${s})`} style={dark ? { filter: `brightness(${1 - dark})` } : undefined}>
      {W(-1)}{W(1)}
      {[-1, 1].map((q) => <g key={q}><Tube p={[[q * 46, -90], [q * 50, -10]]} w={30} c="#a88a4c" />{[-26, 0, 26].map((d) => <P key={d} d={`M${q * 50 + d * 0.5 - 9},-14C${q * 50 + d - 12},14 ${q * 50 + d - 4},30 ${q * 50 + d * 1.3},${44}C${q * 50 + d + 10},24 ${q * 50 + d + 8},4 ${q * 50 + d * 0.5 + 9},-14Z`} f="#2a2024" w={4} />)}</g>)}
      {tail && [-2, -1, 0, 1, 2].map((i) => <Feather key={i} x={i * 24} y={-130} r={-i * 8} l={210} w={30} c={C[Math.abs(i)]} />)}
      <P d={`M-128,-330C-150,-190 -104,-70 0,-56C104,-70 150,-190 128,-330C116,${-450 - br} -116,${-450 - br} -128,-330Z`} f="#a08b70" />
      {Array.from({ length: 34 }, (_, i) => { const row = Math.floor(i / 7), col = (i % 7) - 3, px = col * 34 + (row % 2) * 17, py = -372 + row * 58; return Math.abs(px) < 116 - row * 6 ? <P key={i} d={`M${px - 17},${py}q17,40 34,0`} f={C[(i * 3) % 4]} w={4} /> : null; })}
      <g transform={`translate(${turn * 12},${-500 - br}) rotate(${tilt})`}>
        {/* ragged ruff around an old woman's face */}
        {Array.from({ length: 26 }, (_, i) => { const a = (i / 26) * 360, r = a * (Math.PI / 180); return <Feather key={i} x={Math.sin(r) * 84} y={-Math.cos(r) * 88} r={a + 180} l={74 + rnd(i) * 26} w={24} c={C[i % 4]} />; })}
        <P d="M-118,-20C-126,-130 -50,-150 0,-104C50,-150 126,-130 118,-20C112,70 60,116 0,132C-60,116 -112,70 -118,-20Z" f="#c9bda6" w={5} />
        {Array.from({ length: 18 }, (_, i) => { const a = (i / 18) * Math.PI * 2; return <P key={i} d={`M${Math.sin(a) * 88},${Math.cos(a) * 92}L${Math.sin(a) * 110},${Math.cos(a) * 112}`} s="#8d7f69" w={4} />; })}
        <g transform="scale(.92)"><Head k={face} feel={feel} turn={turn} jaw={jaw} look={look} blink={false} f={f} /></g>
        {[-1, 1].map((q) => <P key={q} d={`M${q * 60},-104C${q * 84},-170 ${q * 116},-190 ${q * 128},-214C${q * 128},-160 ${q * 116},-120 ${q * 96},-86Z`} f={C[2]} />)}
      </g>
    </g>
  );
};
/** Only her eyes, for when she is a shape in the dark. */
export const Eyes: React.FC<{ x: number; y: number; s?: number; f: number }> = ({ x, y, s = 1, f }) => { const sh = f % 88 < 5 ? 0.08 : 1; return <g transform={`translate(${x},${y}) scale(${s},${s * sh})`}>{[-1, 1].map((q) => <g key={q}><circle cx={q * 26} cy={0} r={30} fill="#ffcf6b" opacity={0.18} /><circle cx={q * 26} cy={0} r={13} fill="#ffe3a0" /><circle cx={q * 26} cy={0} r={5} fill={THEME.ink} /></g>)}</g>; };
/** The rope. n = knots tied (can be fractional while one is being pulled tight). */
export const Rope: React.FC<{ n: number; len?: number; w?: number }> = ({ n, len = 1000, w = 34 }) => { const gap = len / 8; return <g><Tube p={[[0, 0], [6, len * 0.5], [0, len]]} w={w} c="#c9a468" sh="#9a7842" />{Array.from({ length: Math.floor(len / 26) }, (_, i) => <P key={i} d={`M${-w / 2 + 3},${i * 26 + 16}l${w - 6},-13`} s="#8f6f3c" w={4} />)}{Array.from({ length: Math.ceil(n) }, (_, i) => { const k = Math.min(1, n - i), y = gap * (i + 1); return <g key={i} transform={`translate(3,${y}) scale(${1.9 - k * 0.9},${1.9 - k * 0.9}) rotate(${(1 - k) * 40})`} opacity={Math.min(1, k * 3)}><P d={`M${-w * 0.95},-8C${-w},-${w * 0.95} ${w},-${w * 0.95} ${w * 0.95},-2C${w * 1.05},${w * 0.95} ${-w * 1.05},${w * 0.95} ${-w * 0.95},-8Z`} f="#d6b277" /><P d={`M${-w * 0.8},8Q0,${-w * 0.7} ${w * 0.8},-10M${-w * 0.6},${w * 0.5}Q0,${-2} ${w * 0.85},8`} s="#8f6f3c" w={6} /></g>; })}{[-9, 0, 9].map((d) => <P key={d} d={`M${d * 0.6},${len}l${d},34`} s="#c9a468" w={6} />)}</g>; };
