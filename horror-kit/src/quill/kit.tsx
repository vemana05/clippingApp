// Reusable drawing kit: outlines, limbs, hands, boil filter, captions.
import React from "react";
import { AbsoluteFill, Img, staticFile, useCurrentFrame } from "remotion";

export const INK = "#15100d";
export type Pt = [number, number];

/** Outlined path. */
export const P: React.FC<{ d: string; f?: string; w?: number; s?: string; o?: number }> = ({ d, f = "none", w = 9, s = INK, o = 1 }) => (
  <path d={d} fill={f} stroke={w ? s : "none"} strokeWidth={w} strokeLinejoin="round" strokeLinecap="round" opacity={o} />
);
export const poly = (p: Pt[]) => "M" + p.map((q) => q.join(",")).join("L") + "Z";

/** Smooth tube through points: arms, sleeves, fingers. */
export const Limb: React.FC<{ pts: Pt[]; w: number; c: string; ol?: number; shade?: string }> = ({ pts, w, c, ol = 9, shade }) => {
  let d = `M${pts[0]}`;
  for (let i = 1; i < pts.length - 1; i++) {
    const [a, b, n] = [pts[i - 1], pts[i], pts[i + 1]];
    const k = 0.72;
    d += `L${a[0] + (b[0] - a[0]) * k},${a[1] + (b[1] - a[1]) * k}Q${b} ${n[0] + (b[0] - n[0]) * k},${n[1] + (b[1] - n[1]) * k}`;
  }
  d += `L${pts[pts.length - 1]}`;
  const base = { d, fill: "none", strokeLinejoin: "round" as const, strokeLinecap: "round" as const };
  return (
    <>
      <path {...base} stroke={INK} strokeWidth={w + ol * 2} />
      <path {...base} stroke={c} strokeWidth={w} />
      {shade && <path {...base} stroke={shade} strokeWidth={w * 0.3} transform={`translate(${w * 0.28},0)`} />}
    </>
  );
};

/** A sharpened pencil pointing down (+y) from 0,0. */
export const Pencil: React.FC<{ len: number; w?: number; ol?: number }> = ({ len, w = 26, ol = 7 }) => {
  const b = len - w * 1.9;
  return (
    <g>
      <P d={`M${-w / 2},0L${w / 2},0L${w / 2},${b}L0,${len}L${-w / 2},${b}Z`} f="#d8b483" w={ol} />
      <path d={`M${-w / 2},0H${w / 2}V${b}l${-w / 4},${w * 0.25}l${-w / 4},${-w * 0.25}l${-w / 4},${w * 0.25}l${-w / 4},${-w * 0.25}Z`} fill="#b8892f" />
      <path d={`M${w / 6},0H${w / 2}V${b}l${-w / 4},${w * 0.25}Z`} fill="#8a6420" />
      <path d={`M${-w * 0.17},${len - w * 0.64}L${w * 0.17},${len - w * 0.64}L0,${len}Z`} fill={INK} stroke={INK} strokeWidth={ol * 0.6} strokeLinejoin="round" />
    </g>
  );
};

/** The child's hand resting palm-down, fingers pointing up. */
export const KidHand: React.FC<{ flip?: boolean; curl?: number }> = ({ flip, curl = 0 }) => {
  const skin = "#d39a72";
  return (
    <g transform={flip ? "scale(-1,1)" : undefined}>
      <Limb pts={[[-70, 420], [-20, 80]]} w={136} c="#8c4526" shade="#6d331c" />
      {[330, 230, 130].map((y) => <P key={y} d={`M${-118 - (y - 330) * 0.15 - 8},${y - 8}q70,26 136,12`} s="#c98a3a" w={16} />)}
      <P d="M-92,62q74,34 148,6l6,34q-78,34 -160,2Z" f="#743819" w={8} />
      <Limb pts={[[44, 12], [92, -30], [100, -74 + curl * 30]]} w={38} c={skin} ol={8} />
      {[[-54, -44, -74, -128], [-20, -56, -26, -160], [16, -54, 22, -152], [46, -40, 62, -118]].map(([a, b, c, d], i) => (
        <Limb key={i} pts={[[a, b + 30], [c, d + curl * 60]]} w={36} c={skin} ol={8} />
      ))}
      <P d="M-76,-30C-92,30 -84,70 -60,82C-20,98 30,94 54,76C78,50 76,-6 62,-36C20,-64 -40,-62 -76,-30Z" f={skin} w={8} />
      <path d="M-68,-34C-30,-56 20,-56 56,-32L52,10C10,-6 -30,-6 -66,10Z" fill={skin} />
      <path d="M36,-20C66,20 60,60 40,80C70,66 80,20 62,-28Z" fill="#a8704e" opacity={0.7} />
      {[-52, -18, 18, 46].map((x) => <P key={x} d={`M${x - 9},-30q9,-8 18,0`} s="#9a6040" w={5} />)}
    </g>
  );
};

/** Wobbling hand-drawn line. Re-seeded every 4 frames. */
export const Boil: React.FC<{ id: string; amt?: number; still?: boolean; fit?: boolean }> = ({ id, amt = 9, still, fit }) => {
  const f = useCurrentFrame();
  return (
    <filter id={id} {...(fit ? { x: "-15%", y: "-15%", width: "130%", height: "130%" } : { filterUnits: "userSpaceOnUse" as const, x: -100, y: -100, width: 1280, height: 2120 })}>
      <feTurbulence type="fractalNoise" baseFrequency={0.014} numOctaves={2} seed={still ? 3 : (Math.floor(f / 4) % 5) + 1} result="n" />
      <feDisplacementMap in="SourceGraphic" in2="n" scale={amt} xChannelSelector="R" yChannelSelector="G" />
    </filter>
  );
};

export const Finish: React.FC<{ dark?: number }> = ({ dark = 0.85 }) => {
  const f = useCurrentFrame();
  return (
    <>
      <Img src={staticFile(`quill/grain${Math.floor(f / 3) % 3}.png`)} style={{ position: "absolute", width: "100%", height: "100%", mixBlendMode: "overlay", opacity: 0.55 }} />
      <AbsoluteFill style={{ background: `radial-gradient(ellipse 72% 62% at 50% 46%, transparent 45%, rgba(4,3,6,${dark}) 112%)` }} />
    </>
  );
};

const COLORS: Record<string, string> = { mom: "#ffffff", kid: "#ffd34d", quill: "#a9e8b8" };
export const Caption: React.FC<{ lines: { speaker: string; text: string; start: number; end: number }[]; breaks?: Record<string, string> }> = ({ lines, breaks = {} }) => {
  const t = useCurrentFrame() / 30;
  const l = lines.find((q) => t >= q.start - 0.05 && t < q.end + 0.15);
  if (!l) return null;
  return (
    <div style={{ position: "absolute", top: l.text.startsWith("Time") ? 1425 : 1235, width: "100%", textAlign: "center", fontFamily: "Archivo", fontSize: 66, lineHeight: 1.18, color: COLORS[l.speaker], whiteSpace: "pre-line", WebkitTextStroke: "16px #0b0908", paintOrder: "stroke fill" }}>
      {breaks[l.text] ?? l.text}
    </div>
  );
};
