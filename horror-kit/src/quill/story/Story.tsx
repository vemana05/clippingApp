// The 16-beat horror short in the approved look. Same props as the old builder, so the dashboard needs no other change.
import React from "react";
import { AbsoluteFill, interpolate, spring, staticFile, useCurrentFrame } from "remotion";
import { Boil, Finish, INK, KidHand, Limb, P, Pt } from "../kit";
import { Creature, CreatureHead, Claw, toneOf } from "./creatures";
import { HumanHand, HumanHead, HumanTorso, Look, lookOf } from "./people";
import { CountCard, Cam, Closet, Drawing, Hall, Mirror, Outside, Phone, UnderBed } from "./places";
import { Bedroom, ChairUnit, DoorUnit, HandArm, Kitchen, Lamp, Note, Stairs, Table, Wall, WindowUnit } from "./sets";

export type StoryInfo = { title: string; who: string; creature: string; entry: string; twist: string; time?: string; twist_note?: string; rule?: string; note_extra?: string; card_a?: string; card_b?: string };
export type StoryProps = {
  story: StoryInfo;
  sections: { role: string; line: string; start: number; end: number; shot?: string; text?: string; zoom?: number; shake?: boolean }[];
  captions: { start: number; end: number; text: string; speaker: string }[];
  talk: { start: number; end: number; speaker: string }[];
  vol: number[];
  cardStart: number;
  total: number;
};

const mix = (f: number, a: number, b: number, x: number, y: number) => interpolate(f, [a, b], [x, y], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
/** Hold still, then snap with overshoot and settle. */
const snap = (f: number, at: number, damping = 9, stiffness = 180) => (f < at ? 0 : spring({ frame: f - at, fps: 30, config: { damping, stiffness, mass: 0.6 } }));
const GREET: Record<string, string> = { mom: "Sweetie,", dad: "Buddy,", grandpa: "Kiddo,", grandma: "Sweetie," };
const NAME: Record<string, string> = { mom: "Mom", dad: "Dad", grandpa: "Grandpa", grandma: "Grandma" };

const Defs: React.FC = () => (
  <defs>
    <Boil id="boil" amt={12} fit /><Boil id="bg" amt={11} still fit />
    <radialGradient id="warm"><stop offset="0" stopColor="#ffc56b" stopOpacity="0.85" /><stop offset="0.35" stopColor="#f0a24a" stopOpacity="0.35" /><stop offset="1" stopColor="#f0a24a" stopOpacity="0" /></radialGradient>
    <radialGradient id="moon"><stop offset="0" stopColor="#a9bfe8" stopOpacity="0.5" /><stop offset="1" stopColor="#a9bfe8" stopOpacity="0" /></radialGradient>
    <linearGradient id="hallN" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#241a1c" /><stop offset="0.6" stopColor="#6d4524" /><stop offset="1" stopColor="#8a5a2a" /></linearGradient>
    <linearGradient id="spill" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#ffb85e" stopOpacity="0.55" /><stop offset="1" stopColor="#ffb85e" stopOpacity="0" /></linearGradient>
  </defs>
);
const Warm: React.FC<{ x: number; y: number; r?: number; o?: number }> = ({ x, y, r = 700, o = 0.6 }) => <circle cx={x} cy={y} r={r} fill="url(#warm)" opacity={o} />;
const Night: React.FC<{ o?: number }> = ({ o = 0.34 }) => <path d="M-300,-300H1400V2300H-300Z" fill="#070816" opacity={o} />;

type Ctx = { f: number; lf: number; len: number; line: string; s: StoryInfo; k: Look; jawP: number; jawM: number };
type Shot = { z?: [number, number]; at?: Pt; shake?: number; tilt?: number; body: React.ReactNode };

const breathe = (f: number) => Math.sin(f / 16) * 5;
/** Changes pose with a snap every 1.3 seconds: -1 .. 1. */
const gest = (lf: number) => { const n = Math.floor(lf / 39), pose = (i: number) => (i < 0 ? 0 : [0, 1, -0.6, 0.5, -1, 0.8, -0.3][i % 7]); return pose(n - 1) + (pose(n) - pose(n - 1)) * snap(lf % 39, 0, 9, 210); };
const blink = (f: number, every = 74) => f % every < 4;

/** What waits at the entry. near: 0 far away .. 1 right outside. */
const entryShot = (c: Ctx, near: number, o: { knob?: number; hit?: number; scratch?: number } = {}): React.ReactNode => {
  const { s, f } = c;
  if (s.entry === "window") {
    const y = 1190 - near * 60, sc = 0.24 + near * 0.62;
    return (<><Wall /><Warm x={540} y={1700} r={900} o={0.3} />
      <WindowUnit latch={o.knob ?? 0}><g transform={`translate(${390 + near * 130},${y}) scale(${sc})`}><g filter="url(#boil)"><Creature kind={s.creature} dark jaw={c.jawM} tilt={-8 + near * 14} arms={near > 0.7 ? [[[-196, 130], [-330, -60], [-250, -330 + (o.hit ?? 0) * 40]], [[196, 130], [300, 430], [236, 760]]] : undefined} /></g></g></WindowUnit>
      <circle cx={700} cy={520} r={620} fill="url(#moon)" opacity={0.5} /></>);
  }
  return (<><Wall floor={1650} /><DoorUnit knob={o.knob ?? 0} feet={mix(near, 0.2, 0.5, 0, 1)} scratch={o.scratch ?? 0} light={0.75 + 0.25 * Math.sin(f * 0.9) * (near > 0.7 ? 1 : 0)} /><Night o={0.26} /><Warm x={540} y={1700} r={760} o={0.55} /></>);
};

const reach = (kind: string, side: number, t: number, y = 1500): React.ReactNode => {
  const tn = toneOf(kind);
  return <g transform={`translate(${540 + side * mix(t, 0, 1, 900, 330)},${y})`}><Limb pts={[[side * 520, 420], [side * 260, 40], [0, -20]]} w={66} c={tn.arm} shade={tn.armD} /><g transform={`rotate(${side * 28}) scale(${-side},1)`}><Claw kind={kind} /></g></g>;
};

const shotFor = (role: string, c: Ctx): Shot => {
  const { s, k, lf, len, f, line } = c;
  const half = lf > len * 0.52, L2 = lf - Math.round(len * 0.52);
  const asleep = { eyes: "closed" as const };
  const chairSleep = { tilt: 15 + breathe(f) * 0.3, dy: breathe(f), head: asleep };
  const hits = (/knock|tap|bang|step|creak|claw|scrap/i.test(line) ? [0.12, 0.34, 0.56] : [0.3]).map((u) => Math.round(u * len));
  const hit = hits.reduce((a, t) => a + (lf >= t && lf < t + 5 ? 1 - (lf - t) / 5 : 0), 0);
  switch (role) {
    case "hook": {
      const up = snap(lf, 12, 10, 200), g = gest(lf), talkY = c.jawP * 16;
      return { z: [1, 1.08], at: [540, 900], body: (<><Kitchen /><Warm x={540} y={200} r={900} o={0.55} />
        <g filter="url(#boil)"><g transform="translate(540,960) scale(.92)"><HumanTorso k={k} /></g><HandArm k={k} pts={[[340, 1080], [270, 1380], [410, 1590]]} />
          <g transform={`translate(540,955) rotate(${-3 + up * 8 + g * 9}) translate(${g * 10},${-200 - talkY}) scale(.94)`}><HumanHead k={k} jaw={c.jawP} mood="smile" look={[g * 10, 10]} eyes={blink(lf + 20) ? "closed" : "open"} /></g>
          <HandArm k={k} pts={[[735, 1090], [900, 1330 - up * 90], [838 + g * 34, 1300 - up * 290 - talkY * 2]]} /><g transform={`translate(${838 + g * 34},${1235 - up * 290 - talkY * 2}) rotate(${8 - up * 6 + g * 16 + Math.sin(lf * 0.55) * 5}) scale(.92)`}><HumanHand k={k} point /></g></g>
        <Table y={1580} /><g filter="url(#boil)"><P d="M430,1650h170l-16,150h-138Z" f="#3f5f63" w={10} /><P d="M596,1680c70,-8 66,90 -4,80" w={16} /><P d="M470,1620q-12,-30 8,-54M540,1616q-12,-30 8,-54" s="#cfc7b0" w={7} o={0.5} /><g transform="translate(212,1780) rotate(12)"><KidHand /></g><g transform="translate(868,1780) rotate(-12)"><KidHand flip /></g></g></>) };
    }
    case "rule": {
      const rule = s.rule || line.replace(/^.*?,\s*/, "");
      const lift = snap(lf, 0, 13, 190);
      return { z: [1, 1.1], at: [540, 820], body: (<><Kitchen /><path d="M-300,-300H1400V2300H-300Z" fill="#120b08" opacity={0.55} /><Warm x={540} y={700} r={900} o={0.45} />
        <g transform={`translate(0,${(1 - lift) * 900})`}><Note lines={[{ t: GREET[s.who] ?? "Kiddo," }, { t: rule, red: true }, ...(s.note_extra ? [{ t: s.note_extra }] : []), { t: "Love, " + (NAME[s.who] ?? s.who) }]} /><g filter="url(#boil)"><g transform="translate(206,1380) rotate(24) scale(1.12)"><KidHand curl={0.5} /></g><g transform="translate(884,1370) rotate(-24) scale(1.12)"><KidHand flip curl={0.5} /></g></g></g></>) };
    }
    case "first_sign": {
      const t = s.time ?? "12:03";
      if (!half) return { z: [1, 1.12], at: [540, 1000], body: (<><Wall /><Night /><g filter="url(#bg)"><P d="M-200,1330H1300V2300H-200Z" f="#77502f" w={13} /><P d="M-200,1410H1300" w={9} /><P d="M80,1230h190v104h-190Z" f="#7a2f35" w={9} /><P d="M100,1160h150v70h-150Z" f="#3f5f63" w={9} /></g><Lamp x={880} y={1326} s={2.1} /><Warm x={880} y={820} r={900} o={0.8} />
        <g filter="url(#boil)"><P d="M230,900Q230,850 290,850H740Q800,850 800,900V1260Q800,1310 740,1310H290Q230,1310 230,1260Z" f="#3a2a2c" w={14} /><P d="M286,910H744V1190H286Z" f="#140a0c" w={11} /><P d="M320,850l20,-40h70l14,40" f="#8a6a2c" w={9} /></g>
        <text x={515} y={1112} fontFamily="Archivo" fontSize={t.length > 4 ? 156 : 186} textAnchor="middle" fill="#ff5a48" opacity={f % 30 < 25 ? 1 : 0.75} style={{ filter: "drop-shadow(0 0 22px #ff3a28)" }}>{t}</text></>) };
      if (s.entry === "stairs") return { z: [1, 1.12], at: [540, 900], body: (<><Stairs /><Night o={0.3} /></>) };
      return { z: [1, 1.1], at: s.entry === "window" ? [755, 640] : [355, 860], body: (<><Bedroom time={t} k={k} chair={chairSleep} win={{ children: s.entry === "window" ? <g transform="translate(420,1230) scale(.34)"><Creature kind={s.creature} dark /></g> : null }} /><Night /><Warm x={66} y={1200} r={640} o={0.8} /><g filter="url(#boil)"><g transform="translate(240,1800) rotate(8)"><KidHand curl={0.4} /></g><g transform="translate(700,1800) rotate(-8)"><KidHand flip curl={0.4} /></g></g></>) };
    }
    case "asleep": return { z: [1.02, 1.26], at: [800, 1240], body: (<><Bedroom time={s.time} k={k} chair={chairSleep} /><Night /><Warm x={66} y={1200} r={760} o={0.85} /></>) };
    case "wake": {
      const sh = lf > 10 && lf < len * 0.62 ? Math.sin(lf * 1.15) : 0;
      return { z: [1, 1.07], at: [540, 900], body: (<><Wall /><ChairUnit k={k} tilt={16 + sh * 6 + breathe(f) * 0.3} dy={Math.abs(sh) * 9} head={{ eyes: "closed", mood: "flat" }} /><Night o={0.28} /><Warm x={120} y={900} r={1000} o={0.5} />
        <g filter="url(#boil)"><g transform={`translate(${300 + sh * 26},${1290 - snap(lf, 2, 12, 160) * 60}) rotate(22) scale(1.25)`}><KidHand curl={0.3} /></g></g></>) };
    }
    case "step1": {
      if (s.entry === "stairs") { const st = hits.filter((h) => lf >= h).length; return { z: [1, 1.12], at: [540, 860], shake: hit * 5, body: (<><Stairs><g clipPath="url(#well)"><g filter="url(#boil)" transform={`translate(540,${1000 - st * 26}) scale(${0.25 + st * 0.05})`}><Creature kind={s.creature} dark neck={90} tilt={10} /></g></g></Stairs><Night o={0.24} /></>) }; }
      return { z: [1, 1.09], at: [540, 860], shake: hit * 9, body: entryShot(c, 0.3, { hit }) };
    }
    case "mimic": {
      if (half) return { z: [1, 1.06], at: [540, 1000], body: (<><Bedroom time={s.time} k={k} chair={chairSleep} blanket={1} door={{ feet: s.entry === "window" ? 0 : 1, light: 0.9 }} win={{ children: s.entry === "window" ? <g transform="translate(480,1200) scale(.6)"><Creature kind={s.creature} dark jaw={c.jawP} /></g> : null }} /><Night o={0.42} /><Warm x={66} y={1200} r={560} o={0.7} />
        <g filter="url(#boil)" transform={`translate(${Math.sin(f * 1.9) * 3},${-snap(L2, 2, 12, 200) * 30})`}><g transform="translate(320,1560) rotate(6) scale(1.1)"><KidHand curl={1.1} /></g><g transform="translate(750,1550) rotate(-6) scale(1.1)"><KidHand flip curl={1.1} /></g></g></>) };
      if (s.entry === "stairs") return { z: [1, 1.14], at: [540, 800], body: (<><Stairs><g filter="url(#boil)" transform="translate(500,1090) scale(.5)"><Creature kind={s.creature} dark neck={130} tilt={-14 + snap(lf, 22, 8, 220) * 32} jaw={c.jawP} /></g></Stairs><Night o={0.2} /></>) };
      return { z: [1.02, 1.12], at: [540, 900], body: entryShot({ ...c, jawM: c.jawP }, 0.6) };
    }
    case "step2": return { z: [1.08, 1.18], at: [540, 1000], shake: hit * 16, body: (<>{entryShot(c, 0.9, { hit, scratch: s.entry !== "window" && /scrap|scratch|claw/i.test(line) ? mix(lf, 8, len * 0.8, 0, 1) : 0 })}</>) };
    case "knob": {
      const t = -64 * mix(lf, 8, len * 0.6, 0, 1) - snap(lf, Math.round(len * 0.7), 7, 260) * 26, win = s.entry === "window";
      return { z: win ? [1.7, 1.9] : [2.05, 2.3], at: win ? [560, 800] : [700, 930], shake: lf > len * 0.68 ? 1.5 : 0, body: entryShot(c, 1, { knob: win ? t * 1.3 : t }) };
    }
    case "grab": {
      const g = snap(lf, 5, 9, 260);
      return { z: [1.02, 1.1], at: [540, 860], shake: lf >= 5 && lf < 18 ? 9 : 0, body: (<><Wall /><ChairUnit k={k} tilt={16 - g * 22} head={{ eyes: lf < 5 ? "closed" : "wide", mood: "scared", look: [-4, 12], jaw: 0 }} /><Night o={0.22} /><Warm x={120} y={900} r={1000} o={0.5} />
        <g filter="url(#boil)"><g transform="translate(560,1560) rotate(-12) scale(1.35)"><KidHand curl={0.2} /></g><g transform={`translate(${mix(g, 0, 1, 1250, 0)},0)`}><HandArm k={k} w={120} pts={[[1180, 1360], [930, 1560], [760, 1790]]} /><g transform="translate(610,1810) rotate(-78) scale(1.35)"><HumanHand k={k} /></g></g></g></>) };
    }
    case "whisper": return { z: [1.55, 1.72], at: [540, 860], tilt: -2, body: (<><Wall /><ChairUnit k={k} tilt={-7 + Math.sin(f / 11) * 2 + gest(lf) * 13} dy={-c.jawP * 14} head={{ eyes: blink(lf, 52) ? "closed" : "wide", mood: "scared", jaw: Math.max(c.jawP, 0) * 0.8, look: lf > len * 0.4 && lf < len * 0.62 ? [-22, 0] : [0, 6] }} /><Night o={0.3} /><Warm x={140} y={1000} r={900} o={0.55} /></>) };
    case "hush": {
      const h = snap(lf, 6, 11, 200);
      return { z: [1.2, 1.28], at: [540, 820], shake: lf >= 6 && lf < 14 ? 6 : 0, body: (<><Wall /><ChairUnit k={k} tilt={-6} head={{ eyes: "wide", mood: "scared", look: lf > len * 0.45 ? [s.entry === "window" ? 24 : -24, -4] : [0, 8] }} /><Night o={0.34} /><Warm x={140} y={1000} r={900} o={0.5} />
        <g filter="url(#boil)" transform={`translate(${(1 - h) * 900},${(1 - h) * 400})`}><HandArm k={k} w={300} pts={[[1300, 1420], [1080, 1500], [880, 1580]]} />
          {([[1470, 116], [1590, 122], [1712, 118], [1826, 104]] as Pt[]).map(([y, w], i) => <Limb key={i} pts={[[830, y + 6], [500, y - 26], [250 + Math.abs(i - 1) * 44, y + 6]]} w={w} c={k.skin} />)}
          <Limb pts={[[880, 1450], [760, 1340], [560, 1310]]} w={116} c={k.skin} /><P d="M800,1400C960,1380 1040,1500 1030,1640C1020,1800 930,1890 800,1880Z" f={k.skin} w={11} /><path d="M796,1410C850,1420 870,1500 860,1640C850,1790 850,1860 790,1872L740,1860V1430Z" fill={k.skin} />{[1470, 1590, 1712, 1826].map((y, i) => <g key={y}><P d={`M${262 + Math.abs(i - 1) * 44},${y - 24}q-34,28 -4,58q34,-4 38,-28t-34,-30Z`} f="#ead0b4" w={6} /><P d={`M${520},${y - 48}q14,34 2,66M${700},${y - 36}q14,34 2,66`} s={k.sh} w={8} /></g>)}</g></>) };
    }
    case "enters": {
      const o = mix(lf, 0, len * 0.34, 0.1, 1), t = snap(lf, Math.round(len * 0.5), 7, 240);
      if (s.entry === "window") return { z: [1, 1.12], at: [540, 860], shake: lf > len * 0.5 && lf < len * 0.5 + 9 ? 5 : 0, body: (<><Wall /><WindowUnit open={o}><g filter="url(#boil)" transform={`translate(540,${1330 - o * 70}) scale(.78)`}><Creature kind={s.creature} tilt={-16 + t * 30 + gest(lf) * 8} neck={40 + t * 60} jaw={0.1 + t * 0.25} arms={[[[-196, 130], [-330, -140], [-300, -90]], [[196, 130], [330, -140], [300, -90]]]} /></g></WindowUnit>
        <g filter="url(#boil)">{[-1, 1].map((d) => <g key={d} transform={`translate(${540 + d * 235},${1160 + (1 - o) * 200}) scale(${d * 0.9},.9)`} opacity={o > 0.3 ? 1 : 0}><Claw kind={s.creature} /></g>)}</g><Night o={0.12} /><circle cx={620} cy={640} r={760} fill="url(#moon)" opacity={0.7} /></>) };
      return { z: [1, 1.12], at: [560, 900], shake: lf > len * 0.5 && lf < len * 0.5 + 9 ? 5 : 0, body: (<><Wall floor={1650} /><DoorUnit open={o * 0.95}><g filter="url(#boil)" transform={`translate(${650 - t * 30},900) scale(.78)`}><Creature kind={s.creature} neck={s.creature === "hollow" ? 170 : 50} tilt={16 - t * 42 + gest(lf) * 9} jaw={0.1 + t * 0.25 + c.jawM * 0.6} /></g></DoorUnit><path d="M430,1650H850L1100,2000H300Z" fill="url(#spill)" opacity={o} /><Night o={0.12} /></>) };
    }
    case "close": {
      const t = snap(lf, Math.round(len * 0.3), 9, 110), t2 = snap(lf, Math.round(len * 0.68), 8, 220);
      return { z: [1, 1.08], at: [540, 900], shake: t2 > 0 && t2 < 0.98 ? 3 : 0, body: (<><g transform="translate(-160,-260) scale(1.3)"><Bedroom time={s.time} chair={{}} /></g><Night o={0.6} />
        <g filter="url(#boil)">{reach(s.creature, -1, snap(lf, Math.round(len * 0.16), 12, 140), 1560)}
          <g transform={`translate(${mix(t, 0, 1, 1560, 590)},${mix(t, 0, 1, 420, 800)}) rotate(${mix(t, 0, 1, 62, 17) - t2 * 24 + gest(lf) * 5}) scale(${1.62 + t2 * 0.14 + c.jawM * 0.07})`}><Limb pts={[[70, 240], [260, 560], [700, 700]]} w={120} c={s.creature === "hollow" ? "#938b73" : toneOf(s.creature).arm} shade={toneOf(s.creature).armD} /><CreatureHead kind={s.creature} jaw={0.08 + Math.max(t2 * 0.3 * (0.7 + 0.3 * Math.sin(lf / 5)), c.jawM * 0.9)} look={[-10 + gest(lf) * 14, 10]} /></g></g>
        <Warm x={160} y={1700} r={1000} o={0.45} /></>) };
    }
    case "twist": {
      if (s.twist === "note") { const l = snap(lf, 2, 12, 170); return { z: [1, 1.12], at: [540, 820], body: (<><g transform="translate(0,-100) scale(1)"><Bedroom time={s.time} chair={{}} /></g><Night o={0.6} /><g transform={`translate(0,${(1 - l) * 1000})`}><Note tilt={4} lines={[{ t: GREET[s.who] ?? "Kiddo," }, { t: s.twist_note || "Don't trust me.", red: true }, { t: "Love, " + (NAME[s.who] ?? s.who) }]} /><g filter="url(#boil)" transform={`translate(${Math.sin(f * 1.8) * 3},0)`}><g transform="translate(206,1380) rotate(24) scale(1.12)"><KidHand curl={0.5} /></g><g transform="translate(884,1370) rotate(-24) scale(1.12)"><KidHand flip curl={0.5} /></g></g></g><Warm x={200} y={1300} r={900} o={0.45} /></>) }; }
      if (s.twist === "protector_turn") { const t = snap(lf, Math.round(len * 0.5), 7, 220), on = lf >= len * 0.5; return { z: on ? [1.3, 1.5] : [1.05, 1.12], at: [540, 840], shake: on && L2 < 10 ? 7 : 0, body: (<><Wall /><ChairUnit k={k} tilt={-5 + t * 30} head={on ? { eyes: "hollow", mood: "grin", jaw: Math.max(0.25, c.jawP) } : s.creature.startsWith("double") ? { eyes: "open", mood: "smile", jaw: c.jawP * 0.8, look: [0, 8] } : { eyes: "wide", mood: "scared", look: [24, -4] }} /><Night o={on ? 0.42 : s.creature.startsWith("double") ? 0.44 : 0.28} /><Warm x={120} y={1300} r={900} o={on ? 0.35 : 0.5} /></>) }; }
      if (s.twist === "window_face") { const t = snap(lf, Math.round(len * 0.4), 9, 170); return { z: [1, 1.14], at: [540, 760], body: (<><Wall /><WindowUnit><g filter="url(#boil)" transform={`translate(540,${1600 - t * 780}) rotate(${10 - t * 10}) scale(1.02)`}><CreatureHead kind={s.creature} jaw={0.1 + c.jawM * 0.5} /></g></WindowUnit><Night o={0.14} /></>) }; }
      if (half) { const g = snap(L2, 8, 12, 130); return { z: [1.02, 1.1], at: [540, 1000], body: (<><Wall /><ChairUnit /><Night o={0.42} /><Warm x={120} y={900} r={900} o={0.4} /><g filter="url(#boil)">{reach(s.creature, 1, g, 1480)}</g></>) }; }
      return { z: [1.02, 1.3], at: [800, 1240], body: (<><Bedroom time={s.time} chair={{}} on={f % 23 < 3 ? 0 : 1} /><Night o={f % 23 < 3 ? 0.62 : 0.36} />{f % 23 >= 3 && <Warm x={66} y={1200} r={760} o={0.85} />}</>) };
    }
    default: { // last
      const t = snap(lf, 3, 8, 170), j = Math.max(c.jawM, 0.06);
      return { z: [1, 1.14], at: [540, 820], shake: lf < 14 ? 6 : c.jawM * 3, body: (<><path d="M-300,-300H1400V2300H-300Z" fill="#0b090f" /><g transform="translate(-160,-260) scale(1.3)" opacity={0.4}><Bedroom chair={{}} /></g><Night o={0.4} /><Warm x={540} y={1750} r={1200} o={0.5} />
        <g filter="url(#boil)"><g transform={`translate(540,${s.creature.startsWith("double") ? 1250 : 1330}) scale(1.5)`}><Creature kind={s.creature} neck={-2000} arms={[[[-150, 200], [-330, 400], [-300, 700]], [[150, 200], [330, 400], [300, 700]]]} /></g><g transform={`translate(540,${mix(t, 0, 1, 1500, 800)}) rotate(${-12 + t * 12 + Math.sin(f / 9) * 2 + gest(lf) * 11}) scale(${1.66 + j * 0.16})`}><CreatureHead kind={s.creature} jaw={j} /></g></g></>) };
    }
  }
};

// ---------------------------------------------------------------- tales: any shot in any order
// Every shot keeps the same level of movement: camera push + sway, something alive while it holds, and one sudden move.
const taleShot = (shot: string, text: string, c: Ctx): Shot => {
  const { s, f, lf, len, k } = c, m = s.creature;
  const as = (role: string, over: Partial<StoryInfo> = {}, line = c.line) => shotFor(role, { ...c, line, s: { ...s, ...over } });
  const jm = Math.max(c.jawM, 0), mid = Math.round(len * 0.45), t = snap(lf, mid, 8, 200);
  const hands = (y = 1790, shakeAmt = 2) => <g filter="url(#boil)" transform={`translate(${Math.sin(f * 1.9) * shakeAmt},${breathe(f) * 0.6})`}><g transform={`translate(230,${y}) rotate(10)`}><KidHand curl={0.3} /></g><g transform={`translate(850,${y}) rotate(-10)`}><KidHand flip curl={0.3} /></g></g>;
  const sitting = text ? { tilt: 4 + t * 12, dy: breathe(f), head: { eyes: "open" as const, mood: "smile" as const, look: [-22, 6] as Pt } } : {};
  switch (shot) {
    case "parent_talks": return as("hook");
    case "parent_asleep": return lf % 2 >= 0 && len > 80 ? as("wake") : as("asleep");
    case "parent_worried": return as("whisper");
    case "parent_sits": {
      // Calm and still. The smile widens a little too much, the lamp dips, and she never blinks.
      const dip = lf > mid && lf < mid + 5, v = Math.max(c.jawP, c.jawM);
      return { z: [1.12, 1.34], at: [540, 800], body: (<><Wall /><ChairUnit k={k} tilt={-3 + t * 11 + gest(lf) * 4} dy={breathe(f) * 0.8 - v * 12} head={{ eyes: "open", mood: "smile", jaw: v * 0.8, look: [t * 6, 10 - t * 6] }} /><Night o={dip ? 0.78 : 0.44} /><Warm x={120} y={1150} r={900} o={dip ? 0.05 : 0.5} /></>) };
    }
    case "parent_grabs": return as("grab");
    case "parent_hush": return as("hush");
    case "parent_wrong": return shotFor("twist", { ...c, jawP: Math.max(c.jawP, c.jawM), lf: lf + Math.round(len * 0.25), len: Math.round(len * 1.1), s: { ...s, twist: "protector_turn" } });
    case "empty_chair": return as("twist", { twist: "empty_chair" });
    case "note": { const l = snap(lf, 0, 13, 190); return { z: [1, 1.12], at: [540, 820], body: (<><Bedroom time={s.time} chair={{}} /><Night o={0.55} /><Warm x={200} y={1300} r={900} o={0.45} /><g transform={`translate(0,${(1 - l) * 900})`}><Note big tilt={-3 + Math.sin(f / 19) * 1.6 + gest(lf) * 1.6} lines={[{ t: text || c.line, red: true }]} /><g filter="url(#boil)"><g transform="translate(206,1380) rotate(24) scale(1.12)"><KidHand curl={0.5} /></g><g transform="translate(884,1370) rotate(-24) scale(1.12)"><KidHand flip curl={0.5} /></g></g></g></>) }; }
    case "clock": return shotFor("first_sign", { ...c, len: len * 2.2, s: { ...s, time: text || s.time } });
    case "bedroom": return { z: [1, 1.14], at: [520, 900], body: (<><Bedroom time={s.time} k={text ? k : undefined} chair={sitting} on={lf > mid && lf < mid + 5 ? 0 : 1} /><Night o={lf > mid && lf < mid + 5 ? 0.7 : 0.34} />{!(lf > mid && lf < mid + 5) && <Warm x={66} y={1200} r={760} o={0.85} />}{hands(1800)}</>) };
    case "hide": return { z: [1, 1.08], at: [540, 1000], body: (<><Bedroom time={s.time} k={text ? k : undefined} chair={sitting} blanket={0.7 + snap(lf, 4, 10, 200) * 0.45} door={{ feet: !text && lf > len * 0.55 ? 1 : 0, light: 0.9 }} /><Night o={0.42} /><Warm x={66} y={1200} r={560} o={0.7} /><g filter="url(#boil)" transform={`translate(${Math.sin(f * 1.9) * 4},${-snap(lf, 4, 10, 200) * 40})`}><g transform="translate(320,1570) rotate(6) scale(1.1)"><KidHand curl={1.1} /></g><g transform="translate(750,1560) rotate(-6) scale(1.1)"><KidHand flip curl={1.1} /></g></g></>) };
    case "door_closed": return { z: [1, 1.12], at: [540, 900], body: (<><Wall floor={1650} /><DoorUnit light={f % 41 < 3 ? 0.25 : 0.9} knob={lf > mid && lf < mid + 6 ? -14 : 0} /><Night o={0.26} /><Warm x={540} y={1700} r={760} o={0.5} /></>) };
    case "door_feet": return { z: [1.05, 1.2], at: [540, 1300], body: (<><Wall floor={1650} /><DoorUnit feet={mix(lf, 8, 22, 0, 1)} light={1} /><Night o={0.26} /><Warm x={540} y={1700} r={760} o={0.55} /></>) };
    case "door_knock": return as("step1", { entry: "door" }, "knock");
    case "door_scratch": return as("step2", { entry: "door" }, "scratch claw");
    case "door_knob": return as("knob", { entry: "door" });
    case "door_opens": return as("enters", { entry: "door" });
    case "window_far": return as("step1", { entry: "window" }, "far");
    case "window_near": return as("step2", { entry: "window" }, "tap");
    case "window_opens": return as("enters", { entry: "window" });
    case "stairs_empty": return { z: [1, 1.13], at: [540, 900], body: (<><Stairs /><Night o={lf > mid && lf < mid + 5 ? 0.7 : 0.26} /></>) };
    case "stairs_monster": return shotFor("mimic", { ...c, len: len * 2.2, s: { ...s, entry: "stairs" }, jawP: jm });
    case "hallway_empty": { const off = f % 37 < 4 || (lf > mid && lf < mid + 6); return { z: [1, 1.16], at: [540, 840], body: (<><Hall dark={off} /><Night o={off ? 0.62 : 0.12} /></>) }; }
    case "hallway_monster": {
      // The light drops out and each time it's back, it's closer.
      const step = Math.min(3, Math.floor((lf / len) * 4)), off = lf > 6 && lf % Math.max(8, Math.round(len / 4)) < 4, sc = [0.24, 0.36, 0.56, 0.82][step], y = [800, 850, 940, 1080][step];
      return { z: [1, 1.08], at: [540, 840], shake: step === 3 && lf % 9 < 3 ? 4 : 0, body: (<><Hall dark={off}>{!off && <g filter="url(#boil)"><g transform={`translate(540,${y}) scale(${sc})`}><Creature kind={m} neck={60 + step * 26} tilt={-8 + step * 8} jaw={0.08 + jm * 0.6} /></g></g>}</Hall><Night o={off ? 0.72 : 0.12} /></>) };
    }
    case "closet_shut": return { z: [1, 1.13], at: [540, 900], shake: lf > mid && lf < mid + 7 ? 6 : 0, body: (<><Closet gap={t * 0.12}>{t > 0 && <g><circle cx={530} cy={800} r={9} fill="#fff3cf" /></g>}</Closet><Night o={0.3} /><Warm x={90} y={1200} r={900} o={0.45} /></>) };
    case "closet_eyes": return { z: [1.05, 1.24], at: [540, 820], shake: lf > mid && lf < mid + 6 ? 6 : 0, body: (<><Closet gap={0.28 + t * 0.95}><g filter="url(#boil)"><g transform={`translate(540,${840 - t * 30}) rotate(${-14 + t * 18 + gest(lf) * 8}) scale(${1.06 + t * 0.12})`}><CreatureHead kind={m} jaw={0.05 + t * 0.12 + jm * 0.7} look={[Math.sin(f / 13) * 5, 6]} /></g></g></Closet><g filter="url(#boil)">{t > 0 && [0, 1].map((i) => <g key={i} transform={`translate(${i ? 540 + 13 + (0.28 + t * 0.95) * 115 : 540 - 13 - (0.28 + t * 0.95) * 115},1230) rotate(${i ? -80 : 80}) scale(.72)`}><Claw kind={m} /></g>).slice(0, 1)}</g><Night o={0.22} /><Warm x={90} y={1200} r={900} o={0.45} /></>) };
    case "under_bed": return { z: [1, 1.16], at: [540, 1040], tilt: -2, body: (<><UnderBed>{lf > len * 0.2 && lf % 26 > 3 && <g transform={`translate(${mix(lf, len * 0.2, len, -190, 60)},${mix(lf, len * 0.2, len, 30, -20)})`}>{[-1, 1].map((d) => <circle key={d} cx={540 + d * (46 + t * 26)} cy={1080} r={8 + t * 7} fill="#fff3cf" opacity={0.8} />)}</g>}</UnderBed><Night o={0.3} /><Warm x={900} y={1500} r={800} o={0.45} /></>) };
    case "under_bed_eyes": return { z: [1.05, 1.2], at: [540, 1060], tilt: -2, shake: lf > mid && lf < mid + 7 ? 7 : 0, body: (<><UnderBed><g filter="url(#boil)"><g transform={`translate(${540 - (1 - t) * 60},${1100 + (1 - t) * 40}) rotate(${84 - t * 12 + gest(lf) * 9}) scale(${0.5 + t * 0.44 + jm * 0.06})`} style={{ filter: `brightness(${0.35 + t * 0.6})` }}><CreatureHead kind={m} jaw={0.08 + jm * 0.7} look={[6, 8]} /></g></g></UnderBed><g filter="url(#boil)">{t > 0 && <g transform={`translate(${300 + gest(lf) * 40},${1330 + t * 110}) rotate(${gest(lf) * 12}) scale(1.05)`}><Claw kind={m} /></g>}</g><Night o={0.2} /><Warm x={900} y={1500} r={800} o={0.5} /></>) };
    case "mirror": return { z: [1, 1.12], at: [540, 820], body: (<><Mirror fog={text} wrong={0}>{!text && lf > mid && <g filter="url(#boil)"><g transform={`translate(${800 - t * 40},980) scale(.42)`}><Creature kind={m} dark neck={90} tilt={-14} /></g></g>}</Mirror><Night o={0.12} /><Warm x={540} y={180} r={900} o={0.5} /></>) };
    case "mirror_wrong": return { z: [1, 1.2], at: [500, 860], shake: lf > mid && lf < mid + 7 ? 6 : 0, body: (<><Mirror wrong={lf > mid ? t : 0} /><Night o={lf > mid ? 0.26 : 0.1} /><Warm x={540} y={180} r={900} o={lf > mid ? 0.25 : 0.5} /></>) };
    case "drawing": { const l = snap(lf, 0, 13, 190); return { z: [1, 1.2], at: [680, 720], body: (<><Table y={-300} /><Warm x={540} y={600} r={1000} o={0.4} /><Night o={0.12} /><g transform={`translate(0,${(1 - l) * 900})`}><Drawing text={text} grow={mix(lf, len * 0.3, len * 0.6, 0, 1)} /></g>{hands(1640, 1)}</>) }; }
    case "camera_empty": return { z: [1, 1.05], body: (<Cam f={f} label={text || "Baby cam"} time={s.time}><Bedroom chair={{}} door={{ open: t * 0.35 }} /></Cam>) };
    case "camera_monster": return { z: [1, 1.1], at: [540, 860], shake: lf > mid && lf < mid + 5 ? 12 : 0, body: (<Cam f={f} label={text || "Baby cam"} time={s.time}><Bedroom chair={{}} door={{ open: 0.8 }} />{lf < mid || lf > mid + 4 ? <g filter="url(#boil)"><g transform={lf < mid ? "translate(420,960) scale(.32)" : `translate(540,1240) scale(${1.02 + t * 0.12})`}><Creature kind={m} neck={90} tilt={lf < mid ? 12 : -8 + Math.sin(f / 11) * 2} jaw={lf < mid ? 0 : 0.12 + jm * 0.7} /></g></g> : <path d="M-300,-300H1400V2300H-300Z" fill="#1c3a26" />}</Cam>) };
    case "outside": return { z: [1, 1.2], at: [700, 820], body: (<><Outside>{lf > mid && <g><clipPath id="lit"><path d="M690,720H850V880H690Z" /></clipPath><g clipPath="url(#lit)"><g transform={`translate(${870 - t * 80},880) scale(.2)`} filter="url(#boil)"><Creature kind={m} dark /></g></g></g>}</Outside></>) };
    case "outside_monster": return { z: [1, 1.12], at: [540, 900], body: (<><Outside /><g filter="url(#boil)"><g transform={`translate(${330 + t * 60},1230) scale(${0.62 + t * 0.12})`}><Creature kind={m} neck={90} tilt={-14 + t * 26 + gest(lf) * 10} jaw={0.05 + jm * 0.7} /></g></g><circle cx={210} cy={330} r={900} fill="url(#moon)" opacity={0.5} /><Night o={0.1} /></>) };
    case "phone_text": return { z: [1, 1.08], at: [540, 800], body: (<><Bedroom time={s.time} chair={{}} /><Night o={0.62} /><circle cx={540} cy={800} r={900} fill="url(#moon)" opacity={0.6} /><g transform={`translate(0,${(1 - snap(lf, 0, 12, 190)) * 1000})`}><Phone f={lf} from={(text.split(":")[0] || "Mom").trim()} text={text.includes(":") ? text.slice(text.indexOf(":") + 1).trim() : text} time={s.time} /></g></>) };
    case "phone_call": return { z: [1, 1.08], at: [540, 800], body: (<><Bedroom time={s.time} chair={{}} /><Night o={0.62} /><circle cx={540} cy={800} r={900} fill="url(#moon)" opacity={0.6} /><g transform={`translate(0,${(1 - snap(lf, 0, 12, 190)) * 1000})`}><Phone f={lf} call from={text || "Mom"} /></g></>) };
    case "count": return { z: [1, 1.12], at: [540, 780], body: (<><CountCard text={text || c.line} f={lf} /><Warm x={540} y={260} r={900} o={0.4} /></>) };
    case "monster_polite": {
      const wv = lf > 14 && lf < 44 ? Math.sin(lf * 0.6) * 14 : 0, up = snap(lf, 12, 10, 180);
      return { z: [1, 1.12], at: [540, 860], body: (<><Kitchen /><Night o={0.1} /><Warm x={540} y={200} r={900} o={0.55} /><g filter="url(#boil)"><g transform="translate(540,1080) scale(.98)"><Creature kind={m} neck={20 + t * 60 + jm * 26} tilt={-4 + t * 18 + Math.sin(f / 21) + gest(lf) * 12} jaw={0.06 + jm * 0.85} look={[0, 12]} arms={[[[-196, 130], [-300, 330], [-190, 540]], [[196, 130], [400, 160 - up * 60], [372 + wv * 3 + gest(lf) * 30, 120 - up * 200]]]} /></g></g><Table y={1580} />
        <g filter="url(#boil)"><g transform={`rotate(${wv * 0.2} 300 1600)`}><P d="M270,1560h150l-14,130h-122Z" f="#d8cda8" w={10} /><P d="M418,1590c60,-8 58,76 -4,68" w={14} /></g><P d="M620,1650q90,-30 180,0q-90,40 -180,0Z" f="#cfc6a6" w={9} /><circle cx={690} cy={1636} r={24} fill="#8a5a2a" stroke={INK} strokeWidth={8} /><circle cx={740} cy={1642} r={24} fill="#8a5a2a" stroke={INK} strokeWidth={8} /></g>{hands(1810, 3)}</>) };
    }
    case "monster_leans": return as("close");
    default: return as("last"); // monster_face
  }
};

const Card: React.FC<{ f: number; s: StoryInfo }> = ({ f, s }) => {
  const a = snap(f, 0, 9, 220), b = snap(f, 7, 9, 220), d = snap(f, 12, 9, 220);
  const box = (n: number, t: string, u: number, c: string) => <div style={{ width: 440, minHeight: 250, borderRadius: 28, border: `10px solid ${c}`, color: c, background: "#0d0a0fdd", display: "flex", alignItems: "center", justifyContent: "center", textAlign: "center", fontSize: t.length > 14 ? 50 : 60, lineHeight: 1.12, padding: 24, position: "relative", transform: `scale(${0.6 + 0.4 * u})`, opacity: Math.min(1, u * 2), boxSizing: "border-box" }}><div style={{ position: "absolute", top: -52, width: 88, height: 88, borderRadius: 44, background: c, color: "#0d0a0f", fontSize: 50, display: "flex", alignItems: "center", justifyContent: "center" }}>{n}</div>{t.toUpperCase()}</div>;
  return (
    <AbsoluteFill style={{ background: "#08070b", fontFamily: "Archivo" }}>
      <svg width={1080} height={1920} viewBox="0 0 1080 1920" style={{ position: "absolute", opacity: 0.45 }}><Defs /><g filter="url(#boil)" transform="translate(540,1130) scale(1.75)"><CreatureHead kind={s.creature} jaw={0.2} /></g><rect width={1080} height={1920} fill="#08070b" opacity={0.45} /></svg>
      <div style={{ position: "absolute", top: 470, width: "100%", textAlign: "center", color: "#fff", fontSize: 122, lineHeight: 1.04, transform: `scale(${0.6 + 0.4 * a})`, WebkitTextStroke: "18px #08070b", paintOrder: "stroke fill" }}>WHAT DO<br /><span style={{ color: "#e8483f" }}>YOU DO?</span></div>
      <div style={{ position: "absolute", top: 860, width: "100%", display: "flex", gap: 50, justifyContent: "center" }}>{box(1, s.card_a || "Run", b, "#ffffff")}{box(2, s.card_b || "Stay still", d, "#ffd34d")}</div>
      <div style={{ position: "absolute", top: 1190, width: "100%", textAlign: "center", color: "#fff", fontSize: 48, opacity: d }}>COMMENT 1 OR 2</div>
      <Finish dark={0.7} />
    </AbsoluteFill>
  );
};

const z0Of = (q: Shot) => q.z?.[0] ?? 1;
const CAP: Record<string, string> = { narrator: "#ffffff", creature: "#a9e8b8", kid: "#9fd0f5" };
const fonts = `@font-face{font-family:Archivo;src:url(${staticFile("quill/ArchivoBlack-Regular.ttf")})}@font-face{font-family:Hand;src:url(${staticFile("quill/Handwriting.ttf")})}`;

export const QuillStory: React.FC<StoryProps> = ({ story: s, sections, captions, talk, vol, cardStart }) => {
  const f = useCurrentFrame();
  if (!sections.length || f >= cardStart) return <><style>{fonts}</style><Card f={Math.max(0, f - cardStart)} s={s} /></>;
  const i = Math.max(0, sections.findIndex((x) => f >= x.start && f < x.end)), sec = sections[i];
  const len = Math.max(1, Math.min(sec.end, cardStart) - sec.start), lf = f - sec.start;
  const who = talk.find((t) => f >= t.start && f < t.end)?.speaker;
  const v = Math.min(1, Math.max(0, ((vol[f] ?? 0) - 0.05) * 1.25));
  const ctx: Ctx = { f, lf, len, line: sec.line, s, k: lookOf(s.title, s.who), jawP: who && !["narrator", "creature", "kid"].includes(who) ? v : 0, jawM: who === "creature" || (sec.shot && who?.endsWith("_mimic")) ? v : 0 };
  const shot = sec.shot ? taleShot(sec.shot, sec.text ?? "", ctx) : shotFor(sec.role, ctx);
  // Nothing holds one angle for more than about five seconds: long lines get a hard cut to a tighter one.
  const cutIn = sec.shot && len > 150 && lf > len * 0.52 && z0Of(shot) < 1.4 && !/note|clock|phone|count|drawing|camera|mirror/.test(sec.shot) ? 1.32 : 1;
  const live = sec.shot ? 1 + 0.07 * (lf / len) + 0.045 * snap(lf, Math.round(len * 0.3), 9, 200) : 1 + 0.04 * (lf / len), sway = sec.shot ? 2.1 : 1.4;
  const [z0, z1] = shot.z ?? [1, 1.06], z = (z0 + (z1 - z0) * Math.min(1, lf / len)) * (sec.zoom ?? 1) * cutIn * live, [cx, cy] = shot.at ?? [540, 900], sh = (shot.shake ?? 0) + (sec.shake ? 5 : 0);
  // Keep the zoom point where it is at z=1, but slide off-center subjects toward the middle for tight shots.
  const pull = Math.min(1, Math.max(0, z - 1) * 0.95);
  const tx = cx + (540 - cx) * pull + (Math.sin(f * 0.055) * 6 + Math.sin(f * 0.13) * 2.5) * sway + Math.sin(f * 2.4) * sh;
  const ty = cy + (880 - cy) * pull + Math.cos(f * 0.047) * 7 * sway + Math.sin(f * 0.11) * 3 * sway + Math.cos(f * 2.9) * sh;
  const cue = captions.find((q) => f >= q.start && f < q.end);
  return (
    <AbsoluteFill style={{ background: "#0b090c" }}>
      <style>{fonts}</style>
      <svg width={1080} height={1920} viewBox="0 0 1080 1920" style={{ position: "absolute" }}><Defs /><g transform={`translate(${tx},${ty}) rotate(${shot.tilt ?? 0}) scale(${z}) translate(${-cx},${-cy})`}>{shot.body}</g></svg>
      <Finish />
      {cue && <div style={{ position: "absolute", top: 1270, width: "100%", textAlign: "center", fontFamily: "Archivo", fontSize: 72, color: CAP[cue.speaker] ?? "#ffd34d", WebkitTextStroke: "17px #0b0908", paintOrder: "stroke fill" }}>{cue.text}</div>}
    </AbsoluteFill>
  );
};
