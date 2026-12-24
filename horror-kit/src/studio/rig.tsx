// One poseable person that can be anybody: pick a look, a pose and a feeling. Feet stand at 0,0. An adult is about 620 tall.
import React from "react";
import { mix, P, Pt, rnd, THEME, Tube } from "./engine";

export type Look = {
  skin: string; sh: string; hair: string; hairStyle: "short" | "bob" | "bun" | "long" | "braids" | "curly" | "bald" | "ponytail";
  top: string; topSh: string; bottom: string; shoes: string; wear: "shirt" | "dress" | "apron" | "coat" | "shawl" | "overalls"; trim?: string;
  hat?: "cap" | "cowboy" | "beanie" | "none"; hatC?: string; glasses?: boolean; beard?: boolean; old?: boolean; mole?: boolean; size?: number; child?: boolean; wide?: number; barefoot?: boolean;
};
/** Angles in degrees. 0 = straight down, positive = forward (toward the way they face). [upper, lower] */
export type Pose = { armL: Pt; armR: Pt; legL: Pt; legR: Pt; lean: number; nod: number; drop: number };
const base: Pose = { armL: [-8, 10], armR: [10, 14], legL: [-4, 0], legR: [5, 0], lean: 0, nod: 0, drop: 0 };
const mk = (p: Partial<Pose>): Pose => ({ ...base, ...p });
export const POSE = {
  stand: base,
  sit: mk({ legL: [84, 2], legR: [90, 0], armL: [24, 62], armR: [30, 58], drop: 150 }),
  floor: mk({ legL: [118, -28], legR: [126, -22], armL: [46, 70], armR: [52, 66], lean: 5, drop: 262 }),
  kneel: mk({ legL: [10, -92], legR: [84, 0], armL: [30, 50], armR: [40, 60], drop: 120 }),
  point: mk({ armR: [88, 88] }),
  offer: mk({ armR: [48, 86], armL: [34, 78] }),
  hold: mk({ armR: [30, 104], armL: [22, 110] }),
  shield: mk({ armR: [96, 160], armL: [88, 150], lean: -8 }),
  hips: mk({ armR: [44, -40], armL: [-44, 40] }),
  sweep: mk({ armR: [52, 40], armL: [30, 66], lean: 12, legL: [-14, -4], legR: [16, 4] }),
  hug: mk({ armR: [72, 96], armL: [62, 100], lean: 10 }),
  lantern: mk({ armR: [70, 92], armL: [-10, 14] }),
  knock: mk({ armR: [74, 150], armL: [-4, 14], lean: 4 }),
} satisfies Record<string, Pose>;
export const blend = (a: Pose, b: Pose, k: number): Pose => { const m = (x: number, y: number) => x + (y - x) * k, q = (x: Pt, y: Pt): Pt => [m(x[0], y[0]), m(x[1], y[1])]; return { armL: q(a.armL, b.armL), armR: q(a.armR, b.armR), legL: q(a.legL, b.legL), legR: q(a.legR, b.legR), lean: m(a.lean, b.lean), nod: m(a.nod, b.nod), drop: m(a.drop, b.drop) }; };
/** Walk cycle on top of any arm pose. phase: use frame * 0.2 or so. */
export const walk = (phase: number, over: Partial<Pose> = {}): Pose => { const s = Math.sin(phase), k = Math.cos(phase); return { ...base, legL: [s * 30, Math.min(0, -26 * Math.max(0, k)) + s * 6], legR: [-s * 30, Math.min(0, -26 * Math.max(0, -k)) - s * 6], armL: [-s * 26, 14 - s * 20], armR: [s * 26, 14 + s * 20], lean: 4, nod: 0, drop: Math.abs(s) * 10 - 4, ...over }; };

export type Feel = "calm" | "smile" | "worry" | "fear" | "sad" | "stern" | "blank" | "grin";
const at = (o: Pt, deg: number, l: number): Pt => [o[0] + Math.sin((deg * Math.PI) / 180) * l, o[1] + Math.cos((deg * Math.PI) / 180) * l];

/** Head alone, for close-ups. Centre 0,0, about 200 wide. turn: 0 faces the camera, 1 looks to their front. */
export const Head: React.FC<{ k: Look; feel?: Feel; turn?: number; jaw?: number; look?: Pt; f?: number; blink?: boolean; children?: React.ReactNode }> = ({ k, feel = "calm", turn = 0.6, jaw = 0, look = [0, 0], f = 0, blink = true, children }) => {
  const s = turn * 26, wide = feel === "fear" ? 1.32 : feel === "blank" ? 1.12 : 1, shut = blink && f % 97 < 4, j = jaw * 26;
  const bt = { calm: 0, smile: 2, worry: -9, fear: -13, sad: -11, stern: 11, blank: 0, grin: 7 }[feel], by = feel === "fear" ? -52 : -43;
  const H = k.hair, st = k.hairStyle, lo = k.old ? 6 : 0;
  return (
    <g>
      {st === "long" && <P d="M-100,-30C-128,-130 -60,-150 0,-150C60,-150 128,-130 100,-30L118,170Q60,196 30,150H-30Q-60,196 -118,170Z" f={H} />}
      {st === "bob" && <P d="M-102,-20C-126,-130 -58,-148 0,-148C58,-148 126,-130 102,-20L112,74Q86,104 58,80H-58Q-86,104 -112,74Z" f={H} />}
      {st === "bun" && <><circle cx={-s * 1.6 - 8} cy={-136} r={42} fill={H} stroke={THEME.ink} strokeWidth={THEME.line} /><P d="M-100,-10C-122,-130 -58,-140 0,-140C58,-140 122,-130 100,-10Z" f={H} /></>}
      {st === "ponytail" && <P d={`M${-70 - s},-70C${-170 - s},-90 ${-180 - s},40 ${-140 - s},90C${-150 - s},20 ${-120 - s},-10 ${-70 - s},-20Z`} f={H} />}
      {st === "braids" && [-1, 1].map((q) => <g key={q}>{[0, 1, 2, 3, 4].map((i) => <P key={i} d={`M${q * (86 - i) - 17},${34 + i * 34}q17,-22 34,0q-4,32 -17,36q-15,-4 -17,-36Z`} f={H} w={5} />)}<P d={`M${q * 80 - 12},204h24`} s={k.trim ?? THEME.accent} w={13} /></g>)}
      {/* ears, face */}
      {[-1, 1].map((q) => <P key={q} d={`M${q * 88 + s * 0.3},-14C${q * 116},-26 ${q * 114},30 ${q * 86 + s * 0.3},26Z`} f={k.sh} w={5} />)}
      <P d={`M-94,-52C-104,20 -84,${74 + j} -44,${96 + j}Q0,${112 + j + lo} 44,${96 + j}C84,${74 + j} 104,20 94,-52C84,-126 -84,-126 -94,-52Z`} f={k.skin} />
      <path d={`M${-90},-40C-100,20 -82,${72 + j} -42,${94 + j}C-66,60 -74,10 -66,-60Z`} fill={k.sh} opacity={0.65} />
      {["smile", "calm", "grin"].includes(feel) && [-1, 1].map((q) => <circle key={q} cx={q * 54 + s} cy={34} r={15} fill="#d9695a" opacity={0.26} />)}
      {k.old && <><P d={`M${-46 + s},-74q44,-10 88,0M${-38 + s},-90q38,-8 74,0`} s={k.sh} w={4} /><P d={`M${-70 + s},22q8,12 4,26M${70 + s},22q-8,12 -4,26`} s={k.sh} w={4} />{[-1, 1].map((q) => <P key={q} d={`M${q * 40 + s - 18},8q18,12 36,0`} s={k.sh} w={4} />)}</>}
      {k.mole && <circle cx={44 + s} cy={50} r={6} fill="#4a2c22" />}
      {/* eyes */}
      {[-38, 38].map((x) => shut ? <P key={x} d={`M${x + s - 17},-10q17,12 34,0`} w={7} /> : <g key={x}><ellipse cx={x + s} cy={-12} rx={19 * (wide * 0.5 + 0.5)} ry={21 * wide} fill="#f7f1e4" stroke={THEME.ink} strokeWidth={4.5} /><circle cx={x + s + turn * 5 + look[0]} cy={-10 + look[1]} r={feel === "fear" ? 6.5 : feel === "blank" ? 5 : 9.5} fill="#1c1518" />{feel !== "fear" && feel !== "blank" && <circle cx={x + s + turn * 5 + look[0] - 3} cy={-14 + look[1]} r={2.6} fill="#fff" />}</g>)}
      {[-1, 1].map((q) => <P key={q} d={`M${q * 58 + s},${by + (bt < 0 ? -bt * 0.9 : -2)}Q${q * 38 + s},${by - 8} ${q * 18 + s},${by + bt}`} s={k.old ? k.sh : H} w={9} />)}
      {k.glasses && <g fill="none" stroke="#3a2c20" strokeWidth={5}><circle cx={-38 + s} cy={-10} r={31} /><circle cx={38 + s} cy={-10} r={31} /><path d={`M${-7 + s},-12h14`} /></g>}
      <P d={`M${2 + s * 1.5},4q${10 + turn * 8},20 ${-3},24`} s={k.sh} w={6} />
      {k.beard && <P d={`M-90,10C-92,80 -60,${128 + j} 0,${132 + j}C60,${128 + j} 92,80 90,10C76,40 50,38 ${30 + s},36Q${s},30 ${-28 + s},38C-50,40 -76,40 -90,10Z`} f={H} w={5} />}
      {k.beard && <ellipse cx={2 + s} cy={57 + j * 0.4} rx={37} ry={16 + j * 0.95} fill={k.sh} stroke={THEME.ink} strokeWidth={3} />}
      {/* mouth */}
      {feel === "grin" ? <><P d={`M${-46 + s},44Q${s},${70} ${48 + s},42Q${s},${104 + j} ${-46 + s},44Z`} f="#2a0d12" w={5} /><path d={`M${-40 + s},49Q${s},${72} ${42 + s},47L${34 + s},${58}Q${s},${82} ${-34 + s},60Z`} fill="#efe6cf" /></> : jaw > 0.07 ? <ellipse cx={2 + s} cy={58 + j * 0.4} rx={17 - jaw * 3} ry={5 + j * 0.85} fill="#4a141a" stroke={THEME.ink} strokeWidth={5} /> : <P d={feel === "smile" ? `M${-26 + s},50Q${2 + s},${74} ${30 + s},48` : feel === "worry" || feel === "sad" ? `M${-18 + s},62Q${2 + s},48 ${22 + s},62` : feel === "fear" ? `M${-14 + s},56q8,-7 16,0t16,0` : `M${-18 + s},56Q${2 + s},${feel === "stern" ? 52 : 60} ${22 + s},56`} w={6} />}
      {/* hair in front */}
      {["short", "ponytail"].includes(st) && <P d={`M-98,-30C-124,-140 -40,-158 14,-152C84,-150 118,-104 98,-34C88,-70 74,-86 ${50 + s},-92C10,-72 -50,-78 -70,-96C-84,-80 -92,-56 -98,-30Z`} f={H} />}
      {["bob", "long", "bun", "braids"].includes(st) && <P d={`M-98,-22C-118,-130 -40,-152 ${s * 0.7},-150C50,-152 118,-130 98,-22C88,-70 60,-100 ${s},-112C-60,-100 -88,-70 -98,-22Z`} f={H} />}
      {st === "curly" && <g>{[[-98, -34, 28], [-92, -84, 36], [-50, -128, 38], [2, -142, 40], [54, -128, 38], [94, -84, 36], [100, -34, 27]].map(([x, y, r]) => <circle key={x} cx={x} cy={y} r={r} fill={H} stroke={THEME.ink} strokeWidth={THEME.line} />)}<path d="M-76,-60Q0,-150 76,-60Q0,-110 -76,-60Z" fill={H} /></g>}
      {["bob", "long", "bun", "braids", "short"].includes(st) && <P d={`M${-60 + s * 0.4},-112Q${-20 + s * 0.5},-136 ${26 + s * 0.5},-130`} s="#ffffff" w={5} o={0.16} />}
      {k.hat === "cap" && <><P d="M-100,-52C-112,-170 112,-170 100,-52Q0,-84 -100,-52Z" f={k.hatC ?? "#a33"} /><P d={`M${10 + s},-66Q${110 + s * 1.6},-76 ${150 + s * 1.6},-40Q${80 + s},-52 ${6 + s},-50Z`} f={k.hatC ?? "#a33"} /></>}
      {k.hat === "beanie" && <><P d="M-100,-46C-108,-176 108,-176 100,-46Z" f={k.hatC ?? "#c93"} /><P d="M-106,-72H106V-34H-106Z" f={k.hatC ?? "#c93"} /><circle cx={0} cy={-150} r={24} fill="#efe6cf" stroke={THEME.ink} strokeWidth={THEME.line} /></>}
      {k.hat === "cowboy" && <><P d="M-76,-84C-84,-190 -30,-186 0,-168C30,-186 84,-190 76,-84Z" f={k.hatC ?? "#8a6238"} /><P d="M-176,-104Q-150,-62 0,-66T176,-104Q150,-40 0,-42T-176,-104Z" f={k.hatC ?? "#8a6238"} /><P d="M-78,-92Q0,-74 78,-92" s="#3a2415" w={13} /></>}
      {children}
    </g>
  );
};

export const Person: React.FC<{ k: Look; pose?: Pose; feel?: Feel; turn?: number; dir?: 1 | -1; jaw?: number; look?: Pt; f?: number; x?: number; y?: number; s?: number; inHand?: React.ReactNode; inBack?: React.ReactNode; tilt?: number; shadow?: boolean; blink?: boolean }> = ({ k, pose = POSE.stand, feel, turn = 0.6, dir = 1, jaw = 0, look, f = 0, x = 0, y = 0, s = 1, inHand, inBack, tilt = 0, shadow = true, blink }) => {
  const kid = !!k.child, q = s * (k.size ?? 1) * (kid ? 0.72 : 1), leg = kid ? 118 : 138, arm = kid ? 92 : 108, tor = kid ? 176 : 214, w = (kid ? 62 : 72) * (k.wide ?? 1);
  const br = Math.sin(f * 0.075 + (k.size ?? 1) * 7) * 3, hip: Pt = [0, -leg * 2 - 14 + pose.drop], sh = at(hip, 180 - pose.lean, tor + br), sL: Pt = [sh[0] - w * 0.62, sh[1] + 26], sR: Pt = [sh[0] + w * 0.62, sh[1] + 26];
  const limb = (o: Pt, a: Pt, l: number): Pt[] => { const m = at(o, a[0], l); return [o, m, at(m, a[1], l)]; };
  const aL = limb(sL, pose.armL, arm), aR = limb(sR, pose.armR, arm), lL = limb([hip[0] - 24, hip[1]], pose.legL, leg), lR = limb([hip[0] + 24, hip[1]], pose.legR, leg);
  const dress = ["dress", "apron", "shawl"].includes(k.wear), sleeve = k.top, Hand: React.FC<{ p: Pt; a: number }> = ({ p, a }) => <g transform={`translate(${p}) rotate(${-a})`}><P d="M-15,-8C-20,16 -12,34 2,34C18,34 20,12 15,-8Z" f={k.skin} w={5} /><P d="M10,4q14,4 10,18" s={THEME.ink} w={5} /></g>;
  const Leg = ({ l }: { l: Pt[] }) => <><Tube p={l} w={dress ? 30 : 42} c={dress ? k.skin : k.bottom} line={5} /><P d={`M${l[2][0] - 20},${l[2][1] - 12}h30q34,8 34,28h-64Z`} f={k.barefoot ? k.skin : k.shoes} w={5} />{k.barefoot && <P d={`M${l[2][0] + 26},${l[2][1] + 8}v7M${l[2][0] + 34},${l[2][1] + 10}v5`} s={k.sh} w={3} />}</>;
  const A = ({ a, back }: { a: Pt[]; back?: boolean }) => <><Tube p={a} w={34} c={sleeve} sh={back ? undefined : k.topSh} line={5} /><Hand p={a[2]} a={back ? pose.armL[1] : pose.armR[1]} /></>;
  const seated = pose.drop > 100, hem = seated ? hip[1] + 40 : -leg * 0.8, B = `M${sL[0] - 6},${sL[1] - 12}Q${sh[0]},${sh[1] - 18} ${sR[0] + 6},${sR[1] - 12}`;
  return (
    <g transform={`translate(${x},${y}) scale(${q * dir},${q})`}>
      {shadow && <ellipse cx={seated ? 60 : 0} cy={6} rx={seated ? 170 : 104} ry={18} fill="#000" opacity={0.3} />}
      {inBack && <g transform={`translate(${aL[2]})`}>{inBack}</g>}
      <A a={aL} back /><g opacity={1}><Leg l={lL} /><Leg l={lR} /></g>
      {dress ? <><P d={`${B}C${sR[0] + 14},${hip[1] - 60} ${hip[0] + w + 40},${hem - 60} ${hip[0] + w + (seated ? 120 : 62)},${hem}Q${hip[0]},${hem + 26} ${hip[0] - w - 50},${hem}C${hip[0] - w - 30},${hem - 70} ${sL[0] - 14},${hip[1] - 60} ${sL[0] - 6},${sL[1] - 12}Z`} f={k.top} /><path d={`M${sL[0] - 4},${sL[1]}C${sL[0] - 10},${hip[1] - 60} ${hip[0] - w - 24},${hem - 70} ${hip[0] - w - 44},${hem - 2}L${hip[0] - w + 10},${hem + 8}C${hip[0] - w + 14},${hip[1]} ${sL[0] + 22},${hip[1] - 80} ${sL[0] + 26},${sL[1]}Z`} fill={k.topSh} opacity={0.8} />{[0.3, 0.6].map((u) => <P key={u} d={`M${hip[0] - w + u * w * 2},${hem - 4}Q${hip[0] - w * 0.6 + u * w * 1.3},${hip[1] + 40} ${hip[0] - w * 0.4 + u * w},${hip[1] - 20}`} s={k.topSh} w={5} />)}</>
        : <><P d={`${B}C${sR[0] + 12},${hip[1] - 70} ${hip[0] + w},${hip[1] - 20} ${hip[0] + w * 0.8},${hip[1] + (k.wear === "coat" ? 96 : 24)}H${hip[0] - w * 0.8}C${hip[0] - w},${hip[1] - 20} ${sL[0] - 12},${hip[1] - 70} ${sL[0] - 6},${sL[1] - 12}Z`} f={k.top} /><path d={`M${sL[0] - 4},${sL[1]}C${sL[0] - 8},${hip[1] - 70} ${hip[0] - w + 4},${hip[1] - 20} ${hip[0] - w * 0.78},${hip[1] + 20}H${hip[0] - w * 0.3}C${hip[0] - w * 0.4},${hip[1] - 60} ${sL[0] + 20},${hip[1] - 80} ${sL[0] + 24},${sL[1]}Z`} fill={k.topSh} opacity={0.8} /></>}
      {k.wear === "overalls" && <P d={`M${sh[0] - 34},${sh[1] + 20}L${sh[0] - 40},${sh[1] + 84}H${sh[0] + 44}L${sh[0] + 36},${sh[1] + 20}M${sh[0] - 42},${sh[1] + 84}L${hip[0] - w * 0.8},${hip[1] + 24}H${hip[0] + w * 0.8}L${sh[0] + 46},${sh[1] + 84}Z`} f={k.bottom} />}
      {k.wear === "apron" && <P d={`M${sh[0] - 26},${sh[1] + 40}H${sh[0] + 44}L${hip[0] + w * 0.62},${hip[1] - 30}L${hip[0] + w + (seated ? 80 : 26)},${hem - 40}Q${hip[0] + 10},${hem - 14} ${hip[0] - w * 0.6},${hem - 40}L${hip[0] - w * 0.4},${hip[1] - 30}Z`} f={k.trim ?? "#e7dcc0"} w={5} />}
      {k.wear === "shirt" && <P d={`M${sh[0] - 22},${sh[1] + 4}l24,30l26,-28M${sh[0] + 4},${sh[1] + 36}L${hip[0] + 4},${hip[1] + 14}`} s={k.topSh} w={5} />}
      <P d={`M${sh[0] - 22},${sh[1] - 26}V${sh[1] + 16}Q${sh[0]},${sh[1] + 34} ${sh[0] + 24},${sh[1] + 16}V${sh[1] - 26}Z`} f={k.sh} w={5} />
      {k.wear === "shawl" && <><P d={`M${sL[0] - 26},${sL[1] + 90}C${sL[0] - 20},${sL[1] - 30} ${sh[0] - 40},${sh[1] - 18} ${sh[0]},${sh[1] + 6}C${sh[0] + 40},${sh[1] - 18} ${sR[0] + 20},${sR[1] - 30} ${sR[0] + 28},${sR[1] + 90}L${sh[0] + 6},${sh[1] + 170}Z`} f={k.trim ?? "#6b3040"} />{[-3, -2, -1, 1, 2, 3].map((i) => <P key={i} d={`M${sh[0] + 6 + i * 24},${sh[1] + 164 - Math.abs(i) * 20}v26`} s={k.trim ?? "#6b3040"} w={6} />)}</>}
      <g transform={`translate(${sh[0] + pose.lean * 0.5 + 2},${sh[1] - (kid ? 98 : 104)}) rotate(${tilt + pose.nod + pose.lean * 0.3},0,90) scale(${kid ? 1.06 : 0.98})`}><Head k={k} feel={feel} turn={turn} jaw={jaw} look={look} f={f + Math.round(rnd((k.size ?? 1) * 13) * 60)} blink={blink} /></g>
      <A a={aR} />
      {inHand && <g transform={`translate(${aR[2]})`}>{inHand}</g>}
    </g>
  );
};
export { mix };
