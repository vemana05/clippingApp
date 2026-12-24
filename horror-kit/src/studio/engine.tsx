// Studio engine: story-agnostic. Every story brings its own cast, sets and scenes; this file never changes per story.
import React, { createContext, useContext } from "react";
import { AbsoluteFill, Img, interpolate, spring, staticFile, useCurrentFrame } from "remotion";

export type Pt = [number, number];
export type Theme = { ink: string; line: number; accent: string; caption: string; grain: number; vignette: number };
export const THEME: Theme = { ink: "#17131c", line: 6, accent: "#ff6a4d", caption: "#ffffff", grain: 0.38, vignette: 0.78 };

/** What every scene receives. Actions are timed to the spoken words with on(), so picture and voice always land together. */
export type Ctx = {
  f: number; // frame inside this scene
  g: number; // frame of the whole video
  len: number;
  u: number; // 0..1 through the scene
  on: (word: RegExp, fallback?: number, nth?: number) => number; // frame (in this scene) a word is spoken
  talk: (who?: string) => number; // 0..1 mouth opening for a speaker
  who?: string;
};
export type Scene = React.FC<{ c: Ctx }>;

export const mix = (f: number, a: number, b: number, x: number, y: number) => interpolate(f, [a, Math.max(a + 0.001, b)], [x, y], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
export const ease = (f: number, a: number, b: number, x = 0, y = 1) => { const k = mix(f, a, b, 0, 1); return x + (y - x) * (k * k * (3 - 2 * k)); };
/** Hold, then move suddenly, overshoot and settle. */
export const snap = (f: number, at: number, damping = 10, stiffness = 170) => (f < at ? 0 : spring({ frame: f - at, fps: 30, config: { damping, stiffness, mass: 0.6 } }));
export const wob = (f: number, speed = 1, seed = 0) => Math.sin(f * 0.05 * speed + seed) * 0.6 + Math.sin(f * 0.023 * speed + seed * 2.1) * 0.4;
export const rnd = (i: number) => { const x = Math.sin(i * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };

// ---------------------------------------------------------------- camera
export type Key = { f: number; x?: number; y?: number; z?: number; r?: number; cut?: boolean };
const CamCtx = createContext({ x: 540, y: 960, z: 1, r: 0 });
/** Camera with keys. x,y: the point in the set that sits mid-frame. cut: jump there instead of moving. */
export const Cam: React.FC<{ c: Ctx; keys: Key[]; shake?: number; children: React.ReactNode }> = ({ c, keys, shake = 0, children }) => {
  const ks = keys.map((k, i) => ({ x: 540, y: 960, z: 1, r: 0, ...Object.assign({}, ...keys.slice(0, i + 1)), cut: k.cut, f: k.f }));
  let i = 0; while (i < ks.length - 1 && c.f >= ks[i + 1].f) i++;
  const a = ks[i], b = ks[i + 1], still = !b || b.cut;
  const go = (p: "x" | "y" | "z" | "r") => (still ? a[p] : ease(c.f, a.f, b.f, a[p], b[p]));
  // Even a locked shot breathes: slow push and a hand-held drift.
  const push = 1 + 0.05 * mix(c.f, a.f, still && b ? b.f : c.len, 0, 1);
  const cam = { x: go("x") + wob(c.g, 0.9) * 7 + Math.sin(c.g * 2.3) * shake, y: go("y") + wob(c.g, 0.8, 2) * 8 + Math.cos(c.g * 2.9) * shake, z: go("z") * push, r: go("r") + wob(c.g, 0.5, 4) * 0.25 };
  return <CamCtx.Provider value={cam}><svg width={1080} height={1920} viewBox="0 0 1080 1920" style={{ position: "absolute" }}><Defs /><g transform={`rotate(${cam.r} 540 960)`}>{children}</g></svg></CamCtx.Provider>;
};
/** Parallax plane. d: 0 = painted on the sky, 1 = where the characters stand, above 1 = close to the lens. */
/** Drawn over the shot and fixed to the screen: a curtain, a keyhole, fingers over the lens. Goes after </Cam>, inside <>...</>. */
export const Front: React.FC<{ children: React.ReactNode }> = ({ children }) => <svg width={1080} height={1920} viewBox="0 0 1080 1920" style={{ position: "absolute" }}>{children}</svg>;
export const Layer: React.FC<{ d?: number; o?: number; blur?: number; children: React.ReactNode }> = ({ d = 1, o = 1, blur, children }) => {
  const k = useContext(CamCtx), z = 1 + (k.z - 1) * d;
  return <g opacity={o} style={blur ? { filter: `blur(${blur}px)` } : undefined} transform={`translate(540,960) scale(${z}) translate(${-(540 + (k.x - 540) * d)},${-(960 + (k.y - 960) * d)})`}>{children}</g>;
};

// ---------------------------------------------------------------- drawing
export const P: React.FC<{ d: string; f?: string; s?: string; w?: number; o?: number }> = ({ d, f = "none", s = THEME.ink, w = THEME.line, o = 1 }) => <path d={d} fill={f} stroke={w ? s : "none"} strokeWidth={w} strokeLinejoin="round" strokeLinecap="round" opacity={o} />;
export const poly = (p: Pt[]) => "M" + p.map((q) => q.join(",")).join("L") + "Z";
export const Tube: React.FC<{ p: Pt[]; w: number; c: string; sh?: string; line?: number; w2?: number }> = ({ p, w, c, sh, line = THEME.line }) => {
  let d = `M${p[0]}`;
  for (let i = 1; i < p.length - 1; i++) { const [a, b, n] = [p[i - 1], p[i], p[i + 1]], k = 0.7; d += `L${a[0] + (b[0] - a[0]) * k},${a[1] + (b[1] - a[1]) * k}Q${b} ${n[0] + (b[0] - n[0]) * k},${n[1] + (b[1] - n[1]) * k}`; }
  d += `L${p[p.length - 1]}`;
  const q = { d, fill: "none", strokeLinejoin: "round" as const, strokeLinecap: "round" as const };
  return <>{line > 0 && <path {...q} stroke={THEME.ink} strokeWidth={w + line * 2} />}<path {...q} stroke={c} strokeWidth={w} />{sh && <path {...q} stroke={sh} strokeWidth={w * 0.34} transform={`translate(${w * 0.25},0)`} opacity={0.8} />}</>;
};
const Defs: React.FC = () => (
  <defs>
    <radialGradient id="glow"><stop offset="0" stopColor="#ffd08a" stopOpacity="0.95" /><stop offset="0.3" stopColor="#ffab52" stopOpacity="0.42" /><stop offset="1" stopColor="#ff9a3d" stopOpacity="0" /></radialGradient>
    <radialGradient id="cold"><stop offset="0" stopColor="#cfe0ff" stopOpacity="0.8" /><stop offset="0.35" stopColor="#8fb0ee" stopOpacity="0.28" /><stop offset="1" stopColor="#7fa0e6" stopOpacity="0" /></radialGradient>
    <radialGradient id="red"><stop offset="0" stopColor="#ff3a28" stopOpacity="0.7" /><stop offset="1" stopColor="#ff3a28" stopOpacity="0" /></radialGradient>
    <linearGradient id="fadeDown" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#000" stopOpacity="0" /><stop offset="1" stopColor="#000" stopOpacity="1" /></linearGradient>
  </defs>
);
/** Pool of light. kind: glow (lamp, fire), cold (moon), red (danger). flicker 0..1. */
export const Light: React.FC<{ x: number; y: number; r: number; kind?: "glow" | "cold" | "red"; o?: number; flicker?: number; ry?: number }> = ({ x, y, r, kind = "glow", o = 0.8, flicker = 0, ry }) => {
  const f = useCurrentFrame();
  return <ellipse cx={x} cy={y} rx={r} ry={ry ?? r} fill={`url(#${kind})`} opacity={o * (1 - flicker * (0.12 * Math.abs(Math.sin(f * 0.9)) + (rnd(Math.floor(f / 3)) > 0.93 ? 0.4 : 0)))} style={{ mixBlendMode: "screen" }} />;
};
/** Even tint over everything drawn before it. Use it to turn a day set into night. */
export const Tint: React.FC<{ c?: string; o?: number; mode?: "multiply" | "normal" | "screen" | "overlay" }> = ({ c = "#1b2450", o = 0.6, mode = "multiply" }) => <path d="M-2000,-2000H4000V5000H-2000Z" fill={c} opacity={o} style={{ mixBlendMode: mode }} />;
export const Sky: React.FC<{ stops: string[]; id: string }> = ({ stops, id }) => <><defs><linearGradient id={id} x1="0" y1="0" x2="0" y2="1">{stops.map((s, i) => <stop key={i} offset={i / (stops.length - 1)} stopColor={s} />)}</linearGradient></defs><path d="M-900,-700H2000V1900H-900Z" fill={`url(#${id})`} /></>;
export const Stars: React.FC<{ n?: number; o?: number }> = ({ n = 90, o = 1 }) => { const f = useCurrentFrame(); return <g fill="#e8ecff" opacity={o}>{Array.from({ length: n }, (_, i) => <circle key={i} cx={-500 + rnd(i) * 2100} cy={-400 + rnd(i + 500) * 1300} r={1.4 + rnd(i + 900) * 2.6} opacity={0.35 + 0.5 * Math.abs(Math.sin(f * 0.03 + i))} />)}</g>; };
/** Dust, snow, embers or feathers drifting across the frame. */
export const Drift: React.FC<{ n?: number; c?: string; size?: number; vx?: number; vy?: number; o?: number; feather?: boolean }> = ({ n = 40, c = "#ffe2b0", size = 4, vx = 0.5, vy = -0.4, o = 0.5, feather }) => {
  const f = useCurrentFrame();
  return <g opacity={o}>{Array.from({ length: n }, (_, i) => { const sp = 0.5 + rnd(i + 40), W = 1300, H = 2100, x = (((rnd(i) * W + f * vx * sp * 3 + Math.sin(f * 0.02 + i) * 40) % W) + W) % W - 110, y = (((rnd(i + 70) * H + f * vy * sp * 3) % H) + H) % H - 90, r = size * (0.5 + rnd(i + 11)); return feather ? <path key={i} transform={`translate(${x},${y}) rotate(${Math.sin(f * 0.04 + i * 2) * 60 + i * 40}) scale(${r / 6})`} d="M0,-34C15,-18 13,14 0,36C-13,14 -15,-18 0,-34Z" fill={c} stroke={THEME.ink} strokeWidth={3} /> : <circle key={i} cx={x} cy={y} r={r} fill={c} opacity={0.3 + 0.7 * rnd(i + 3)} />; })}</g>;
};
/** Clump of leaves or grass made of many small strokes, so big shapes never look flat. */
export const Tuft: React.FC<{ x: number; y: number; n?: number; h?: number; w?: number; c: string; seed?: number; sway?: number }> = ({ x, y, n = 9, h = 46, w = 60, c, seed = 0, sway = 1 }) => { const f = useCurrentFrame(); return <g stroke={c} strokeWidth={5} strokeLinecap="round" fill="none">{Array.from({ length: n }, (_, i) => { const a = (i / (n - 1) - 0.5) * 2, q = h * (0.6 + rnd(seed + i) * 0.6), s = Math.sin(f * 0.05 + seed + i * 0.4) * 5 * sway; return <path key={i} d={`M${x + a * w * 0.4},${y}Q${x + a * w * 0.5},${y - q * 0.6} ${x + a * w + s},${y - q}`} />; })}</g>; };

// ---------------------------------------------------------------- finish
const Finish: React.FC = () => { const f = useCurrentFrame(); return <><Img src={staticFile(`quill/grain${Math.floor(f / 3) % 3}.png`)} style={{ position: "absolute", width: "100%", height: "100%", mixBlendMode: "overlay", opacity: THEME.grain }} /><AbsoluteFill style={{ background: `radial-gradient(ellipse 78% 66% at 50% 45%, transparent 42%, rgba(3,3,8,${THEME.vignette}) 115%)` }} /><AbsoluteFill style={{ background: "linear-gradient(to bottom, transparent 60%, rgba(3,3,8,.55) 100%)" }} /></>; };
/** Words appear dim, light up as they are spoken, and the current one takes the accent color. */
const Captions: React.FC<{ words: [number, string][]; g: number; ends: number[] }> = ({ words, g, ends }) => {
  const rows: { w: [number, string][]; a: number; b: number }[] = [];
  for (const w of words) { const r = rows[rows.length - 1], last = r?.w[r.w.length - 1]; const cut = ends.some((e) => last && last[0] < e && w[0] >= e); if (!r || cut || r.w.length >= 4 || r.w.reduce((n, q) => n + q[1].length + 1, w[1].length) > 19 || /[.!?…]["”]?$/.test(last![1]) || (r.w.length >= 2 && /,["”]?$/.test(last![1])) || w[0] - last![0] > 26) rows.push({ w: [w], a: w[0], b: 0 }); else r.w.push(w); }
  rows.forEach((r, i) => { const l = r.w[r.w.length - 1][0], n = rows[i + 1]?.a ?? l + 40; r.b = Math.min(n, l + 30); });
  const r = rows.find((q) => g >= Math.max(q.a - 2, ...ends.filter((e) => e <= q.a)) && g < q.b); if (!r) return null;
  const now = r.w.reduce((n, q, i) => (g >= q[0] - 1 ? i : n), 0);
  return <div style={{ position: "absolute", top: 1420, width: "100%", textAlign: "center", fontFamily: "Studio", fontSize: 76, fontWeight: 700, letterSpacing: -1, textShadow: "0 5px 0 rgba(0,0,0,.55), 0 0 26px rgba(0,0,0,.85)", transform: `translateY(${mix(g, r.a - 2, r.a + 3, 10, 0)}px)` }}>{r.w.map((q, i) => <span key={i} style={{ color: i === now ? THEME.accent : THEME.caption, opacity: i > now ? 0.38 : 1, margin: "0 10px" }}>{q[1].replace(/[“”"]/g, "")}</span>)}</div>;
};

export type StudioProps = { story: { title: string; studio?: string; card_a?: string; card_b?: string; card_q?: string }; sections: { role: string; shot?: string; line: string; start: number; end: number }[]; words: [number, string][]; talk: { start: number; end: number; speaker: string }[]; vol: number[]; cardStart: number; total: number; captions?: unknown };
export type Story = { scenes: Record<string, Scene>; card: Scene; theme?: Partial<Theme> };

export const Player: React.FC<StudioProps & { stories: Record<string, Story> }> = (p) => {
  const g = useCurrentFrame(), S = p.stories[p.story.studio ?? ""];
  if (!S) throw new Error(`No story folder registered for "${p.story.studio}" in studio/stories/index.ts`);
  Object.assign(THEME, S.theme ?? {});
  const card = g >= p.cardStart, i = Math.max(0, p.sections.findIndex((s) => g >= s.start && g < s.end)), sec = p.sections[i];
  const start = card ? p.cardStart : sec.start, end = card ? p.total : Math.min(sec.end, p.cardStart), len = Math.max(1, end - start), f = g - start;
  const mine = p.words.filter((w) => w[0] >= start - 2 && w[0] < end), v = Math.min(1, Math.max(0, ((p.vol[g] ?? 0) - 0.05) * 1.25)), who = p.talk.find((t) => g >= t.start && g < t.end)?.speaker;
  const c: Ctx = { f, g, len, u: f / len, who, on: (re, fb = 0.4, nth = 0) => { const h = mine.filter((w) => re.test(w[1])); return h[nth] ? Math.max(0, h[nth][0] - start) : Math.round(len * fb); }, talk: (n) => (who && who !== "narrator" && (!n || who === n || who.startsWith(n + "_")) ? v : 0) };
  const Shot = card ? S.card : S.scenes[sec.shot ?? sec.role];
  if (!Shot) throw new Error(`Story "${p.story.studio}" has no scene called "${sec.shot ?? sec.role}"`);
  return (
    <AbsoluteFill style={{ background: "#07070c" }}>
      <style>{`@font-face{font-family:Studio;src:url(${staticFile("quill/ArchivoBlack-Regular.ttf")})}@font-face{font-family:Hand;src:url(${staticFile("quill/Handwriting.ttf")})}`}</style>
      <Shot c={c} /><Finish />
      {!card && <Captions words={p.words} g={g} ends={p.sections.map((s) => s.start)} />}
      {card && <Choice a={p.story.card_a ?? "Run"} b={p.story.card_b ?? "Stay"} q={p.story.card_q ?? "WHAT DO YOU DO?"} f={f} />}
    </AbsoluteFill>
  );
};
const Choice: React.FC<{ a: string; b: string; q: string; f: number }> = ({ a, b, q, f }) => { const k = snap(f, 0), k1 = snap(f, 7), k2 = snap(f, 12); const box = (n: number, t: string, c: string, u: number) => <div style={{ width: 440, minHeight: 210, border: `9px solid ${c}`, borderRadius: 26, background: "rgba(8,7,12,.86)", color: c, fontSize: 56, lineHeight: 1.1, display: "flex", alignItems: "center", justifyContent: "center", textAlign: "center", padding: 20, boxSizing: "border-box", transform: `scale(${0.6 + 0.4 * u})`, opacity: Math.min(1, u * 2), position: "relative" }}><div style={{ position: "absolute", top: -46, width: 80, height: 80, borderRadius: 40, background: c, color: "#0b0a10", fontSize: 46, display: "flex", alignItems: "center", justifyContent: "center" }}>{n}</div>{t.toUpperCase()}</div>; return <AbsoluteFill style={{ fontFamily: "Studio" }}><div style={{ position: "absolute", top: 300, width: "100%", textAlign: "center", color: "#fff", fontSize: 104, lineHeight: 1.05, whiteSpace: "pre-line", textShadow: "0 8px 0 rgba(0,0,0,.6)", transform: `scale(${0.7 + 0.3 * k})` }}>{q}</div><div style={{ position: "absolute", top: 1330, width: "100%", display: "flex", gap: 44, justifyContent: "center" }}>{box(1, a, "#ffffff", k1)}{box(2, b, THEME.accent, k2)}</div><div style={{ position: "absolute", top: 1590, width: "100%", textAlign: "center", color: "#fff", fontSize: 46, opacity: k2 }}>COMMENT 1 OR 2</div></AbsoluteFill>; };
