// The monsters. Each is a head (same scale as the people) plus a body. Add a new one by adding to HEADS and BODY.
import React from "react";
import { INK, Limb, P, Pt } from "../kit";
import { HumanHead, HumanTorso, lookOf, seeded } from "./people";

type H = { jaw?: number; look?: Pt };
const Tooth: React.FC<{ x: number; y: number; w: number; l: number }> = ({ x, y, w, l }) => <path d={`M${x - w},${y}H${x + w}L${x},${y + l}Z`} fill="#ddd2b2" stroke={INK} strokeWidth={5} strokeLinejoin="round" />;

/** The Hollow Man: a smooth face that splits down the middle. */
const Hollow: React.FC<H> = ({ jaw = 0, look = [0, 0] }) => {
  const g = 13 + jaw * 92;
  const edge = (y: number) => g * Math.sqrt(Math.max(0, 1 - ((y - 60) / 190) ** 2));
  return (
    <g>
      <P d={`M0,-330C150,-326 ${182 + g * 0.2},-80 ${152 + g * 0.3},90C126,240 60,304 0,306C-60,304 -126,240 ${-152 - g * 0.3},90C${-182 - g * 0.2},-80 -150,-326 0,-330Z`} f="#c6bfa9" w={12} />
      <path d={`M30,-326C150,-310 ${178 + g * 0.2},-80 ${148 + g * 0.3},90C124,236 60,298 6,300C80,240 118,120 116,-20C112,-170 90,-270 30,-326Z`} fill="#938b73" opacity={0.75} />
      {[-72, 72].map((x) => <g key={x}><ellipse cx={x} cy={-84} rx={40} ry={48} fill="#8a8169" /><ellipse cx={x} cy={-84} rx={28} ry={36} fill="#0a0709" stroke={INK} strokeWidth={7} /><circle cx={x + look[0]} cy={-80 + look[1]} r={7} fill="#fff3cf" /></g>)}
      <P d="M-108,-170q34,-22 74,-2M108,-170q-34,-22 -74,-2M-96,-206q30,-12 60,0M96,-206q-30,-12 -60,0" s="#8a8169" w={7} />
      <P d={`M0,-130C${g * 1.5},-60 ${g * 1.5},180 0,250C${-g * 1.5},180 ${-g * 1.5},-60 0,-130Z`} f="#22080c" w={11} />
      {jaw > 0.12 && [-60, -24, 12, 48, 84, 120, 156, 190].map((y) => { const e = edge(y) * 1.08, l = e * 0.72; return <g key={y} fill="#ddd2b2" stroke={INK} strokeWidth={5} strokeLinejoin="round"><path d={`M${-e},${y - 15}V${y + 15}L${-e + l},${y}Z`} /><path d={`M${e},${y + 3}V${y + 33}L${e - l},${y + 18}Z`} /></g>; })}
      {jaw <= 0.12 && [-84, -44, -4, 36, 76, 116, 156, 196].map((y) => <P key={y} d={`M-26,${y - 8}L26,${y + 8}`} w={7} />)}
      <P d="M-120,130q-20,40 6,80M-60,-300q10,30 -8,58l16,26" s="#7d745d" w={6} />
    </g>
  );
};

/** La Llorona: soaked hair, veil, endless tears. */
const Llorona: React.FC<H> = ({ jaw = 0, look = [0, 0] }) => {
  const m = 26 + jaw * 118;
  return (
    <g>
      <P d="M0,-330C160,-330 214,-190 212,-20C216,160 236,300 204,470L150,430L120,500L80,440L40,490L0,440L-44,494L-84,436L-122,500L-154,428L-206,468C-236,300 -216,160 -212,-20C-214,-190 -160,-330 0,-330Z" f="#15141c" w={11} />
      <P d={`M-122,-110C-140,40 -120,${130 + jaw * 40} -64,${214 + jaw * 90}C-30,${246 + jaw * 100} 30,${246 + jaw * 100} 64,${214 + jaw * 90}C120,${130 + jaw * 40} 140,40 122,-110C90,-214 -90,-214 -122,-110Z`} f="#a9b0a6" w={11} />
      <path d={`M122,-110C140,40 120,${130 + jaw * 40} 64,${214 + jaw * 90}C44,${236 + jaw * 96} 24,${240 + jaw * 96} 4,${240 + jaw * 96}C74,150 96,60 84,-150Z`} fill="#727c78" opacity={0.75} />
      {[-56, 56].map((x) => <g key={x}><ellipse cx={x} cy={-36} rx={44} ry={54} fill="#5c6664" /><ellipse cx={x} cy={-34} rx={32} ry={44} fill="#07070a" stroke={INK} strokeWidth={7} /><circle cx={x + look[0]} cy={-28 + look[1]} r={8} fill="#dfe8df" /><P d={`M${x - 12},8C${x - 20},70 ${x - 4},110 ${x - 14},${168 + jaw * 40}M${x + 12},10C${x + 6},50 ${x + 18},80 ${x + 10},124`} s="#1b1f26" w={9} /></g>)}
      <P d="M-96,-116Q-60,-128 -28,-96M96,-116Q60,-128 28,-96" w={11} />
      <P d="M0,-10C-4,24 -18,40 -10,54Q2,62 14,54" s="#3b4442" w={7} />
      <P d={`M0,${98}C${30 + jaw * 22},98 ${34 + jaw * 26},${98 + m} 0,${104 + m}C${-34 - jaw * 26},${98 + m} ${-30 - jaw * 22},98 0,98Z`} f="#12070b" w={10} />
      {jaw > 0.1 && [-22, 0, 22].map((x) => <Tooth key={x} x={x} y={102 + Math.abs(x) * 0.2} w={9} l={20 + jaw * 16} />)}
      <P d="M-130,-60C-150,60 -128,190 -150,330C-104,250 -92,120 -104,-20ZM130,-60C150,60 128,190 150,330C104,250 92,120 104,-20ZM-40,-210C-86,-140 -112,-60 -92,60C-76,-40 -40,-120 -12,-200Z" f="#1b1a24" w={8} />
      <P d="M-60,-300C-120,-240 -170,-120 -176,60M60,-300C120,-240 170,-120 176,60M-20,-310C-60,-280 -100,-220 -120,-150" s="#3a3a4c" w={7} />
      <path d="M0,-352C190,-350 246,-180 250,40C262,200 270,330 244,430C226,250 204,80 168,-60C120,-190 -120,-190 -168,-60C-204,80 -226,250 -244,430C-270,330 -262,200 -250,40C-246,-180 -190,-350 0,-352Z" fill="#c9cbbe" stroke={INK} strokeWidth={10} opacity={0.93} />
      <P d="M-160,-70C-116,-196 116,-196 160,-70" s="#8f958c" w={8} />
      {[-150, -106, -56, 0, 56, 106, 150].map((x) => <circle key={x} cx={x} cy={-72 - 92 * (1 - (x / 172) ** 2)} r={13} fill="#c9cbbe" stroke={INK} strokeWidth={6} />)}
      <P d="M-216,-60C-226,90 -240,200 -240,330M216,-60C226,90 240,200 240,330M-120,-290C-170,-230 -200,-150 -208,-80" s="#8f958c" w={6} />
    </g>
  );
};

/** The Rougarou: a man's body under a wolf's head. */
const Rougarou: React.FC<H> = ({ jaw = 0, look = [0, 0] }) => {
  const d = jaw * 96, F = "#4b3628", D = "#30211a", M = "#6a4e39";
  return (
    <g>
      <P d="M-168,-120L-196,-392L-60,-250ZM168,-120L196,-392L60,-250Z" f={F} w={11} /><P d="M-156,-190L-172,-334L-88,-244ZM156,-190L172,-334L88,-244Z" f="#6b3a33" w={7} />
      <P d="M-60,-262L0,-300L60,-262L128,-226L190,-140L170,-110L222,-40L184,-28L226,60L176,58L196,136L132,120L110,190H-110L-132,120L-196,136L-176,58L-226,60L-184,-28L-222,-40L-170,-110L-190,-140L-128,-226Z" f={F} w={11} />
      <path d="M60,-262L128,-226L190,-140L170,-110L222,-40L184,-28L226,60L176,58L196,136L132,120L110,190H40C100,60 110,-120 60,-262Z" fill={D} opacity={0.8} />
      {/* lower jaw */}
      <P d={`M-82,120C-86,${190 + d} -50,${254 + d} 0,${258 + d}C50,${254 + d} 86,${190 + d} 82,120Z`} f={D} w={11} />
      <path d={`M-62,130C-60,${180 + d} -34,${222 + d} 0,${224 + d}C34,${222 + d} 60,${180 + d} 62,130Z`} fill="#2a090d" stroke={INK} strokeWidth={7} />
      <path d={`M-26,${160 + d * 0.5}Q0,${140 + d * 0.5} 26,${160 + d * 0.5}Q24,${212 + d} 0,${214 + d}Q-24,${212 + d} -26,${160 + d * 0.5}Z`} fill="#7d2a2c" />
      {[-46, -24, 24, 46].map((x) => <path key={x} d={`M${x - 9},${210 + d - Math.abs(x) * 0.6}h18l-9,${-26 - jaw * 14}Z`} fill="#ddd2b2" stroke={INK} strokeWidth={5} strokeLinejoin="round" />)}
      {/* snout */}
      <P d="M-66,-60C-80,20 -112,100 -98,150Q-60,176 -20,150Q0,162 20,150Q60,176 98,150C112,100 80,20 66,-60Q0,-96 -66,-60Z" f={M} w={11} />
      {[-78, -50, 50, 78].map((x) => <Tooth key={x} x={x} y={152} w={Math.abs(x) > 60 ? 13 : 9} l={Math.abs(x) > 60 ? 60 : 34} />)}{[-22, 0, 22].map((x) => <Tooth key={x} x={x} y={150} w={8} l={20} />)}
      <P d="M-54,58Q0,36 54,58Q50,104 0,122Q-50,104 -54,58Z" f="#120c0c" w={9} /><path d="M-30,64q14,-10 28,-4" stroke="#6b6160" strokeWidth={8} fill="none" strokeLinecap="round" />
      <P d="M-60,0q24,10 44,-2M60,0q-24,10 -44,-2M-64,26q20,10 36,2M64,26q-20,10 -36,2" s={D} w={7} />
      {[-1, 1].map((s) => <g key={s}><path d={`M${s * 132},-92Q${s * 92},-136 ${s * 44},-70Q${s * 92},-46 ${s * 132},-92Z`} fill="#f0c04a" stroke={INK} strokeWidth={10} strokeLinejoin="round" /><ellipse cx={s * 86 + look[0]} cy={-86 + look[1]} rx={7} ry={21} fill={INK} /><P d={`M${s * 156},-134L${s * 34},-88`} w={18} /></g>)}
      <P d="M-150,-10l-40,20M-140,40l-40,24M150,-10l40,20M140,40l40,24M-30,-250l10,60M30,-250l-10,60M0,-262v50" s={M} w={8} />
    </g>
  );
};

/** The Scarecrow: burlap sack, odd buttons, a stitched mouth that tears open. */
const Scarecrow: React.FC<H> = ({ jaw = 0, look = [0, 0] }) => {
  const g = 14 + jaw * 118, pts = [-104, -70, -35, 0, 35, 70, 104], cy = (x: number) => 92 + 34 * (1 - (x / 110) ** 2);
  return (
    <g>
      {[-1, 1].map((d) => <g key={d}>{[0, 1, 2, 3].map((i) => <P key={i} d={`M${d * 118},${-120 + i * 22}l${d * (74 + (i % 2) * 26)},${24 + i * 26}`} s="#c99a3c" w={13} />)}</g>)}
      <P d={`M-120,-190C-178,-60 -172,110 -122,${210 + jaw * 60}Q0,${290 + jaw * 100} 122,${210 + jaw * 60}C172,110 178,-60 120,-190Z`} f="#a88a58" w={12} />
      <path d={`M120,-190C178,-60 172,110 122,${210 + jaw * 60}Q70,${262 + jaw * 90} 10,${268 + jaw * 96}C90,160 116,0 70,-190Z`} fill="#75592f" opacity={0.75} />
      <P d="M-150,-60q60,14 120,0M20,-140q60,10 116,-6M-140,40q40,10 70,2M-60,220q50,14 110,2M-20,-190q-14,60 2,120" s="#75592f" w={6} />
      <circle cx={-64} cy={-40} r={48} fill="#1b1416" stroke={INK} strokeWidth={10} />{([[-78, -54], [-50, -54], [-78, -26], [-50, -26]] as Pt[]).map(([x, y]) => <circle key={`${x}${y}`} cx={x + look[0] * 0.4} cy={y + look[1] * 0.4} r={7} fill="#e9dca8" />)}
      <circle cx={66} cy={-46} r={34} fill="#8f2f2c" stroke={INK} strokeWidth={10} /><circle cx={66 + look[0]} cy={-46 + look[1]} r={9} fill="#fff3cf" /><P d="M38,-92l56,16M42,-74l48,-20" w={8} />
      <P d="M0,-6L-26,54H24Z" f="#5a3a22" w={9} />
      <P d={`M-112,92Q0,${160} 112,92Q70,${128 + g} 0,${134 + g}Q-70,${128 + g} -112,92Z`} f="#1c0709" w={10} />
      {pts.map((x) => <P key={x} d={`M${x - 5},${cy(x) - 22}L${x + 5},${cy(x) + 14 + (jaw > 0.3 ? (1 - Math.abs(x) / 110) * 16 : g * (1 - Math.abs(x) / 130))}`} w={9} s="#e0cf9c" />)}
      <P d="M-232,-176Q0,-104 232,-176Q200,-226 124,-226L92,-366Q0,-400 -84,-352L-124,-226Q-200,-226 -232,-176Z" f="#6b4a26" w={12} /><P d="M-122,-228Q0,-180 124,-228" s="#8f2f2c" w={24} /><P d="M-60,-350l20,60M20,-370l-8,70M70,-350l14,60M-190,-184l50,8M190,-184l-50,8" s="#a37a42" w={7} />
    </g>
  );
};

const pick = <T,>(r: () => number, xs: readonly T[]) => xs[Math.floor(r() * xs.length) % xs.length];
/** Design of a one-off monster, picked from the story title: every story gets a new one. */
const design = (seed: string) => {
  const r = seeded(seed + "|monster"); r();
  return {
    skin: pick(r, [["#b9b59c", "#86816a"], ["#9fb0a0", "#6c7d70"], ["#bda2a0", "#8a6e6e"], ["#a9a8bb", "#747388"], ["#c4b283", "#90804f"]] as const),
    cloth: pick(r, [["#5b2430", "#3c1620"], ["#2f4a5c", "#1e3140"], ["#6b5a24", "#483c16"], ["#40305a", "#2a1f3e"], ["#3c4a2c", "#28331d"], ["#4a4650", "#2f2c35"]] as const),
    hair: pick(r, [["#2a1d1a", "#4b362f"], ["#6a3a1c", "#955a30"], ["#8f8a7c", "#b5b0a0"], ["#191820", "#3a3848"]] as const),
    top: pick(r, ["bowler", "scarf", "curls", "parted", "bonnet", "bald", "tall"] as const),
    face: pick(r, ["long", "round", "square"] as const),
    eye: pick(r, ["moon", "pits", "slits", "beads"] as const),
    teeth: pick(r, ["needles", "blocks", "gaps"] as const),
    extra: pick(r, ["rosy", "moustache", "cracks", "monocle", "none"] as const),
    neck: pick(r, ["bow", "pearls", "tie", "ruff"] as const),
  };
};
const Stranger: React.FC<H & { seed: string }> = ({ jaw = 0, look = [0, 0], seed }) => {
  const d = design(seed), [sk, sh] = d.skin, j = jaw * 112;
  const w = d.face === "round" ? 178 : d.face === "square" ? 160 : 140, c = (d.face === "long" ? 290 : 246) + j, cw = d.face === "square" ? 118 : d.face === "round" ? 104 : 66;
  const top = (x: number) => 96 + 50 * (1 - (x / 116) ** 2), bot = (x: number) => 104 + (74 + j) * (1 - (x / 118) ** 2);
  const n = d.teeth === "blocks" ? 9 : d.teeth === "gaps" ? 5 : 13, xs = Array.from({ length: n }, (_, i) => -98 + (196 * i) / (n - 1)), tw = 196 / (n - 1) / 2;
  return (
    <g>
      {d.top === "curls" && <P d="M-170,60C-250,40 -250,-60 -206,-90C-260,-160 -190,-250 -130,-232C-120,-320 -20,-330 0,-280C20,-330 120,-320 130,-232C190,-250 260,-160 206,-90C250,-60 250,40 170,60Z" f={d.hair[0]} w={12} />}
      {d.top === "parted" && <P d={`M0,-280C180,-290 220,-120 206,60L216,380L150,340L-150,340L-216,380L-206,60C-220,-120 -180,-290 0,-280Z`} f={d.hair[0]} w={12} />}
      {[-1, 1].map((q) => <P key={q} d={`M${q * (w - 8)},-50C${q * (w + 52)},-70 ${q * (w + 46)},46 ${q * (w - 8)},36Z`} f={sh} w={9} />)}
      <P d={`M${-w + 8},-120C${-w - 18},20 ${-w},120 ${-cw - 24},${182 + j * 0.6}C${-cw},${c} ${-cw * 0.4},${c + 6} 0,${c + 6}C${cw * 0.4},${c + 6} ${cw},${c} ${cw + 24},${182 + j * 0.6}C${w},120 ${w + 18},20 ${w - 8},-120C${w - 40},-240 ${-w + 40},-240 ${-w + 8},-120Z`} f={sk} w={12} />
      <path d={`M${w - 8},-120C${w + 18},20 ${w},120 ${cw + 24},${182 + j * 0.6}C${cw},${c} ${cw * 0.4},${c} 14,${c}C${cw},${c - 60} ${w - 40},100 ${w - 44},-40C${w - 44},-120 ${w - 60},-170 ${w - 70},-196Z`} fill={sh} opacity={0.72} />
      {["M-66,-150q66,-18 132,2", "M-48,-176q48,-10 98,2"].map((q) => <P key={q} d={q} s={sh} w={7} />)}
      {[-70, 70].map((x) => d.eye === "moon" ? <g key={x}><circle cx={x} cy={-34} r={56} fill="#efe2b4" stroke={INK} strokeWidth={11} /><circle cx={x + look[0]} cy={-34 + look[1]} r={9} fill={INK} /><circle cx={x + look[0]} cy={-34 + look[1]} r={24} fill="none" stroke="#a8944f" strokeWidth={5} /></g>
        : d.eye === "pits" ? <g key={x}><ellipse cx={x} cy={-34} rx={48} ry={58} fill="#0a0709" stroke={INK} strokeWidth={9} /><circle cx={x + look[0]} cy={-28 + look[1]} r={8} fill="#fff3cf" /><P d={`M${x - 8},26q-8,40 2,80`} w={8} /></g>
        : d.eye === "slits" ? <g key={x}><path d={`M${x - 56},-26Q${x},-96 ${x + 56},-26Q${x},8 ${x - 56},-26Z`} fill="#dcb83e" stroke={INK} strokeWidth={11} /><ellipse cx={x + look[0]} cy={-40 + look[1]} rx={7} ry={26} fill={INK} /></g>
        : <g key={x}><ellipse cx={x} cy={-34} rx={46} ry={42} fill={sh} /><circle cx={x} cy={-34} r={25} fill={INK} /><circle cx={x + look[0] * 0.5 - 7} cy={-42 + look[1] * 0.4} r={8} fill="#fff3cf" /></g>)}
      <P d="M-138,-116Q-80,-142 -26,-96M138,-116Q80,-142 26,-96" w={15} s={d.top === "bald" ? INK : d.hair[0]} />
      <P d="M4,-10C2,30 -26,56 -18,76Q2,92 24,74" w={9} />
      {d.extra === "rosy" && [-1, 1].map((q) => <circle key={q} cx={q * 112} cy={64} r={30} fill="#a8483e" opacity={0.6} />)}
      {d.extra === "cracks" && <P d="M60,-206l-14,44l24,20l-18,40M-120,60l24,20l-8,34l22,20" w={6} />}
      {d.extra === "monocle" && <><circle cx={70} cy={-34} r={66} fill="none" stroke="#c99a3c" strokeWidth={13} /><P d="M132,-14Q170,90 150,240" s="#c99a3c" w={7} /></>}
      <P d={`M-120,96Q0,186 120,96Q96,${bot(80)} 48,${bot(44)}Q0,${bot(0) + 12} -48,${bot(44)}Q-96,${bot(80)} -120,96Z`} f="#24090d" w={11} />
      {jaw > 0.2 && <path d={`M-40,${bot(30) - 26}Q0,${bot(0) - 60} 40,${bot(30) - 26}Q0,${bot(0) + 6} -40,${bot(30) - 26}Z`} fill="#6b2026" />}
      {xs.map((x, i) => { const y = top(x) - 4, l = (d.teeth === "needles" ? 40 : 30) * (1 - (x / 132) ** 2) + 8; return d.teeth === "needles" ? <Tooth key={i} x={x} y={y} w={tw * 0.9} l={l + 6} /> : <path key={i} d={`M${x - tw * 0.92},${y - 4}H${x + tw * 0.92}V${y + l - 3}Q${x},${y + l + 5} ${x - tw * 0.92},${y + l - 3}Z`} fill="#d9cda6" stroke={INK} strokeWidth={6} strokeLinejoin="round" />; })}
      {d.extra === "moustache" && <P d="M0,84C-30,62 -110,72 -146,120C-100,128 -40,124 0,104C40,124 100,128 146,120C110,72 30,62 0,84Z" f={d.hair[0]} w={9} />}
      {/* headwear */}
      {d.top === "bowler" && <g><P d="M-150,-176C-160,-380 160,-380 150,-176Z" f="#26212c" w={12} /><P d="M-226,-168Q0,-240 226,-168Q200,-128 0,-172Q-200,-128 -226,-168Z" f="#26212c" w={12} /><P d="M-146,-206Q0,-250 146,-206" s={d.cloth[0]} w={24} /></g>}
      {d.top === "tall" && <g><P d="M-124,-186L-142,-470Q0,-506 142,-470L124,-186Z" f="#26212c" w={12} /><P d="M-206,-176Q0,-236 206,-176Q180,-140 0,-178Q-180,-140 -206,-176Z" f="#26212c" w={12} /><P d="M-122,-220Q0,-262 122,-220" s={d.cloth[0]} w={34} /></g>}
      {d.top === "scarf" && <g><P d="M-168,40C-214,-120 -190,-300 0,-306C190,-300 214,-120 168,40C160,-110 110,-196 0,-200C-110,-196 -160,-110 -168,40Z" f={d.cloth[0]} w={12} /><P d="M-150,-170q30,-60 90,-90M150,-170q-30,-60 -90,-90" s={d.cloth[1]} w={9} />{([[-120, -210], [-40, -262], [50, -262], [128, -204]] as Pt[]).map(([x, y]) => <circle key={x} cx={x} cy={y} r={13} fill="#d9cda6" />)}</g>}
      {d.top === "bonnet" && <g><P d="M-190,30C-250,-160 -190,-330 0,-336C190,-330 250,-160 190,30L150,-20C160,-150 110,-206 0,-210C-110,-206 -160,-150 -150,-20Z" f="#c9c0a2" w={12} /><P d="M-206,-60q40,-10 50,10M-190,-170q44,6 48,34M-110,-280q36,24 28,56M206,-60q-40,-10 -50,10M190,-170q-44,6 -48,34M110,-280q-36,24 -28,56" s="#8f866a" w={8} /></g>}
      {d.top === "curls" && <P d="M-150,-90C-160,-190 -90,-190 -80,-150C-60,-220 0,-210 6,-160C30,-220 90,-210 96,-150C120,-190 160,-170 150,-90C120,-240 -120,-240 -150,-90Z" f={d.hair[0]} w={10} />}
      {d.top === "parted" && <P d="M-150,-30C-176,-190 -80,-230 0,-226C-20,-140 -100,-110 -150,-30ZM150,-30C176,-190 80,-230 0,-226C20,-140 100,-110 150,-30Z" f={d.hair[0]} w={10} />}
      {d.top === "bald" && <P d="M-20,-214q10,-60 34,-70M4,-216q20,-40 50,-46" s={d.hair[0]} w={9} />}
    </g>
  );
};
const Double: React.FC<H & { seed: string }> = ({ jaw = 0, look, seed }) => { const [who, title] = seed.split("~"); return <HumanHead k={lookOf(title, who)} eyes="hollow" mood="grin" jaw={0.2 + jaw * 1.3} look={look} />; };

const HEADS: Record<string, React.FC<H & { seed: string }>> = { hollow: Hollow, llorona: Llorona, rougarou: Rougarou, scarecrow: Scarecrow, stranger: Stranger, double: Double };
// kind is "name" or "name|seed": the seed gives strangers and doubles their design.
export const CreatureHead: React.FC<H & { kind: string }> = ({ kind, ...p }) => { const [name, seed = ""] = kind.split("|"); const C = HEADS[name] ?? Hollow; return <C seed={seed} {...p} />; };

const TONE: Record<string, { c: string; d: string; arm: string; armD: string; nail: string }> = {
  hollow: { c: "#25212c", d: "#131017", arm: "#2e2937", armD: "#0f0d13", nail: "#c6bfa9" },
  llorona: { c: "#b7b9ab", d: "#7f857b", arm: "#a9b0a6", armD: "#727c78", nail: "#23222c" },
  rougarou: { c: "#4b3628", d: "#30211a", arm: "#4b3628", armD: "#30211a", nail: "#cfc29c" },
};
export const toneOf = (kind: string) => {
  const [name, seed = ""] = kind.split("|");
  if (name === "stranger") { const d = design(seed); return { c: d.cloth[0], d: d.cloth[1], arm: d.cloth[0], armD: d.cloth[1], nail: "#2a2024" }; }
  if (name === "double") { const [who, title] = seed.split("~"), k = lookOf(title, who); return { c: k.cloth, d: k.cloth2, arm: k.cloth, armD: k.cloth2, nail: "#2a2024" }; }
  if (name === "scarecrow") return { c: "#6d2f2a", d: "#481c1a", arm: "#6d2f2a", armD: "#481c1a", nail: "#c99a3c" };
  return TONE[name] ?? TONE.hollow;
};
const handSkin = (kind: string) => { const [name, seed = ""] = kind.split("|"); if (name === "stranger") return design(seed).skin[0]; if (name === "double") { const [who, title] = seed.split("~"); return lookOf(title, who).skin; } return name === "hollow" ? "#c6bfa9" : name === "scarecrow" ? "#a88a58" : toneOf(kind).arm; };

/** Long clawed hand, fingers pointing down (+y). */
export const Claw: React.FC<{ kind: string; spread?: number; len?: number }> = ({ kind, spread = 1, len = 1 }) => {
  const t = toneOf(kind), skin = handSkin(kind), nail = kind === "hollow" ? "#1d1a22" : t.nail;
  return (
    <g>
      {[[-48, 24], [-17, 8], [16, -8], [48, -24]].map(([x, r], i) => { const l = (170 - Math.abs(i - 1.4) * 22) * len; return <g key={i} transform={`translate(${x},24) rotate(${r * spread})`}><Limb pts={[[0, 0], [i < 2 ? -9 : 9, l * 0.5], [0, l]]} w={27} c={skin} ol={8} /><P d={`M-11,${l - 6}L11,${l - 6}L0,${l + 48}Z`} f={nail} w={6} /></g>; })}
      <P d="M-66,-40C-84,20 -66,66 -30,66C-6,78 24,76 42,60C74,50 76,8 56,-40C20,-62 -34,-62 -66,-40Z" f={skin} w={9} />
      {[-40, -12, 16, 42].map((x) => <P key={x} d={`M${x - 9},24q9,-10 18,0`} w={6} />)}
    </g>
  );
};

/** Body from the neck base (0,0) down. */
export const CreatureBody: React.FC<{ kind: string }> = ({ kind }) => {
  const t = toneOf(kind);
  const [name, seed = ""] = kind.split("|");
  if (name === "double") { const [who, title] = seed.split("~"); return <g transform="scale(.92)"><HumanTorso k={lookOf(title, who)} /></g>; }
  if (name === "stranger" || name === "scarecrow") { const d = design(seed), sc = name === "scarecrow"; return <g><P d="M-46,-110V40H46V-110Z" f={sc ? "#75592f" : d.skin[1]} w={11} /><P d="M-60,10C-170,30 -226,80 -224,190C-214,340 -170,480 -196,1000H196C170,480 214,340 224,190C226,80 170,30 60,10Q0,60 -60,10Z" f={t.c} w={12} /><path d="M224,190C214,340 170,480 196,1000H80C130,620 140,300 92,20C176,36 226,84 224,190Z" fill={t.d} /><P d="M0,60V1000" s={t.d} w={9} />
    {sc ? <><P d="M-214,200H214M-200,330H200M-186,470H186M-120,40V1000M110,40V1000" s="#8f4a3c" w={12} /><P d="M-60,20l-34,70l40,-26l-10,72l44,-60l22,70l20,-76l42,52l-6,-70l40,22l-34,-58" s="#c99a3c" w={13} /></> : d.neck === "bow" ? <P d="M0,56L-84,16V104ZM0,56L84,16V104Z" f="#8f2420" w={10} /> : d.neck === "tie" ? <P d="M-22,36H22L36,250L0,300L-36,250Z" f="#8f2420" w={10} /> : d.neck === "ruff" ? <P d="M-130,40q20,-50 52,-10q14,-44 50,-8q24,-40 54,0q36,-36 52,8q40,-34 52,10q-60,50 -130,50t-130,-50Z" f="#cfc6a6" w={10} /> : <>{[-84, -56, -28, 0, 28, 56, 84].map((x) => <circle key={x} cx={x} cy={26 + 60 * (1 - (x / 100) ** 2)} r={16} fill="#ded5b8" stroke={INK} strokeWidth={7} />)}</>}
    {!sc && [330, 430, 530].map((y) => <circle key={y} cx={26} cy={y} r={13} fill="#c99a3c" stroke={INK} strokeWidth={6} />)}</g>; }
  if (kind === "llorona") return <g><P d="M-54,-60C-60,10 -190,40 -206,150C-196,260 -140,340 -150,480C-190,660 -250,820 -260,980L-190,940L-140,990L-80,940L-20,996L40,944L110,992L170,940L260,980C250,820 190,660 150,480C140,340 196,260 206,150C190,40 60,10 54,-60Z" f={t.c} w={12} /><path d="M206,150C196,260 140,340 150,480C190,660 250,820 260,980L170,940L110,992C90,760 60,480 80,300C110,200 120,90 84,20C160,40 200,80 206,150Z" fill={t.d} /><P d="M-110,470C-120,640 -160,800 -170,930M-40,480C-44,640 -64,800 -60,930M-120,150q50,40 110,30" s={t.d} w={8} /></g>;
  if (kind === "rougarou") return <g><P d="M-80,-70L-150,-10L-240,20L-222,60L-280,120L-240,150L-276,240L-226,250L-250,340L-190,350L-200,470L-160,960H160L200,470L190,350L250,340L226,250L276,240L240,150L280,120L222,60L240,20L150,-10L80,-70Z" f={t.c} w={12} /><path d="M80,-70L150,-10L240,20L222,60L280,120L240,150L276,240L226,250L250,340L190,350L200,470L160,960H60C120,600 130,200 80,-70Z" fill={t.d} opacity={0.85} /><P d="M-196,300L-120,330L-60,290L0,340L70,296L130,334L196,300L204,480L160,960H-160L-204,480Z" f="#39465a" w={11} /><P d="M-60,420l50,60M-10,420l-50,60M60,540v120" s="#232c3a" w={10} /><P d="M-60,60l10,50l24,-34l20,54l22,-54l22,36l14,-52" s="#6a4e39" w={8} /></g>;
  return <g><P d="M-70,-120L-128,30C-220,60 -236,140 -230,240C-220,400 -190,640 -220,1000H220C190,640 220,400 230,240C236,140 220,60 128,30L70,-120L0,60Z" f={t.c} w={12} /><path d="M128,30C220,60 236,140 230,240C220,400 190,640 220,1000H90C130,640 140,300 96,-40Z" fill={t.d} /><P d="M0,60V1000M-70,-120L-40,190L0,60L40,190L70,-120" s="#3a3542" w={9} />{[260, 370, 480].map((y) => <circle key={y} cx={30} cy={y} r={14} fill="#6e4a20" stroke={INK} strokeWidth={6} />)}</g>;
};

/** Whole creature, neck base at 0,0. `dark` turns it into a silhouette with lit eyes. */
export const Creature: React.FC<{ kind: string; jaw?: number; tilt?: number; look?: Pt; neck?: number; dark?: boolean; arms?: [Pt[], Pt[]] }> = ({ kind, jaw = 0, tilt = 0, look, neck = 60, dark, arms }) => {
  const t = toneOf(kind);
  const a: [Pt[], Pt[]] = arms ?? [[[-196, 130], [-300, 430], [-236, 760]], [[196, 130], [300, 430], [236, 760]]];
  const hx = Math.sin((tilt * Math.PI) / 180) * neck * 0.7;
  return (
    <g>
      <g style={dark ? { filter: "brightness(0.13) saturate(0.5)" } : undefined}>
        {neck > 80 && <Limb pts={[[0, 40], [hx * 0.3, -neck * 0.5], [hx, -neck - 160]]} w={78} c={kind === "hollow" ? "#938b73" : t.arm} shade={t.armD} />}
        <CreatureBody kind={kind} />
        {a.map((pts, i) => <g key={i}><Limb pts={pts} w={58} c={t.arm} shade={t.armD} /><g transform={`translate(${pts[pts.length - 1].join(",")}) rotate(${(Math.atan2(pts[2][1] - pts[1][1], pts[2][0] - pts[1][0]) * 180) / Math.PI - 90})`}><Claw kind={kind} /></g></g>)}
        <g transform={`translate(${hx},${-neck}) rotate(${tilt}) translate(0,-230)`}><CreatureHead kind={kind} jaw={jaw} look={look} /></g>
      </g>
      {dark && <g transform={`translate(${hx},${-neck}) rotate(${tilt}) translate(0,-230)`}>{[-1, 1].map((s) => <circle key={s} cx={s * (kind === "hollow" ? 72 : kind === "rougarou" ? 86 : kind.startsWith("str") ? 70 : kind === "scarecrow" ? 65 : 58)} cy={kind === "hollow" || kind === "rougarou" ? -84 : -34} r={12} fill={kind === "rougarou" ? "#f0c04a" : "#e9e6cc"} />)}</g>}
    </g>
  );
};
