// The protector (mom, dad, grandpa...). Drawn at the same scale as every other head: about 300 wide, chin near y=230.
import React from "react";
import { INK, Limb, P, Pt } from "../kit";

export const seeded = (text: string) => {
  let h = 2166136261;
  for (const c of text) h = Math.imul(h ^ c.charCodeAt(0), 16777619);
  return () => { h = Math.imul(h ^ (h >>> 15), 2246822507); h = Math.imul(h ^ (h >>> 13), 3266489909); h ^= h >>> 16; return (h >>> 0) / 4294967296; };
};
const pick = <T,>(r: () => number, xs: readonly T[]) => xs[Math.floor(r() * xs.length) % xs.length];

export type Look = { who: string; skin: string; sh: string; hair: string; hair2: string; cloth: string; cloth2: string };
export const lookOf = (title: string, who: string): Look => {
  const r = seeded(title + "|p"); r();
  const [skin, sh] = pick(r, [["#d3a27c", "#a5744f"], ["#b98560", "#8d5f41"], ["#94664a", "#6d4733"], ["#dcb491", "#af8260"]] as const);
  const [cloth, cloth2] = pick(r, [["#7a2f35", "#57202a"], ["#3f5f63", "#2b4448"], ["#8a6a2e", "#654b1e"], ["#5c4470", "#42304f"], ["#4f6040", "#38462d"]] as const);
  const [hair, hair2] = who.startsWith("grand") ? ["#c9c4b6", "#99937f"] : pick(r, [["#4a2a1c", "#6d4430"], ["#2a2020", "#4c3c3a"], ["#7a4a22", "#a06a38"]] as const);
  return { who, skin, sh, hair, hair2, cloth, cloth2 };
};

export type Eyes = "open" | "closed" | "wide" | "hollow";
export const HumanHead: React.FC<{ k: Look; eyes?: Eyes; look?: Pt; jaw?: number; mood?: "smile" | "flat" | "scared" | "grin" }> = ({ k, eyes = "open", look = [0, 0], jaw = 0, mood = "flat" }) => {
  const old = k.who.startsWith("grand"), man = k.who === "dad" || k.who === "grandpa", mom = !man;
  const j = jaw * 46, chin = (k.who === "grandpa" ? 248 : 226) + j;
  const face = man
    ? `M-140,-120C-154,20 -150,110 -114,${170 + j * 0.6}C-80,${chin + 8} 80,${chin + 8} 114,${170 + j * 0.6}C150,110 154,20 140,-120C110,-212 -110,-212 -140,-120Z`
    : `M-132,-110C-152,30 -134,126 -74,${186 + j * 0.7}C-34,${chin + 6} 34,${chin + 6} 74,${186 + j * 0.7}C134,126 152,30 132,-110C100,-212 -100,-212 -132,-110Z`;
  const eye = (x: number) => {
    if (eyes === "hollow") return <g key={x}><ellipse cx={x} cy={-22} rx={45} ry={52} fill="#0a0709" stroke={INK} strokeWidth={8} /><circle cx={x + look[0]} cy={-18 + look[1]} r={7} fill="#efe6c8" /><path d={`M${x - 12},32Q${x - 16},80 ${x - 8},118`} stroke="#0a0709" strokeWidth={9} fill="none" strokeLinecap="round" /></g>;
    if (eyes === "closed") return <g key={x}><path d={`M${x - 40},-30Q${x},8 ${x + 40},-30L${x + 40},-46Q${x},-66 ${x - 40},-46Z`} fill={k.sh} opacity={0.6} /><P d={`M${x - 42},-24Q${x},10 ${x + 42},-24`} w={10} />{[-22, 0, 22].map((d) => <P key={d} d={`M${x + d},${-4 - Math.abs(d) * 0.2}l${d * 0.2},14`} w={6} />)}</g>;
    const ry = eyes === "wide" ? 42 : 29;
    return <g key={x}><path d={`M${x - 46},4Q${x},44 ${x + 46},4`} stroke={k.sh} strokeWidth={7} fill="none" /><ellipse cx={x} cy={-24} rx={40} ry={ry} fill="#e9e1cb" stroke={INK} strokeWidth={9} /><circle cx={x + look[0]} cy={-22 + look[1]} r={eyes === "wide" ? 11 : 15} fill={INK} />{eyes === "wide" ? <path d={`M${x - 32},-22l14,4M${x + 32},-18l-13,2`} stroke="#a04a40" strokeWidth={4} /> : <P d={`M${x - 42},-34Q${x},-62 ${x + 42},-34`} w={12} />}</g>;
  };
  const by = eyes === "wide" ? -104 : -82, bt = mood === "scared" || eyes === "wide" ? -14 : eyes === "hollow" ? 16 : 2;
  const mouthY = k.who === "grandpa" ? 142 : 128;
  return (
    <g>
      {mom && !old && <P d="M-150,-70C-196,-226 -84,-280 0,-274C84,-280 196,-226 150,-70L176,150C186,250 128,256 112,190H-112C-128,256 -186,250 -176,150Z" f={k.hair} w={11} />}
      {mom && old && <><P d="M-70,-250C-90,-350 90,-350 70,-250Z" f={k.hair} w={10} /><P d="M-152,-50C-196,-226 -84,-272 0,-268C84,-272 196,-226 152,-50Z" f={k.hair} w={11} /></>}
      {[-1, 1].map((s) => <g key={s}><P d={`M${s * 134},-34C${s * 178},-48 ${s * 176},40 ${s * 134},40Z`} f={k.sh} w={9} /></g>)}
      <P d={face} f={k.skin} w={11} />
      <path d={`M138,-110C152,30 146,110 104,${176 + j * 0.6}C78,${chin} 40,${chin} 14,${chin}C76,${chin - 40} 100,110 104,20C108,-60 104,-120 84,-176Z`} fill={k.sh} opacity={0.6} />
      {k.who === "dad" && <path d={`M-134,70C-120,${200 + j} -60,${chin} 0,${chin}C60,${chin} 120,${200 + j} 134,70C100,96 60,88 0,88C-60,88 -100,96 -134,70Z`} fill={k.hair} opacity={0.36} />}
      {old && ["M-70,-140q70,-16 140,2", "M-56,-168q56,-10 112,2", "M-118,20q14,14 10,34", "M118,20q-14,14 -10,34"].map((d) => <P key={d} d={d} s={k.sh} w={6} />)}
      {/* hair */}
      {mom && <><P d="M-140,-40C-164,-196 -50,-246 24,-236C-10,-160 -96,-128 -140,-40Z" f={k.hair} w={9} /><P d="M140,-40C164,-196 80,-246 24,-236C46,-160 110,-130 140,-40Z" f={k.hair} w={9} /><P d="M-112,-140Q-70,-196 -8,-212M66,-204Q104,-176 122,-128" s={k.hair2} w={8} /></>}
      {k.who === "dad" && <><P d="M-150,-64C-182,-240 -60,-280 34,-268C140,-264 184,-190 150,-64C138,-124 118,-154 88,-166C20,-132 -64,-142 -106,-168C-130,-146 -142,-116 -150,-64Z" f={k.hair} w={10} /><P d="M-116,-196Q-40,-240 60,-228M-70,-172Q0,-196 96,-190" s={k.hair2} w={8} /></>}
      {k.who === "grandpa" && [-1, 1].map((s) => <P key={s} d={`M${s * 126},-124C${s * 200},-150 ${s * 210},-60 ${s * 178},-40C${s * 196},0 ${s * 150},20 ${s * 138},-14Z`} f={k.hair} w={9} />)}
      {eye(-60)}{eye(60)}
      {k.who === "grandpa" && eyes !== "hollow" && <g fill="none" stroke="#5b431f" strokeWidth={8}><circle cx={-60} cy={-20} r={56} /><circle cx={60} cy={-20} r={56} /><path d="M-6,-26Q0,-34 6,-26" /></g>}
      {[-1, 1].map((s) => <P key={s} d={`M${s * 104},${by + bt * -0.4 + 14}Q${s * 66},${by - 16} ${s * 24},${by + bt}`} s={old ? k.hair : k.hair} w={k.who === "grandpa" ? 20 : 15} />)}
      <P d={man ? "M2,-10C0,30 -34,54 -24,72Q0,92 28,72" : "M2,0C0,30 -20,48 -12,62Q2,74 16,62"} s={INK} w={8} />
      {/* mouth */}
      {mood === "grin" ? (
        <g><P d={`M-100,92Q0,170 100,92Q78,${168 + j} 0,${178 + j}Q-78,${168 + j} -100,92Z`} f="#1c0709" w={10} />{[-74, -50, -25, 0, 25, 50, 74].map((x) => { const y = 94 + 38 * (1 - (x / 100) ** 2); return <path key={x} d={`M${x - 12},${y - 4}h24l-12,${26 + (25 - Math.abs(x) * 0.25)}Z`} fill="#e2d9bd" stroke={INK} strokeWidth={5} strokeLinejoin="round" />; })}</g>
      ) : jaw > 0.06 ? (
        <g><P d={`M-46,${mouthY - 6}Q0,${mouthY - 20} 46,${mouthY - 6}Q${40},${mouthY + 18 + j * 1.3} 0,${mouthY + 22 + j * 1.4}Q-40,${mouthY + 18 + j * 1.3} -46,${mouthY - 6}Z`} f="#3a1014" w={9} /><path d={`M-34,${mouthY - 7}Q0,${mouthY - 16} 34,${mouthY - 7}L30,${mouthY + 5}H-30Z`} fill="#e2d9bd" /></g>
      ) : (
        <P d={mood === "smile" ? `M-52,${mouthY - 10}Q0,${mouthY + 34} 54,${mouthY - 14}` : mood === "scared" ? `M-42,${mouthY + 8}q14,-14 28,0t28,0t28,0` : `M-38,${mouthY}Q0,${mouthY + 8} 40,${mouthY - 2}`} w={10} />
      )}
      {k.who === "grandpa" && <P d={`M0,96C-30,76 -96,92 -108,130C-70,140 -30,136 0,118C30,136 70,140 108,130C96,92 30,76 0,96Z`} f={k.hair} w={8} />}
    </g>
  );
};

/** Shoulders and chest, neck base at 0,0. */
export const HumanTorso: React.FC<{ k: Look }> = ({ k }) => (
  <g>
    <P d="M-52,-80V40H52V-80Z" f={k.sh} w={10} />
    <P d="M-60,10C-170,26 -232,70 -244,170C-250,320 -226,460 -222,720H222C226,460 250,320 244,170C232,70 170,26 60,10Q0,70 -60,10Z" f={k.cloth} w={12} />
    <path d="M244,170C250,320 226,460 222,720H120C150,520 140,300 96,18C180,30 232,70 244,170Z" fill={k.cloth2} />
    {k.who === "dad" ? [150, 260, 370, 480, 590].map((y) => <path key={y} d={`M-232,${y}Q0,${y + 24} 234,${y}`} stroke={k.cloth2} strokeWidth={16} fill="none" opacity={0.75} />).concat([-150, -50, 50, 150].map((x) => <path key={"v" + x} d={`M${x},40V720`} stroke={k.cloth2} strokeWidth={12} opacity={0.6} />)) : k.who === "grandpa" ? [170, 250, 330, 410, 490].map((y) => <path key={y} d={`M-226,${y}l38,-26l38,26l38,-26l38,26l38,-26l38,26l38,-26l38,26l38,-26l38,26l38,-26`} stroke={k.cloth2} strokeWidth={9} fill="none" />) : null}
    {k.who === "dad" || k.who === "grandpa"
      ? <P d="M-62,-4L-112,44L-34,112L0,56L34,112L112,44L62,-4Q0,60 -62,-4Z" f="#b9ad90" w={9} />
      : <><P d="M-60,8L0,190L60,8Q0,66 -60,8Z" f="#c3b592" w={9} /><P d="M0,190V720" s={k.cloth2} w={9} />{[260, 350, 440, 530].map((y) => <circle key={y} cx={-22} cy={y} r={11} fill="#c3b592" stroke={INK} strokeWidth={6} />)}</>}
  </g>
);

/** Protector's bare hand, palm at 0,0, fingers up. */
export const HumanHand: React.FC<{ k: Look; point?: boolean }> = ({ k, point }) => (
  <g>
    {([[-46, -108], [-16, -142], [18, -136], [48, -100]] as Pt[]).map(([x, y], i) => <Limb key={i} pts={[[x * 0.8, -20], [x, point && i !== 1 ? -46 : y]]} w={33} c={k.skin} ol={8} />)}
    <Limb pts={[[-44, 34], [-84, 0], [point ? -40 : -100, -42]]} w={35} c={k.skin} ol={8} />
    <P d="M-62,-36C-76,30 -66,76 -40,84C-6,96 30,92 50,72C72,36 72,0 58,-36C20,-58 -34,-56 -62,-36Z" f={k.skin} w={9} />
    <P d="M-40,4Q0,24 42,-2" s={k.sh} w={6} />
  </g>
);
