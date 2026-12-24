// More places and props, so stories don't all happen in one bedroom.
import React from "react";
import { INK, KidHand, Limb, P, poly, Pt } from "../kit";
import { Creature, CreatureHead } from "./creatures";
import { DoorUnit, Wall } from "./sets";

/** Long corridor. `near` 0..1 brings the figure toward you. */
export const Hall: React.FC<{ dark?: boolean; children?: React.ReactNode }> = ({ dark, children }) => (
  <g>
    <g filter="url(#bg)">
      <path d="M-300,-300H1400V2300H-300Z" fill="#241f2c" /><P d={poly([[-300, -300], [390, 520], [390, 1010], [-300, 2100]])} f="#3b3350" /><P d={poly([[1400, -300], [690, 520], [690, 1010], [1400, 2100]])} f="#322b46" /><P d={poly([[-300, 2300], [-300, 2100], [390, 1010], [690, 1010], [1400, 2100], [1400, 2300]])} f="#4a3022" /><P d={poly([[390, 520], [690, 520], [690, 1010], [390, 1010]])} f="#17131d" />
      <P d={poly([[180, 2200], [470, 1010], [610, 1010], [900, 2200]])} f="#5e2a2c" /><P d={poly([[260, 2200], [488, 1010], [592, 1010], [820, 2200]])} s="#a9813c" w={8} />
      {[[-120, 60, 1720], [170, 330, 1240]].map(([a, b, y], i) => { const yy = (x: number, base: number, k: number) => base + (x - 390) * k; return <g key={i}><P d={poly([[a, yy(a, 620, 0.62)], [b, yy(b, 620, 0.62)], [b, yy(b, 1010, -1.58)], [a, yy(a, 1010, -1.58)]])} f="#6b472c" w={11} /><circle cx={b - 24 + i * 6} cy={(yy(b, 620, 0.62) + yy(b, 1010, -1.58)) / 2} r={13 - i * 4} fill="#c99a3c" stroke={INK} strokeWidth={6} />{y ? null : null}</g>; })}
      <P d={poly([[760, 560], [860, 500], [860, 1000], [760, 940]])} f="#8a7446" w={9} /><P d={poly([[776, 592], [844, 550], [844, 950], [776, 908]])} f="#2f3a4a" w={7} /><P d="M790,860Q800,700 812,690T834,890" f="#6a5a4a" w={6} />
      <P d={poly([[960, 900], [1200, 780], [1200, 1400], [960, 1240]])} f="#5f3f28" w={10} /><P d="M1010,900c-20,-90 70,-120 80,-30" f="#3f5f63" w={9} /><P d="M1040,840q-30,-60 -60,-70M1052,836q0,-70 20,-90" s="#5f7a48" w={9} />
      <P d="M540,-300V330" w={9} /><P d="M480,400Q540,300 600,400Z" f="#8a6a2c" w={9} />
    </g>
    <ellipse cx={540} cy={404} rx={46} ry={12} fill={dark ? "#5b4a2c" : "#ffe2a0"} />{!dark && <circle cx={540} cy={430} r={620} fill="url(#warm)" opacity={0.7} />}
    {children}
  </g>
);

/** Slatted closet doors with a gap in the middle. */
export const Closet: React.FC<{ gap?: number; children?: React.ReactNode }> = ({ gap = 0, children }) => {
  const g = 26 + gap * 230;
  return (<g><Wall floor={1650} /><g filter="url(#bg)"><P d="M90,170H990V1650H90Z" f="#6f4b2e" w={13} /><P d="M150,235H930V1650H150Z" f="#070509" w={10} /></g>
    <clipPath id="closetgap"><path d="M150,235H930V1650H150Z" /></clipPath><g clipPath="url(#closetgap)">{children}</g>
    <g filter="url(#bg)">{[-1, 1].map((d) => <g key={d} transform={`translate(${540 + d * (g / 2)},0) scale(${d},1)`}><P d="M0,236H380V1646H0Z" f="#7d5535" w={12} />{Array.from({ length: 17 }, (_, i) => <g key={i}><P d={`M52,${306 + i * 76}H328V${350 + i * 76}H52Z`} f={i % 2 ? "#5f3f28" : "#65452b"} w={7} /><path d={`M56,${344 + i * 76}H324`} stroke="#9a6c42" strokeWidth={7} /></g>)}<circle cx={32} cy={960} r={22} fill="#c99a3c" stroke={INK} strokeWidth={9} /></g>)}</g></g>);
};

/** Head on the floor, looking under your own bed. */
export const UnderBed: React.FC<{ children?: React.ReactNode }> = ({ children }) => (
  <g><Wall /><g filter="url(#bg)"><P d="M-300,1180H1400V2300H-300Z" f="#5a3a26" w={11} />{Array.from({ length: 13 }, (_, i) => <P key={i} d={`M${540 + (i - 6) * 70},1180L${540 + (i - 6) * 330},2300`} s="#38231a" w={8} />)}</g>
    <path d="M-60,760H1140V1330H-60Z" fill="#060408" />{children}
    <g filter="url(#bg)"><P d="M-100,330Q300,250 640,300T1200,280V820Q900,900 640,850T260,880T-100,840Z" f="#44597a" w={13} /><P d="M-100,430Q300,350 640,400T1200,380" s="#8fa0b8" w={20} /><P d="M120,480q30,180 -10,390M430,470q-30,190 20,390M760,470q40,190 -10,390M1000,450q-20,190 20,400" s="#2f4058" w={11} />
      <P d="M-60,800H50V1400H-60ZM1030,800H1140V1400H1030Z" f="#77502f" w={12} /><P d="M250,1390l100,-20l24,110l-104,16Z" f="#7a2f35" w={10} /><circle cx={820} cy={1470} r={52} fill="#c99a3c" stroke={INK} strokeWidth={10} /><P d="M786,1430q40,40 70,72M770,1480q50,-10 100,-24" w={7} /></g></g>
);

/** Bathroom mirror. `me` is drawn as the kid's reflection. */
export const Mirror: React.FC<{ wrong?: number; fog?: string; children?: React.ReactNode }> = ({ wrong = 0, fog, children }) => (
  <g><g filter="url(#bg)"><path d="M-300,-300H1400V2300H-300Z" fill="#3f5a58" />{Array.from({ length: 9 }, (_, i) => <P key={i} d={`M${-60 + i * 150},-300V2300`} s="#314846" w={8} />)}{Array.from({ length: 13 }, (_, i) => <P key={"h" + i} d={`M-300,${i * 150}H1400`} s="#314846" w={8} />)}
    <P d="M300,90H780V170H300Z" f="#8a6a2c" w={11} />{[370, 540, 710].map((x) => <circle key={x} cx={x} cy={186} r={36} fill="#ffe2a0" stroke={INK} strokeWidth={9} />)}<P d="M150,250H930V1290H150Z" f="#8a7446" w={14} /></g>
    <clipPath id="glass"><path d="M200,300H880V1240H200Z" /></clipPath>
    <g clipPath="url(#glass)"><path d="M200,300H880V1240H200Z" fill="#4c625f" /><g filter="url(#bg)"><P d="M610,330H880V1240H610Z" f="#17131d" w={9} /><P d="M580,310H640V1240H580Z" f="#6f4b2e" w={9} /></g>{children}
      <g filter="url(#boil)" transform={`translate(${430 - wrong * 10},880) rotate(${wrong * 9})`}>
        <P d="M-190,420C-200,250 -120,190 0,190S200,250 190,420Z" f="#8c4526" w={12} /><P d="M-170,300q170,50 340,0M-180,370q180,50 360,0" s="#c98a3a" w={17} />
        <P d="M-136,-60C-150,60 -110,190 0,196S150,60 136,-60C110,-170 -110,-170 -136,-60Z" f="#d39a72" w={12} /><path d="M136,-60C150,60 110,190 10,196C80,120 100,20 80,-120Z" fill="#a8704e" opacity={0.6} />
        <P d="M-150,-20C-190,-210 -60,-240 0,-226C90,-250 190,-190 150,-20C130,-90 90,-120 60,-126C0,-90 -80,-110 -110,-130Z" f="#3a2620" w={12} />
        {[-54, 54].map((x) => wrong > 0.5 ? <g key={x}><ellipse cx={x} cy={14} rx={36} ry={44} fill="#0a0709" stroke={INK} strokeWidth={8} /><circle cx={x} cy={18} r={7} fill="#fff3cf" /></g> : <g key={x}><ellipse cx={x} cy={14} rx={32} ry={28} fill="#e9e1cb" stroke={INK} strokeWidth={8} /><circle cx={x} cy={16} r={13} fill={INK} /></g>)}
        <P d="M0,30q-10,30 8,34" w={7} />{wrong > 0.5 ? <g><P d="M-92,84Q0,160 92,84Q60,170 0,172T-92,84Z" f="#24090d" w={9} />{[-60, -36, -12, 12, 36, 60].map((x) => <path key={x} d={`M${x - 11},${92 + 26 * (1 - (x / 92) ** 2)}h22l-11,24Z`} fill="#ddd2b2" stroke={INK} strokeWidth={4} />)}</g> : <P d="M-28,118q28,-10 56,2" w={9} />}
      </g>
      <path d="M240,300L420,300L200,720V560ZM700,1240L880,900V980L760,1240Z" fill="#dff0ee" opacity={0.12} />{fog && <g><path d="M200,300H880V1240H200Z" fill="#c8d6d2" opacity={0.42} /><text x={540} y={600} textAnchor="middle" fontFamily="Hand" fontSize={fog.length > 12 ? 80 : 110} fill="#1d2a2a">{fog}</text></g>}</g>
    <g filter="url(#bg)"><P d="M60,1500H1020V1640Q1000,1800 860,1800H220Q80,1800 60,1640Z" f="#cfc9b4" w={13} /><P d="M-300,1440H1400V1520H-300Z" f="#d9d3be" w={12} /><P d="M490,1440V1360Q540,1310 600,1370V1400" w={34} /><P d="M490,1440V1360Q540,1310 600,1370V1400" s="#8f9a96" w={18} /><P d="M180,1430v-90h70v90M200,1340l-14,-80M230,1340l22,-86" f="#7a2f35" w={9} /><P d="M820,1430q-6,-70 40,-70t40,70Z" f="#8fae9a" w={9} /></g></g>
);

/** A little kid's crayon drawing: family plus one figure that shouldn't be there. */
export const Drawing: React.FC<{ text?: string; grow?: number }> = ({ text = "", grow = 1 }) => {
  const man = (x: number, y: number, h: number, c: string, girl?: boolean) => <g key={x} fill="none" stroke={c} strokeWidth={11} strokeLinecap="round"><circle cx={x} cy={y - h} r={34} /><path d={`M${x},${y - h + 34}V${y - 60}L${x - 34},${y}M${x},${y - 60}L${x + 34},${y}M${x - 48},${y - h + 90}H${x + 48}${girl ? `M${x - 40},${y - 60}H${x + 40}L${x},${y - h + 60}Z` : ""}`} /><path d={`M${x - 14},${y - h + 8}q14,14 28,0M${x - 12},${y - h - 10}v2M${x + 12},${y - h - 10}v2`} strokeWidth={8} /></g>;
  return (<g filter="url(#boil)"><g transform="translate(540,790) rotate(-3)"><path d="M-400,-510H440V540H-400Z" fill="#0a0709" opacity={0.4} /><P d="M-430,-540H410V510H-430Z" f="#ddd6bf" w={12} />
    <g fill="none" strokeLinecap="round"><circle cx={-330} cy={-430} r={50} stroke="#d6a02c" strokeWidth={14} />{[0, 45, 90, 135, 180, 225, 270, 315].map((a) => <path key={a} d="M66,0H100" transform={`translate(-330,-430) rotate(${a})`} stroke="#d6a02c" strokeWidth={11} />)}<path d="M-400,330q20,-60 40,0t40,0t40,0t40,0t40,0t40,0t40,0t40,0t40,0t40,0t40,0t40,0t40,0t40,0t40,0t40,0t40,0t40,0" stroke="#4f7a3c" strokeWidth={13} /><path d="M-370,320V60H-130V320ZM-396,70L-250,-60L-104,70M-280,320V210H-220V320" stroke="#a03a30" strokeWidth={12} /></g>
    {man(-40, 320, 230, "#2f5a8c")}{man(70, 320, 210, "#8c3a7a", true)}{man(160, 320, 130, "#3c7a4a")}
    <g opacity={grow} fill="none" stroke="#17131a" strokeLinecap="round"><path d="M310,322L300,40M330,322L322,40M296,40L286,-240M326,40L334,-240M290,-200Q200,-80 214,90M332,-200Q390,-60 372,120M214,90l-16,40M214,90l0,46M214,90l18,40M372,120l-14,40M372,120l4,44M372,120l20,36" strokeWidth={13} />{Array.from({ length: 13 }, (_, i) => <path key={i} d={`M${288 + (i % 2) * 6},${-230 + i * 24}l${40 - (i % 3) * 4},12`} strokeWidth={12} />)}<ellipse cx={310} cy={-300} rx={60} ry={74} strokeWidth={14} />{Array.from({ length: 9 }, (_, i) => <path key={"e" + i} d={`M${282 + (i > 4 ? 42 : 0)},${-318 + (i % 5) * 5}h16`} strokeWidth={8} />)}<path d="M268,-272q42,44 84,0M282,-268v14M298,-258v16M316,-256v16M334,-264v14" strokeWidth={8} stroke="#a01f1c" /></g>
    <text x={-10} y={450} textAnchor="middle" fontFamily="Hand" fontSize={text.length > 16 ? 58 : 76} fill="#a01f1c">{text}</text></g></g>);
};

/** Security camera or baby monitor picture. */
export const Cam: React.FC<{ f: number; label?: string; time?: string; children?: React.ReactNode }> = ({ f, label = "CAM 1", time = "", children }) => (
  <g><g style={{ filter: "grayscale(1) sepia(1) hue-rotate(62deg) saturate(2.1) brightness(1.02) contrast(1.15)" }}>{children}</g>
    {Array.from({ length: 48 }, (_, i) => <path key={i} d={`M-300,${i * 42 + ((f * 2) % 42)}H1400`} stroke="#04140a" strokeWidth={9} opacity={0.24} />)}<path d={`M-300,${(f * 19) % 2100}h1700v46h-1700Z`} fill="#d8ffe0" opacity={0.08} />
    <g stroke="#c9f2d2" strokeWidth={9} fill="none" opacity={0.85}><path d="M90,400V310H180M900,310H990V400M990,1400V1490H900M180,1490H90V1400" /></g>
    <g fontFamily="Archivo" fill="#d8ffe0" fontSize={46}><text x={130} y={398}>{label.toUpperCase()}</text>{f % 30 < 18 && <circle cx={782} cy={382} r={17} fill="#ff4a3a" />}<text x={812} y={398}>REC</text><text x={130} y={1462}>{time}</text></g></g>
);

/** The house from the street. */
export const Outside: React.FC<{ children?: React.ReactNode }> = ({ children }) => (
  <g><g filter="url(#bg)"><path d="M-300,-300H1400V2300H-300Z" fill="#141a30" /><circle cx={210} cy={330} r={190} fill="#b9c2c8" opacity={0.1} /><circle cx={210} cy={330} r={92} fill="#d6d3ba" /><circle cx={180} cy={310} r={17} fill="#b0ad92" /><circle cx={236} cy={362} r={24} fill="#b0ad92" />{([[480, 200], [640, 340], [880, 180], [960, 420], [360, 130], [70, 560]] as Pt[]).map(([x, y]) => <circle key={x} cx={x} cy={y} r={5} fill="#c9c9b8" />)}
    <P d="M-300,1180Q200,1090 540,1150T1400,1120V2300H-300Z" f="#1c2a24" /><P d="M200,620L560,380L920,620V1240H200Z" f="#3b3a52" w={13} /><P d="M130,660L560,350L990,660L940,700L560,430L180,700Z" f="#2a2028" w={12} />{Array.from({ length: 9 }, (_, i) => <P key={i} d={`M208,${700 + i * 62}H912`} s="#302f45" w={6} />)}
    <P d="M480,900H640V1240H480Z" f="#6b472c" w={11} /><circle cx={616} cy={1080} r={11} fill="#c99a3c" /><P d="M430,1240H690V1290H430ZM400,1290H720V1344H400Z" f="#5a5668" w={9} /><P d="M270,900H420V1080H270Z" f="#1b2136" w={10} /><P d="M345,900V1080M270,990H420" w={7} /><P d="M500,1344Q420,1600 240,2200H880Q700,1600 640,1344Z" f="#4a4654" w={10} />
    <P d="M1010,1300V760M1010,980L900,840M1010,900L1120,760M1010,800L960,640M1080,820l80,-10M930,880l-60,-10" s="#0d0f17" w={24} /></g>
    <path d="M690,720H850V880H690Z" fill="#f0b552" /><circle cx={770} cy={800} r={360} fill="url(#warm)" opacity={0.75} />{children}<g filter="url(#bg)"><P d="M690,720H850V880H690ZM770,720V880M690,800H850" w={11} /></g></g>
);

/** Your phone, held up. */
export const Phone: React.FC<{ f: number; call?: boolean; from: string; text?: string; time?: string }> = ({ f, call, from, text = "", time = "" }) => {
  const rows: string[] = []; let cur = ""; for (const w of text.split(" ")) { if (cur && (cur + " " + w).length > 17) { rows.push(cur); cur = w; } else cur = cur ? cur + " " + w : w; } if (cur) rows.push(cur);
  const buzz = call ? Math.sin(f * 2.7) * (f % 32 < 18 ? 5 : 0) : 0, pop = Math.min(1, Math.max(0, (f - 12) / 5));
  return (<g filter="url(#boil)"><g transform={`translate(${540 + buzz},850) rotate(${-2 + buzz * 0.2})`}>
    <Limb pts={[[380, 1100], [330, 620], [250, 420]]} w={170} c="#8c4526" shade="#6d331c" />
    <P d="M-330,-560Q-330,-620 -270,-620H270Q330,-620 330,-560V540Q330,600 270,600H-270Q-330,600 -330,540Z" f="#17131a" w={14} /><path d="M-292,-540H292V520H-292Z" fill={call ? "#1f4a3a" : "#26324a"} /><path d="M-60,-588H60" stroke="#3a3440" strokeWidth={14} strokeLinecap="round" />
    <g fontFamily="Archivo" fill="#f4f1e8" textAnchor="middle"><text x={0} y={call ? -190 : -450} fontSize={from.length > 9 ? 54 : 74}>{from}</text>
      {call ? <><circle cx={0} cy={-380} r={86} fill="#2f6b54" stroke="#f4f1e8" strokeWidth={8} /><path d="M0,-420a26,26 0 1 0 .1,0ZM-48,-322q48,-60 96,0" fill="#f4f1e8" /><text x={0} y={-110} fontSize={42} opacity={0.8}>calling{".".repeat(1 + (Math.floor(f / 10) % 3))}</text><circle cx={-140} cy={330} r={74} fill="#b3312c" stroke={INK} strokeWidth={9} /><circle cx={140} cy={330} r={74 + Math.sin(f * 0.5) * 7} fill="#3f9a5c" stroke={INK} strokeWidth={9} /><path d="M-176,330h72M104,330h72M140,294v72" stroke="#f4f1e8" strokeWidth={15} strokeLinecap="round" /></>
        : <><text x={0} y={-390} fontSize={36} opacity={0.7}>{time}</text>{pop > 0 && <g transform={`translate(-262,-300) scale(${0.7 + 0.3 * pop})`}><path d={`M0,30Q0,0 30,0H490Q524,0 524,34V${70 + rows.length * 74}Q524,${104 + rows.length * 74} 490,${104 + rows.length * 74}H60L6,${138 + rows.length * 74}L20,${90 + rows.length * 74}Q0,${90 + rows.length * 74} 0,${60 + rows.length * 74}Z`} fill="#e6dfc8" stroke={INK} strokeWidth={9} strokeLinejoin="round" />{rows.map((q, i) => <text key={i} x={262} y={90 + i * 74} fontSize={48} fill="#221a22">{q}</text>)}</g>}{f > 40 && <g transform="translate(-250,440)">{[0, 1, 2].map((i) => <circle key={i} cx={i * 44} cy={Math.sin(f * 0.35 - i) * 9} r={14} fill="#8fa0b8" />)}</g>}</>}</g>
    {([[330, -40], [336, 70], [326, 176], [306, 270]] as Pt[]).map(([x, y]) => <Limb key={y} pts={[[x + 50, y + 40], [x + 14, y], [x - 60, y + 8]]} w={64} c="#d39a72" />)}<Limb pts={[[-420, 640], [-370, 420], [-300, 300]]} w={78} c="#d39a72" />
  </g></g>);
};

/** Chalk marks on a dark wall: "NIGHT 2", "RULE 3", "9... 10..." */
export const CountCard: React.FC<{ text: string; f: number }> = ({ text, f }) => {
  const words = text.toUpperCase().split(" "), rows: string[] = []; let cur = ""; for (const w of words) { if (cur && (cur + " " + w).length > 9) { rows.push(cur); cur = w; } else cur = cur ? cur + " " + w : w; } rows.push(cur);
  const n = Math.min(5, Math.max(1, parseInt((text.match(/\d+/) ?? ["3"])[0]) || 3)), size = Math.min(230, 1240 / Math.max(...rows.map((q) => q.length)));
  return (<g><Wall c="#1f2b28" s="#1b2522" /><g filter="url(#boil)"><P d="M90,360H990V1210H90Z" s="#4a3322" w={34} /><path d="M106,376H974V1194H106Z" fill="#24332f" />
    <g fontFamily="Hand" fill="#e4e0cf" textAnchor="middle">{rows.map((q, i) => <text key={i} x={540} y={700 + i * size * 1.02 - (rows.length - 1) * size * 0.4} fontSize={size}>{q}</text>)}</g>
    {Array.from({ length: n }, (_, i) => { const d = Math.min(1, Math.max(0, (f - 6 - i * 5) / 4)); return i === 4 ? <path key={i} d={`M330,${1100}L${330 + 330 * d},${1100 - 90 * d}`} stroke="#c9483e" strokeWidth={16} strokeLinecap="round" /> : <path key={i} d={`M${380 + i * 74},1000V${1000 + 120 * d}`} stroke="#e4e0cf" strokeWidth={15} strokeLinecap="round" opacity={d} />; })}
    <P d="M160,1220h120v22h-120Z" f="#e4e0cf" w={7} /></g></g>);
};
export { Creature, CreatureHead, DoorUnit, KidHand };
