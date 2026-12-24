// The four shots. Each gets the global frame so timing matches the audio.
import React from "react";
import { interpolate, spring, useCurrentFrame } from "remotion";
import timing from "./timing.json";
import { Boil, INK, KidHand, Limb, P, Pencil, poly, Pt } from "./kit";
import { QuillArm, QuillHand, QuillHead, QuillTorso } from "./Quill";

const lerp = (f: number, a: number[], b: number[]) => interpolate(f, a, b, { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
const pop = (f: number, at: number, damping = 9, stiffness = 170) => spring({ frame: f - at, fps: 30, config: { damping, stiffness, mass: 0.6 } });
const jawAt = (f: number) => timing.jaw[Math.min(f, timing.jaw.length - 1)] ?? 0;

const Defs: React.FC = () => (
  <defs>
    <Boil id="boil" amt={12} /><Boil id="bg" amt={11} still />
    <radialGradient id="lens"><stop offset="0" stopColor="#fff0b8" /><stop offset="0.6" stopColor="#d9bd6a" /><stop offset="1" stopColor="#7a6430" /></radialGradient>
    <radialGradient id="warm"><stop offset="0" stopColor="#ffc56b" stopOpacity="0.85" /><stop offset="0.35" stopColor="#f0a24a" stopOpacity="0.35" /><stop offset="1" stopColor="#f0a24a" stopOpacity="0" /></radialGradient>
    <linearGradient id="hall" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#8a5a2a" /><stop offset="0.5" stopColor="#d99a4a" /><stop offset="1" stopColor="#a86c30" /></linearGradient>
    <linearGradient id="spill" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#ffb85e" stopOpacity="0.55" /><stop offset="1" stopColor="#ffb85e" stopOpacity="0" /></linearGradient>
    <linearGradient id="loom" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#05030a" stopOpacity="0.95" /><stop offset="1" stopColor="#05030a" stopOpacity="0" /></linearGradient>
  </defs>
);

/** SVG stage with a slow push-in and slight handheld sway. */
const Stage: React.FC<{ from: number; to: number; z0: number; z1: number; cx?: number; cy?: number; shake?: number; children: React.ReactNode }> = ({ from, to, z0, z1, cx = 540, cy = 900, shake = 0, children }) => {
  const f = useCurrentFrame();
  const z = lerp(f, [from, to], [z0, z1]);
  const x = Math.sin(f * 0.055) * 6 + Math.sin(f * 0.13) * 2.5 + Math.sin(f * 2.4) * shake;
  const y = Math.cos(f * 0.047) * 7 + Math.cos(f * 2.9) * shake;
  return (
    <svg width={1080} height={1920} viewBox="0 0 1080 1920" style={{ position: "absolute", background: "#0b090c" }}>
      <Defs />
      <g transform={`translate(${cx + x},${cy + y}) scale(${z}) translate(${-cx},${-cy})`}>{children}</g>
    </svg>
  );
};

const Books: React.FC<{ x: number; y: number; w: number; seed: number }> = ({ x, y, w, seed }) => {
  const c = ["#6d2f2a", "#3d5a52", "#8a6a2e", "#3a3f63", "#70503a"];
  const out = []; let px = x, i = seed;
  while (px < x + w - 22) { const bw = 18 + ((i * 7) % 5) * 4, h = 78 + ((i * 13) % 4) * 11; out.push(<P key={px} d={`M${px},${y}h${bw}v${-h}h${-bw}Z`} f={c[i % 5]} w={5} />); px += bw + 2; i++; }
  return <>{out}</>;
};

/** Bedroom, one-point perspective. */
const Room: React.FC<{ wall?: string; door?: boolean }> = ({ wall = "#40405a", door }) => {
  const L = 150, R = 930, T = 330, B = 1130;
  return (
    <g filter="url(#bg)">
      <P d={poly([[-200, -200], [1280, -200], [R, T], [L, T]])} f="#24222f" />
      <P d={poly([[-200, -200], [L, T], [L, B], [-200, 1560]])} f="#2f2e42" />
      <P d={poly([[1280, -200], [R, T], [R, B], [1280, 1560]])} f="#2a293c" />
      <P d={poly([[-200, 1560], [L, B], [R, B], [1280, 1560], [1280, 2100], [-200, 2100]])} f="#4a3022" />
      <P d={`M${L},${T}H${R}V${B}H${L}Z`} f={wall} />
      {Array.from({ length: 13 }, (_, i) => <path key={i} d={`M${L + 30 + i * 60},${T}V${B}`} stroke="#35354c" strokeWidth={16} />)}
      {Array.from({ length: 15 }, (_, i) => <P key={i} d={`M${L + i * 56},${B}L${540 + (L + i * 56 - 540) * 2.7},2100`} s="#2a1810" w={6} />)}
      <P d={poly([[-200, 1560], [L, B], [L, B - 40], [-200, 1470]])} f="#5a3d28" w={7} />
      <P d={poly([[1280, 1560], [R, B], [R, B - 40], [1280, 1470]])} f="#4c3322" w={7} />
      <P d={`M${L},${B - 40}H${R}V${B}H${L}Z`} f="#5a3d28" w={7} />
      {door && <P d="M372,452H748V1130H372Z" f="#6a4529" w={11} />}
    </g>
  );
};

const Desk: React.FC<{ y: number }> = ({ y }) => (
  <g filter="url(#bg)">
    <P d={`M-100,${y}H1180V2100H-100Z`} f="#6b4426" w={12} />
    <path d={`M-100,${y + 8}H1180V${y + 34}H-100Z`} fill="#8d5d34" />
    {[90, 170, 262, 340].map((d, i) => <P key={d} d={`M${-80 + i * 90},${y + d}q300,${i % 2 ? 22 : -18} 620,4t700,0`} s="#4d2f19" w={6} />)}
  </g>
);

/* 1. The arrival */
export const Shot1: React.FC = () => {
  const f = useCurrentFrame();
  const open = lerp(f, [0, 26], [0.35, 1]);
  const tilt = 6 + pop(f, 58, 7, 220) * 20;
  const wave = f > 30 && f < 58 ? Math.sin((f - 30) * 0.75) * 16 : 0;
  return (
    <Stage from={0} to={90} z0={1} z1={1.09} cy={800}>
      <Room door />
      <g filter="url(#bg)">
        <P d="M398,480H722V1130H398Z" f="url(#hall)" />
        <P d="M430,1130V980H690V1130" s="#7a4c20" w={6} />
        {/* alphabet chart, bookshelf */}
        <P d="M196,560H338V760H196Z" f="#b9a97e" w={8} />
        <text x={267} y={640} fontFamily="Hand" fontSize={62} textAnchor="middle" fill="#6d2f2a">A B</text>
        <text x={267} y={720} fontFamily="Hand" fontSize={62} textAnchor="middle" fill="#3d5a52">C ?</text>
        <P d="M782,560H912V1120H782Z" f="#3a2417" w={9} />
        {[690, 830, 970, 1106].map((y, i) => <g key={y}><Books x={792} y={y} w={112} seed={i * 3 + 1} /><P d={`M782,${y + 4}H912`} w={12} s="#5f3d24" /></g>)}
      </g>
      <path d="M398,1130H722L960,1720H120Z" fill="url(#spill)" />
      <g filter="url(#bg)"><ellipse cx={540} cy={1330} rx={330} ry={92} fill="#5e2a2c" stroke={INK} strokeWidth={9} /><ellipse cx={540} cy={1330} rx={262} ry={66} fill="none" stroke="#b08a42" strokeWidth={9} /></g>
      {/* she is too tall for the door, so she stoops through it */}
      <g filter="url(#boil)">
        <ellipse cx={560} cy={1168} rx={170} ry={26} fill="#0b0705" opacity={0.6} />
        <g transform="translate(560,1150) scale(.56)">
          <P d="M-60,-10l-46,34h86l6,-40ZM60,-10l46,34h-86l-6,-40Z" f="#2a1712" w={9} />
          <g transform="translate(0,-890)"><QuillArm pts={[[160, 120], [260, 380], [214, 640]]} /><g transform="translate(212,664) rotate(8)"><QuillHand spread={0.6} len={170} /></g><QuillTorso long /></g>
        </g>
        <g transform={`translate(556,618) rotate(${tilt}) translate(0,-86) scale(.52)`}><QuillHead jaw={0.05} look={[-10, 16]} glow={0.9} blink={f > 44 && f < 49 ? 1 : 0} /></g>
      </g>
      {/* open door */}
      <g filter="url(#bg)">
        <P d={poly([[396, 478], [396, 1132], [396 - 190 * open, 1132 + 118 * open], [396 - 190 * open, 478 - 62 * open]])} f="#7a5030" w={11} />
        <P d={poly([[396 - 40 * open, 540], [396 - 40 * open, 780], [396 - 150 * open, 800], [396 - 150 * open, 516]])} f="#66412a" w={7} />
        <P d={poly([[396 - 40 * open, 850], [396 - 40 * open, 1080], [396 - 150 * open, 1132], [396 - 150 * open, 868]])} f="#66412a" w={7} />
        <circle cx={396 - 168 * open} cy={850} r={14} fill="#c99a3c" stroke={INK} strokeWidth={6} />
      </g>
      {/* waving arm reaches past the door */}
      <g filter="url(#boil)">
        <g transform="translate(560,650) scale(.56)">
          <QuillArm pts={[[-168, 120], [-400, 330], [-470, -30]]} />
          <g transform={`translate(-472,-50) rotate(${180 + wave})`}><QuillHand spread={1.25} len={180} /></g>
        </g>
      </g>
      <circle cx={560} cy={820} r={620} fill="url(#warm)" opacity={0.5} />
      <Desk y={1600} />
      <g filter="url(#boil)">
        <P d="M330,1690L700,1668L742,1930L300,1930Z" f="#d6cba8" w={8} />
        {[1740, 1790, 1840].map((y) => <P key={y} d={`M380,${y}L660,${y - 14}`} s="#8a8fa8" w={5} />)}
        <g transform="translate(238,1720) rotate(10)"><KidHand /></g>
        <g transform={`translate(850,1720) rotate(${-10 + pop(f, 60) * -6})`}><KidHand flip curl={pop(f, 60) * 0.7} /></g>
      </g>
    </Stage>
  );
};

/* 2. Across the desk */
export const Shot2: React.FC = () => {
  const f = useCurrentFrame();
  const j = jawAt(f);
  const lift = [0, 1, 2, 3].map((i) => { const at = 166.5 + i * 2.4; return f < at - 7 ? 0 : f < at ? 1 : 0; });
  const tilt = -4 + pop(f, 134, 7, 240) * 17;
  const lean = pop(f, 134, 9, 160) * 40;
  const arm = (s: number): Pt[] => [[540 + s * 210, 1130], [540 + s * 452, 760 + Math.sin(f * 0.08) * 6], [540 + s * 330, 1420]];
  return (
    <Stage from={90} to={198} z0={1.02} z1={1.13} cy={860}>
      <g filter="url(#bg)">
        <path d="M-200,-200H1280V2100H-200Z" fill="#2b2a3d" />
        {Array.from({ length: 14 }, (_, i) => <path key={i} d={`M${-60 + i * 92},-200V1700`} stroke="#242336" strokeWidth={26} />)}
        <P d="M70,190H390V640H70Z" f="#4e3524" w={11} /><P d="M100,220H360V610H100Z" f="#14203e" w={9} />
        <circle cx={284} cy={330} r={46} fill="#d9d6bd" /><circle cx={304} cy={318} r={40} fill="#14203e" />
        {[[140, 280], [180, 470], [320, 520], [130, 560]].map(([x, y]) => <circle key={x} cx={x} cy={y} r={5} fill="#c9c9b8" />)}
        <P d="M230,220V610M100,415H360" w={12} s="#4e3524" />
        <P d="M770,230H990V520H770Z" f="#4a4a3c" w={9} />
        <circle cx={880} cy={375} r={84} fill="#c3b88f" stroke={INK} strokeWidth={9} /><P d="M880,375V312M880,375L880,325" w={10} /><P d="M880,375L868,322" w={7} />
      </g>
      <g filter="url(#boil)">
        <g transform={`translate(540,${1040 + lean * 0.3})`}><g transform="scale(1.24)"><QuillTorso /></g></g>
        {[-1, 1].map((s) => <QuillArm key={s} pts={arm(s)} w={62} />)}
        <g transform={`translate(${540},${960 + lean}) rotate(${tilt}) translate(0,-250) scale(1.16)`}>
          <QuillHead jaw={j * 0.75} look={[0, 14 + lean * 0.2]} glow={0.85} blink={f >= 112 && f < 117 ? 1 : 0} />
        </g>
      </g>
      <Desk y={1540} />
      <circle cx={540} cy={1640} r={900} fill="url(#warm)" opacity={0.62} />
      <g filter="url(#boil)">
        {[-1, 1].map((s) => <g key={s} transform={`translate(${540 + s * 330},1440) scale(${s * 1.1},1.1) rotate(${-4})`}><QuillHand lift={s > 0 ? lift : [0, 0, 0, 0]} len={180} /></g>)}
        <P d="M380,1716L690,1716L726,1960L346,1960Z" f="#d6cba8" w={8} />
        <g transform="translate(250,1830) rotate(12)"><KidHand curl={0.5} /></g>
        <g transform="translate(832,1830) rotate(-12)"><KidHand flip curl={0.5} /></g>
      </g>
    </Stage>
  );
};

/* 3. The question */
export const Shot3: React.FC = () => {
  const f = useCurrentFrame();
  const inn = pop(f, 244, 12, 190);
  const tap = [258.6, 267.6, 276.6].reduce((a, t) => a + (f > t - 5 && f < t ? 1 : 0), 0);
  const kidX = f < 222 ? Math.sin(f * 1.5) * 9 : 0;
  const back = lerp(f, [222, 236], [0, 1]);
  const loom = lerp(f, [205, 262], [0, 1]);
  return (
    <Stage from={198} to={291} z0={1} z1={1.16} cx={560} cy={1050} shake={f > 258 ? 1.2 : 0}>
      <g filter="url(#bg)">
        <path d="M-200,-200H1280V2100H-200Z" fill="#6b4426" />
        {Array.from({ length: 11 }, (_, i) => <P key={i} d={`M-200,${-60 + i * 200}q400,${i % 2 ? 30 : -26} 800,6t760,0`} s="#4d2f19" w={7} />)}
        <g transform="translate(940,360) rotate(24)"><P d="M-60,-40H60V50H-60Z" f="#b66a6a" w={9} /><P d="M-60,10H60" w={7} /></g>
      </g>
      <g filter="url(#boil)">
        <g transform="translate(540,900) rotate(-3)">
          <path d="M-392,-622H424V690H-392Z" fill="#1d0f07" opacity={0.5} />
          <P d="M-410,-650H410V660H-410Z" f="#ddd2ae" w={10} />
          {Array.from({ length: 12 }, (_, i) => <path key={i} d={`M-400,${-470 + i * 95}H400`} stroke="#a3a9bd" strokeWidth={4} opacity={0.7} />)}
          <path d="M-310,-640V650" stroke="#b0564e" strokeWidth={5} opacity={0.6} />
          <g fontFamily="Hand" fill="#28202a">
            <text x={-286} y={-545} fontSize={64}>Name: <tspan fill="#33508c">Sam</tspan></text>
            <text x={-286} y={-385} fontSize={70}>1.  2 + 2 = <tspan fill="#33508c">4</tspan></text>
            <text x={-286} y={-195} fontSize={70}>2.  3 x 3 = <tspan fill="#33508c">9</tspan></text>
            <text x={-286} y={-5} fontSize={70} fill="#8f1f1c">3.  Who is</text>
            <text x={-206} y={90} fontSize={70} fill="#8f1f1c">behind you?</text>
          </g>
          <P d="M-200,212H300" s="#28202a" w={9} />
        </g>
      </g>
      <path d="M-200,-200H1280V1700H-200Z" fill="url(#loom)" opacity={loom * 0.72} />
      <g filter="url(#boil)">
        <g transform={`translate(${800 + kidX + back * 150},${1000 + Math.abs(kidX) * 0.6 + back * 640})`}>
          <g transform="translate(-62,-30) rotate(42) translate(0,-190)"><Pencil len={230} w={28} /></g>
          <g transform="rotate(-30)"><KidHand flip curl={1.1} /></g>
        </g>
        <g transform={`translate(${250 - back * 30},${1640 + back * 60}) rotate(14)`}><KidHand curl={back * 0.6} /></g>
        {/* her arm comes over your shoulder */}
        <g transform={`translate(0,${-1150 * (1 - inn) - tap * 34})`}>
          <Limb pts={[[180, -220], [250, 330], [470, 820]]} w={64} c="#b9ae93" shade="#8d8269" />
          <Limb pts={[[160, -300], [218, 180]]} w={104} c="#23403f" shade="#182d2e" />
          <g transform="translate(478,850) rotate(-14) scale(1.1)">
            <g transform="translate(-40,20) rotate(34)"><Pencil len={120} w={30} /></g>
            <g transform="translate(46,10) rotate(-34)"><Pencil len={118} w={30} /></g>
            <g transform="translate(22,24) rotate(-18)"><Pencil len={150} w={30} /></g>
            <g transform="translate(-8,30) rotate(6)"><Pencil len={236} w={32} /></g>
            <P d="M-62,-34C-82,20 -66,62 -34,62C-6,78 24,74 40,58C72,52 74,10 52,-34C20,-58 -34,-58 -62,-34Z" f="#b9ae93" w={9} />
            {[-40, -12, 16, 40].map((x) => <P key={x} d={`M${x - 8},26q8,-9 16,0`} s="#5c523f" w={6} />)}
          </g>
        </g>
      </g>
      <circle cx={760} cy={1150} r={900} fill="url(#warm)" opacity={0.4 - loom * 0.2} />
    </Stage>
  );
};

/* 4. You turn around */
export const Shot4: React.FC = () => {
  const f = useCurrentFrame();
  const at = 308;
  const up = f < at ? 0 : pop(f, at, 9, 150);
  const grip = f < at + 9 ? 0 : pop(f, at + 9, 9, 240);
  const j = jawAt(f);
  const tilt = lerp(f, [at, at + 14], [-10, 0]) + pop(f, 366, 8, 130) * 13;
  const swing = lerp(f, [291, 299], [340, 0]);
  return (
    <Stage from={at} to={408} z0={1} z1={1.12} cy={820} shake={f >= at && f < at + 16 ? (at + 16 - f) * 0.9 : 0}>
      <g transform={`translate(${swing},0)`}>
        <Room wall="#2c2c42" door />
        <g filter="url(#bg)">
          <P d="M398,480H722V1130H398Z" f="#07060b" />
          <P d="M782,700H1040V1010L930,1130H782Z" f="#3a2a3a" w={9} />
          <P d="M196,560H330V740H196Z" f="#4b4860" w={8} /><P d="M214,716l36,-70l24,34l18,-22l26,58Z" f="#2d3d4a" w={6} />
        </g>
        <path d="M-300,-200H1400V2100H-300Z" fill="#080612" opacity={0.42} />
      </g>
      {up > 0 && (
        <g filter="url(#boil)">
          <g transform={`translate(540,${interpolate(up, [0, 1], [2500, 1350])}) scale(1.75)`}><QuillTorso /></g>
          <g transform={`translate(540,${interpolate(up, [0, 1], [2150, 850])}) rotate(${tilt}) scale(${1.72 + j * 0.06})`}>
            <QuillHead jaw={0.12 + j * 0.95} look={[0, 4]} glow={1} pupil={7} blink={f >= 330 && f < 334 ? 1 : 0} />
          </g>
        </g>
      )}
      {up > 0 && <path d="M-200,-200H1280V900H-200Z" fill="url(#loom)" opacity={0.6} />}
      {/* back of your chair */}
      <g filter="url(#bg)">
        <P d="M150,1640Q540,1540 930,1640L930,1740Q540,1650 150,1740Z" f="#7a4e2c" w={12} />
        {[230, 410, 610, 790].map((x) => <P key={x} d={`M${x},1700h60V2100h-60Z`} f="#5e3a20" w={11} />)}
      </g>
      {grip > 0 && <g filter="url(#boil)">{[-1, 1].map((s) => (
        <g key={s} transform={`translate(${540 + s * 300},${interpolate(grip, [0, 1], [1950, 1610])}) scale(${s * 1.35},1.35)`}><QuillHand spread={0.7} len={170} /></g>
      ))}</g>}
      <circle cx={540} cy={1500} r={1000} fill="url(#warm)" opacity={0.42 * up} />
    </Stage>
  );
};
