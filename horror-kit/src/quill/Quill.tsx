// Miss Quill: original character. Every moving part is a prop.
import React from "react";
import { INK, Limb, P, Pencil, Pt } from "./kit";

const SKIN = "#b9ae93", SH = "#8d8269", DRESS = "#23403f", DRESS2 = "#182d2e";

export const QuillHead: React.FC<{ jaw?: number; look?: Pt; blink?: number; glow?: number; pupil?: number }> = ({ jaw = 0, look = [0, 0], blink = 0, glow = 0.6, pupil = 12 }) => {
  const j = jaw * 120;
  const top = (x: number) => 104 + 44 * (1 - (x / 118) ** 2);
  const bot = (x: number) => 112 + (92 + j) * (1 - (x / 118) ** 2);
  const mouth = `M-118,104Q0,192 118,104Q${96},${150 + j * 0.8} 48,${186 + j * 0.86}Q0,${212 + j} -48,${186 + j * 0.86}Q-96,${150 + j * 0.8} -118,104Z`;
  return (
    <g>
      {/* pencils stuck in the hair */}
      {[[-120, -330, 142], [110, -350, -150], [150, -270, -118]].map(([x, y, r], i) => (
        <g key={i} transform={`translate(${x * 0.55},${y * 0.8}) rotate(${r})`}><Pencil len={250} w={30} /></g>
      ))}
      <P d="M-168,10C-215,-60 -226,-170 -186,-262C-160,-392 -70,-446 6,-440C96,-446 170,-380 188,-262C226,-170 214,-60 168,10Z" f="#4c2524" w={11} />
      {/* apple earrings */}
      {[-1, 1].map((s) => (
        <g key={s} transform={`translate(${s * 172},62)`}>
          <P d="M0,-46V-14" w={6} /><P d="M0,-14C-34,-34 -44,20 -12,34Q0,28 12,34C44,20 34,-34 0,-14Z" f="#8f2420" w={7} />
          <P d="M-16,-4q-6,8 -2,18" s="#d4695a" w={6} />
        </g>
      ))}
      <P d="M-150,-30C-184,-40 -184,40 -142,44ZM150,-30C184,-40 184,40 142,44Z" f={SH} w={8} />
      {/* face */}
      <P d={`M-152,-130C-170,20 -160,90 -128,${160 + j * 0.6}C-96,${254 + j} -44,${282 + j} 0,${282 + j}C44,${282 + j} 96,${254 + j} 128,${160 + j * 0.6}C160,90 170,20 152,-130C110,-230 -110,-230 -152,-130Z`} f={SKIN} w={11} />
      <path d={`M150,-120C168,20 158,90 126,${160 + j * 0.6}C96,${250 + j} 50,${276 + j} 8,${277 + j}C76,${240 + j} 96,${190 + j * 0.6} 112,110C124,40 122,-40 106,-160Z`} fill={SH} opacity={0.75} />
      <path d={`M-146,30C-128,60 -124,110 -122,${156 + j * 0.5}C-148,110 -156,70 -146,30Z`} fill={SH} opacity={0.8} />
      <P d={`M-40,${240 + j}q40,16 82,-2`} s={SH} w={7} />
      {/* fringe and beehive swirls */}
      <P d="M-166,-20C-186,-130 -130,-214 -8,-212C-40,-150 -110,-120 -166,-20ZM166,-20C186,-130 120,-214 -8,-212C30,-140 120,-120 166,-20Z" f="#5a2d2a" w={9} />
      {["M-176,-232C-90,-300 80,-300 176,-240", "M-158,-316C-80,-372 80,-376 160,-318", "M-100,-392C-40,-424 50,-424 100,-392"].map((d) => <P key={d} d={d} s="#2c1312" w={8} />)}
      {["M-130,-268C-60,-306 30,-308 90,-292", "M-104,-348C-50,-376 20,-380 66,-366"].map((d) => <P key={d} d={d} s="#8a4b42" w={9} o={0.8} />)}
      {/* wrinkles, nose */}
      {["M-60,-138q60,-16 116,2", "M-44,-164q44,-10 86,2"].map((d) => <P key={d} d={d} s={SH} w={6} />)}
      <P d="M4,-14C2,26 -26,62 -18,74Q0,88 20,74" s="#4f4636" w={8} />
      <P d="M-138,82q22,14 20,36M138,82q-22,14 -20,36" s="#5c523f" w={7} />
      {/* glasses */}
      {[-76, 76].map((x) => (
        <g key={x}>
          <circle cx={x} cy={-44} r={70} fill="#2a2415" />
          <circle cx={x} cy={-44} r={70} fill="url(#lens)" opacity={glow} />
          <circle cx={x + look[0]} cy={-44 + look[1]} r={pupil} fill={INK} />
          <circle cx={x + look[0]} cy={-44 + look[1]} r={pupil * 2.2} fill="none" stroke="#6b5a2c" strokeWidth={5} opacity={0.7} />
          {blink > 0 && <path d={`M${x - 70},-44A70,70 0 0 1 ${x + 70},-44Q${x},${-44 - 90 + blink * 180} ${x - 70},-44Z`} fill={SH} stroke={INK} strokeWidth={6} />}
          <path d={`M${x - 46},-66L${x - 14},-98M${x - 48},-40L${x + 14},-102`} stroke="#fff6d6" strokeWidth={8} opacity={0.35} strokeLinecap="round" />
          <circle cx={x} cy={-44} r={70} fill="none" stroke={INK} strokeWidth={24} />
          <circle cx={x} cy={-44} r={70} fill="none" stroke="#6e4a20" strokeWidth={9} />
        </g>
      ))}
      <P d="M-12,-52Q0,-66 12,-52" w={15} />
      <P d="M-142,-136Q-88,-150 -26,-114M142,-136Q88,-150 26,-114" w={14} />
      {/* mouth with pencil-tip teeth */}
      <P d={mouth} f="#260a0e" w={0} />
      <path d={`M-46,${168 + j * 0.8}Q0,${132 + j * 0.8} 46,${168 + j * 0.8}Q0,${204 + j} -46,${168 + j * 0.8}Z`} fill="#6b2026" />
      {[-98, -74, -49, -24, 1, 26, 51, 76, 99].map((x) => {
        const y = top(x) - 2, l = 24 + 26 * (1 - (x / 125) ** 2);
        return <g key={x}><path d={`M${x - 13},${y - 3}L${x + 13},${y - 3}L${x},${y + l}Z`} fill="#dcbc8c" stroke={INK} strokeWidth={5} strokeLinejoin="round" /><path d={`M${x - 5},${y + l * 0.62}h10L${x},${y + l}Z`} fill={INK} /></g>;
      })}
      {[-80, -54, -28, 0, 28, 54, 80].map((x) => {
        const y = bot(x) + (Math.abs(x) > 60 ? -6 : 0), l = 16 + 20 * (1 - (x / 110) ** 2);
        return <g key={x}><path d={`M${x - 12},${y}L${x + 12},${y}L${x},${y - l}Z`} fill="#c9a676" stroke={INK} strokeWidth={5} strokeLinejoin="round" /><path d={`M${x - 4},${y - l * 0.62}h8L${x},${y - l}Z`} fill={INK} /></g>;
      })}
      <P d={mouth} s={INK} w={20} /><P d={mouth} s="#7d2a2c" w={10} />
    </g>
  );
};

/** Hand with pencil fingers pointing down (+y). tap: 0..1 per finger lifts it. */
export const QuillHand: React.FC<{ lift?: number[]; spread?: number; len?: number }> = ({ lift = [0, 0, 0, 0], spread = 1, len = 190 }) => (
  <g>
    {[[-46, 24, 26], [-17, 8, 40], [15, -8, 36], [44, -25, 18]].map(([x, r, y], i) => (
      <g key={i} transform={`translate(${x},${y - lift[i] * 46}) rotate(${r * spread})`}><Pencil len={len - Math.abs(i - 1.4) * 14} w={27} /></g>
    ))}
    <P d="M-62,-34C-82,20 -66,62 -34,62C-6,78 24,74 40,58C72,52 74,10 52,-34C20,-58 -34,-58 -62,-34Z" f={SKIN} w={9} />
    <path d="M52,-30C72,10 68,50 40,56C52,20 44,-10 30,-40Z" fill={SH} opacity={0.8} />
    {[-42, -14, 14, 38].map((x) => <P key={x} d={`M${x - 8},28q8,-9 16,0`} s="#5c523f" w={6} />)}
  </g>
);

/** Arm: teal sleeve to the first elbow, bare skin after it. */
export const QuillArm: React.FC<{ pts: Pt[]; w?: number }> = ({ pts, w = 46 }) => (
  <>
    <Limb pts={[[pts[1][0] + (pts[2][0] - pts[1][0]) * 0.22, pts[1][1] + (pts[2][1] - pts[1][1]) * 0.22], ...pts.slice(2)]} w={w * 0.78} c={SKIN} shade={SH} />
    <Limb pts={[pts[0], pts[1], [pts[1][0] + (pts[2][0] - pts[1][0]) * 0.3, pts[1][1] + (pts[2][1] - pts[1][1]) * 0.3]]} w={w * 1.25} c={DRESS} shade={DRESS2} />
  </>
);

/** Upper body, neck base at 0,0. */
export const QuillTorso: React.FC<{ long?: boolean }> = ({ long }) => {
  const h = long ? 900 : 640;
  return (
    <g>
      <P d={`M-60,10C-150,30 -200,70 -206,140C-190,240 -120,300 -112,420C-130,${h * 0.7} -170,${h * 0.85} -200,${h}L200,${h}C170,${h * 0.85} 130,${h * 0.7} 112,420C120,300 190,240 206,140C200,70 150,30 60,10Z`} f={DRESS} w={11} />
      <path d={`M206,140C190,240 120,300 112,420C130,${h * 0.7} 170,${h * 0.85} 200,${h}L70,${h}C90,600 40,420 70,300C110,220 130,120 90,24C160,40 200,80 206,140Z`} fill={DRESS2} />
      {[-60, -28].map((x) => <P key={x} d={`M${x},440C${x - 8},${h * 0.7} ${x - 40},${h * 0.85} ${x - 50},${h - 10}`} s={DRESS2} w={7} />)}
      {[130, 200, 270, 340, 410].map((y) => <circle key={y} cx={0} cy={y} r={12} fill="#b8892f" stroke={INK} strokeWidth={6} />)}
      <P d="M-58,-70L-74,22L-38,60L0,30L38,60L74,22L58,-70Z" f="#a59b80" w={9} />
      {[-44, -22, 0, 22, 44].map((x) => <P key={x} d={`M${x},-60V8`} s="#6f6650" w={5} />)}
      <circle cx={0} cy={44} r={24} fill="#7d2a2c" stroke={INK} strokeWidth={8} />
    </g>
  );
};
