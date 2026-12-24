// Rooms and furniture. DoorUnit, WindowUnit and ChairUnit fill the frame at scale 1 (close-ups) and are reused small in the wide shots.
import React from "react";
import { INK, Limb, P, poly, Pt } from "../kit";
import { HumanHead, HumanTorso, Look } from "./people";

export const Wall: React.FC<{ c?: string; s?: string; floor?: number }> = ({ c = "#34344b", s = "#2b2b40", floor }) => (
  <g filter="url(#bg)">
    <path d="M-300,-300H1400V2300H-300Z" fill={c} />
    {Array.from({ length: 16 }, (_, i) => <path key={i} d={`M${-180 + i * 100},-300V2300`} stroke={s} strokeWidth={30} />)}
    {Array.from({ length: 24 }, (_, i) => <path key={i} d={`M${-130 + (i % 8) * 200},${120 + Math.floor(i / 8) * 520 + (i % 2) * 230}q14,-22 28,0q-14,22 -28,0`} fill="#46466180" />)}
    {floor && <><P d={`M-300,${floor}H1400V2300H-300Z`} f="#4a3022" w={11} /><P d={`M-300,${floor - 70}H1400V${floor}H-300Z`} f="#5f422c" w={9} /></>}
  </g>
);

export const DoorUnit: React.FC<{ open?: number; knob?: number; feet?: number; scratch?: number; light?: number; children?: React.ReactNode }> = ({ open = 0, knob = 0, feet = 0, scratch = 0, light = 1, children }) => {
  const x = 840 - open * 420, k = open * 78, f = (u: number) => 240 + (x - 240) * u;
  const panel = (u0: number, u1: number, y0: number, y1: number, key: string) => <P key={key} d={poly([[f(u0), y0 - k * u0], [f(u1), y0 - k * u1], [f(u1), y1 + k * u1], [f(u0), y1 + k * u0]])} f="#5f3f28" w={9} />;
  return (
    <g>
      <g filter="url(#bg)"><P d="M176,164H904V1650H176Z" f="#6f4b2e" w={13} /><P d="M240,230H840V1650H240Z" f="#0c0a10" w={10} /></g>
      <clipPath id="doorway"><path d="M240,230H840V1650H240Z" /></clipPath>
      <g clipPath="url(#doorway)">{open > 0 && <><path d="M240,230H840V1650H240Z" fill="url(#hallN)" />{children}</>}</g>
      <g filter="url(#bg)">
        <P d={poly([[240, 230], [x, 230 - k], [x, 1642 + k], [240, 1642]])} f="#77502f" w={13} />
        {panel(0.12, 0.45, 330, 830, "a")}{panel(0.55, 0.88, 330, 830, "b")}{panel(0.12, 0.45, 1010, 1540, "c")}{panel(0.55, 0.88, 1010, 1540, "d")}
        {[290, 560, 1200, 1590].map((y) => <P key={y} d={`M${f(0.03)},${y}q${(x - 240) * 0.3},14 ${(x - 240) * 0.55},-4`} s="#5a3a22" w={5} />)}
        {scratch > 0 && [0, 1, 2, 3].map((i) => <path key={i} d={`M${330 + i * 62},${520 + i * 16}Q${350 + i * 62},${700} ${318 + i * 62 + scratch * 50},${540 + scratch * 480}`} stroke="#d1a66c" strokeWidth={13} fill="none" strokeLinecap="round" pathLength={1} />)}
      </g>
      <g filter="url(#boil)" transform={`translate(${f(0.9)},930)`}>
        <P d="M-30,-70H30V90H-30Z" f="#8a6a2c" w={9} /><path d="M-7,46h14l5,30h-24Z" fill={INK} /><circle cx={0} cy={38} r={11} fill={INK} />
        <g transform={`rotate(${knob})`}><circle r={52} fill="#c99a3c" stroke={INK} strokeWidth={11} /><path d="M-26,-20Q0,-44 28,-20" stroke="#f3d58a" strokeWidth={9} fill="none" strokeLinecap="round" /><path d="M-22,0H22" stroke="#7d5a1e" strokeWidth={13} strokeLinecap="round" /></g>
      </g>
      {open === 0 && <g><path d="M250,1642H830V1662H250Z" fill="#ffc56b" opacity={0.9 * light} /><path d="M250,1662H830L960,1900H120Z" fill="url(#spill)" opacity={light} />{feet > 0 && <g opacity={feet} fill="#0a0709"><path d="M390,1640H500V1664L480,1900H350ZM590,1640H700V1664L740,1900H610Z" /></g>}</g>}
    </g>
  );
};

export const WindowUnit: React.FC<{ open?: number; latch?: number; curtain?: string; children?: React.ReactNode }> = ({ open = 0, latch = 0, curtain = "#6d2a2e", children }) => {
  const up = open * 380;
  return (
    <g>
      <g filter="url(#bg)"><P d="M176,300H904V1190H176Z" f="#6f4b2e" w={13} /></g>
      <clipPath id="pane"><path d="M222,346H858V1150H222Z" /></clipPath>
      <g clipPath="url(#pane)">
        <path d="M200,300H900V1200H200Z" fill="#16203c" />
        <circle cx={700} cy={520} r={150} fill="#c9cfb8" opacity={0.12} /><circle cx={700} cy={520} r={78} fill="#d6d3ba" /><circle cx={676} cy={500} r={14} fill="#b4b196" /><circle cx={722} cy={548} r={20} fill="#b4b196" />
        {([[280, 420], [350, 610], [460, 400], [560, 700], [800, 760], [300, 820]] as Pt[]).map(([x, y]) => <circle key={x} cx={x} cy={y} r={5} fill="#c9c9b8" />)}
        <P d="M180,1010Q330,930 520,1000T920,960V1220H180Z" f="#0e1626" w={7} />
        <P d="M200,560Q300,600 380,540M300,582L340,650M330,574L420,600M200,680Q260,690 300,720" s="#0a0d16" w={15} />
        {children}
      </g>
      <g filter="url(#bg)">
        <P d="M222,346H858V748H222ZM540,346V748" w={24} s="#6f4b2e" /><P d="M208,332H872V762H208Z" w={8} />
        <g transform={`translate(0,${-up})`}><P d="M222,756H858V1144H222ZM540,756V1144" w={26} s="#7d5535" /><P d="M238,772H528V1130H238ZM552,772H842V1130H552Z" w={7} /></g>
        <path d="M260,380L420,380L290,640L260,640ZM620,800L700,800L590,1060L570,1060Z" fill="#cfd8e8" opacity={open ? 0.04 : 0.09} />
        <P d="M140,1190H940V1244H140Z" f="#7d5535" w={12} />
        {[-1, 1].map((s) => <g key={s} transform={`translate(${540 + s * 400},0) scale(${s},1)`}><P d="M100,250H-120C-90,560 -150,800 -20,1060C20,1160 30,1260 10,1400H110Z" f={curtain} w={12} /><P d="M-70,270C-50,560 -100,800 10,1060M-10,270C0,560 -30,820 50,1100M50,270V1380" s="#481a20" w={10} /></g>)}
        <P d="M30,240H1050" w={30} /><P d="M30,240H1050" s="#a37a34" w={14} />
      </g>
      <g filter="url(#boil)" transform={`translate(540,${752 - up})`}><P d="M-58,-18H58V22H-58Z" f="#8a6a2c" w={8} /><g transform={`rotate(${latch})`}><P d="M-14,-14H92Q108,0 92,14H-14Z" f="#c99a3c" w={8} /></g><circle r={15} fill="#8a6a2c" stroke={INK} strokeWidth={7} /></g>
    </g>
  );
};

/** Armchair, with someone in it if `k` is given. */
export const ChairUnit: React.FC<{ k?: Look; tilt?: number; dy?: number; head?: Omit<React.ComponentProps<typeof HumanHead>, "k"> }> = ({ k, tilt = 0, dy = 0, head }) => (
  <g>
    <g filter="url(#bg)">
      <P d="M170,1640V690C160,430 330,370 540,366C750,370 920,430 910,690V1640Z" f="#59643a" w={14} />
      <path d="M910,690V1640H760C800,1200 820,700 690,392C830,420 916,500 910,690Z" fill="#414a2a" />
      {([[360, 560], [540, 520], [720, 560], [450, 700], [630, 700]] as Pt[]).map(([x, y]) => <g key={x}><P d={`M${x - 26},${y - 18}L${x},${y}L${x + 26},${y - 18}`} s="#3c4527" w={7} /><circle cx={x} cy={y} r={10} fill="#3c4527" stroke={INK} strokeWidth={5} /></g>)}
    </g>
    {k && <g filter="url(#boil)"><g transform={`translate(540,${1050 + dy})`}><HumanTorso k={k} /></g><g transform={`translate(540,${1040 + dy}) rotate(${tilt}) translate(0,-216)`}><HumanHead k={k} {...head} /></g></g>}
    {k && <g filter="url(#bg)"><P d="M236,1420Q380,1330 540,1372T844,1410V1760Q540,1800 236,1760Z" f="#7a5a34" w={12} />{[330, 450, 570, 690, 790].map((x) => <P key={x} d={`M${x},1368q-16,180 4,396`} s="#59401f" w={13} />)}{[1470, 1580, 1690].map((y) => <P key={y} d={`M244,${y}q300,-34 594,-4`} s="#a37e4a" w={11} />)}<P d="M236,1420Q380,1330 540,1372T844,1410" w={12} /></g>}
    <g filter="url(#bg)">
      {!k && <P d="M250,1380Q540,1330 830,1380V1640H250Z" f="#667244" w={12} />}{!k && <P d="M430,1392q110,46 220,0" s="#3c4527" w={9} />}
      {[-1, 1].map((s) => <g key={s} transform={`translate(${540 + s * 370},0) scale(${s},1)`}><P d="M-130,1700V1290C-134,1180 110,1170 112,1290V1700Z" f="#667244" w={13} /><P d="M-84,1290q74,-60 152,0" s="#414a2a" w={9} /></g>)}
    </g>
  </g>
);

export const Lamp: React.FC<{ x: number; y: number; s?: number; on?: number }> = ({ x, y, s = 1, on = 1 }) => (
  <g transform={`translate(${x},${y}) scale(${s})`} filter="url(#bg)"><P d="M-16,-150H16V-10H-16ZM-60,-14H60V8H-60Z" f="#8a6a2c" w={9} /><P d="M-64,-310H64L112,-140H-112Z" f={on > 0.5 ? "#f0c877" : "#8f7a4c"} w={11} /></g>
);

/** The kid's bedroom at night, seen from the bed. */
export const Bedroom: React.FC<{ time?: string; k?: Look; chair?: Omit<React.ComponentProps<typeof ChairUnit>, "k">; door?: React.ComponentProps<typeof DoorUnit>; win?: React.ComponentProps<typeof WindowUnit>; blanket?: number; on?: number }> = ({ time = "", k, chair, door, win, blanket = 0, on = 1 }) => {
  const L = 110, R = 970, T = 300, B = 1150;
  return (
    <g>
      <g filter="url(#bg)">
        <P d={poly([[-300, -200], [1380, -200], [R, T], [L, T]])} f="#201f2d" />
        <P d={poly([[-300, -200], [L, T], [L, B], [-300, 1700]])} f="#292940" /><P d={poly([[1380, -200], [R, T], [R, B], [1380, 1700]])} f="#24243a" />
        <P d={poly([[-300, 1700], [L, B], [R, B], [1380, 1700], [1380, 2300], [-300, 2300]])} f="#4a3022" />
        <P d={`M${L},${T}H${R}V${B}H${L}Z`} f="#34344b" />{Array.from({ length: 14 }, (_, i) => <path key={i} d={`M${L + 32 + i * 61},${T}V${B}`} stroke="#2b2b40" strokeWidth={17} />)}
        {Array.from({ length: 15 }, (_, i) => <P key={i} d={`M${L + i * 61},${B}L${540 + (L + i * 61 - 540) * 2.6},2200`} s="#2a1810" w={6} />)}
        <P d={`M${L},${B - 40}H${R}V${B}H${L}Z`} f="#5f422c" w={7} />
        <P d="M130,470l70,-14l8,120l-70,12Z" f="#8f7f52" w={7} /><P d="M146,560l22,-50l14,24l12,-14l10,30" s="#4a3a22" w={6} />
        <P d="M500,470H590V590H500Z" f="#4d5a72" w={7} /><circle cx={545} cy={530} r={26} fill="#b8892f" stroke={INK} strokeWidth={6} /><P d="M508,546Q545,512 584,516" s="#d8c48a" w={6} />
      </g>
      <g transform="translate(355,1146) scale(.385) translate(-540,-1650)"><DoorUnit light={0.5} {...door} /></g>
      <g transform="translate(755,690) scale(.33) translate(-540,-760)"><WindowUnit {...win} /></g>
      <g filter="url(#bg)"><ellipse cx={500} cy={1370} rx={300} ry={86} fill="#5e2a2c" stroke={INK} strokeWidth={9} /><ellipse cx={500} cy={1370} rx={236} ry={60} fill="none" stroke="#b08a42" strokeWidth={8} />
        <P d="M250,1236l58,-10l12,54l-60,10Z" f="#8f3a2c" w={7} /><P d="M330,1262l44,-4l6,44l-46,4Z" f="#3f5f63" w={7} /><circle cx={296} cy={1200} r={26} fill="#b8892f" stroke={INK} strokeWidth={7} /></g>
      <g transform="translate(800,1400) scale(.47) translate(-540,-1400)"><ChairUnit k={k} {...chair} /></g>
      <g filter="url(#bg)"><P d="M-60,1420H214V1800H-60Z" f="#5f3f28" w={11} /><P d="M-60,1420H226V1452H-60Z" f="#77502f" w={9} /><P d="M-40,1500H186V1610H-40Z" f="#6b4730" w={8} /><circle cx={74} cy={1556} r={13} fill="#c99a3c" stroke={INK} strokeWidth={6} /></g>
      <Lamp x={66} y={1418} s={0.86} on={on} />
      {time && <g><P d="M132,1362h110v58h-110Z" f="#1a1214" w={8} /><text x={187} y={1406} fontFamily="Archivo" fontSize={32} fill="#e0463c" textAnchor="middle">{time}</text></g>}
      <g filter="url(#bg)" transform={`translate(0,${-blanket * 250})`}><P d="M-100,1690Q240,1600 560,1650T1180,1620V2400H-100Z" f="#44597a" w={13} /><P d="M-100,1756Q240,1666 560,1716T1180,1686" s="#8fa0b8" w={18} /><P d="M200,1720Q260,1820 220,1960M640,1740Q600,1840 660,1960M900,1720Q940,1800 900,1930" s="#2f4058" w={10} /></g>
    </g>
  );
};

/** Looking down the stairs from the landing. */
export const Stairs: React.FC<{ children?: React.ReactNode }> = ({ children }) => {
  const n = 9, e = (i: number) => Math.pow(i / n, 0.72), y = (i: number) => 1840 - 900 * e(i), w = (i: number) => 470 - 330 * e(i);
  return (
    <g>
      <g filter="url(#bg)"><path d="M-300,-300H1400V2300H-300Z" fill="#1d1c2a" /><P d={poly([[-300, -300], [400, 330], [400, 940], [-300, 2300]])} f="#2c2c42" /><P d={poly([[1400, -300], [680, 330], [680, 940], [1400, 2300]])} f="#262639" /><P d={poly([[400, 330], [680, 330], [680, 940], [400, 940]])} f="#0a080d" />
        <P d="M60,520L220,590V860L60,850Z" f="#7a6a44" w={9} /><P d="M92,570L190,614V820L92,812Z" f="#2f3a4a" w={7} /><circle cx={142} cy={690} r={30} fill="#a98a68" stroke={INK} strokeWidth={6} /><P d="M104,790q38,-70 78,6" f="#5a3a3a" w={6} /></g>
      <circle cx={540} cy={820} r={360} fill="url(#warm)" opacity={0.75} />
      <clipPath id="well"><path d="M400,330H680V940H400Z" /></clipPath>
      <g filter="url(#bg)">{Array.from({ length: n }, (_, k) => n - 1 - k).map((i) => <g key={i}><P d={poly([[540 - w(i + 1), y(i + 1)], [540 + w(i + 1), y(i + 1)], [540 + w(i), y(i)], [540 - w(i), y(i)]])} f={["#7a5432", "#6e4b2d"][i % 2]} w={8} /><path d={`M${540 - w(i + 1)},${y(i + 1)}H${540 + w(i + 1)}l${(w(i) - w(i + 1)) * 0.45},${(y(i) - y(i + 1)) * 0.45}H${540 - w(i + 1) - (w(i) - w(i + 1)) * 0.45}Z`} fill="#1d120b" opacity={0.7} /><P d={`M${540 - w(i)},${y(i)}H${540 + w(i)}`} s="#a87a48" w={9} /></g>)}
        <P d={poly([[540 - w(n) * 0.5, y(n)], [540 + w(n) * 0.5, y(n)], [540 + w(0) * 0.5, y(0) + 40], [540 - w(0) * 0.5, y(0) + 40]])} f="#5e2a2c" w={7} />
        {Array.from({ length: n }, (_, i) => <P key={i} d={`M${540 - w(i) * 0.5},${y(i)}H${540 + w(i) * 0.5}`} s="#3a171b" w={10} />)}</g>
      {children}
      <g filter="url(#bg)">{[0.3, 1.4, 2.8, 4.4, 6.2, 8].map((i) => { const x = 545 + w(i), t = (x - 690) / 340; return <P key={i} d={`M${x},${y(i)}V${866 + t * 60}`} w={30 - 20 * e(i)} s="#7d5535" />; })}<P d="M1120,940L684,866" w={52} /><P d="M1120,940L684,866" s="#8d6038" w={34} /></g>
    </g>
  );
};

export const Kitchen: React.FC = () => (
  <g>
    <g filter="url(#bg)">
      <path d="M-300,-300H1400V2300H-300Z" fill="#6d6a48" /><path d="M-300,820H1400V1130H-300Z" fill="#8d8a6c" />{Array.from({ length: 34 }, (_, i) => <path key={i} d={`M${-200 + (i % 17) * 90},${i < 17 ? 820 : 975}v150`} stroke="#6f6c52" strokeWidth={6} />)}<P d="M-300,975H1400M-300,820H1400" s="#6f6c52" w={7} />
      <P d="M-300,1130H1400V1700H-300Z" f="#7a5434" w={11} /><P d="M-300,1110H1400V1160H-300Z" f="#a08b68" w={9} />
      <P d="M-60,230H270V640H-60Z" f="#7a5434" w={11} /><P d="M-20,270H86V600H-20ZM126,270H234V600H126Z" f="#6b4730" w={8} />
      <P d="M360,330H700V700H360Z" f="#a3b6b8" w={18} s="#6b4a2e" /><path d="M370,340H690V690H370Z" fill="#c48a52" /><P d="M370,600q80,-60 170,-20t150,-10v120H370Z" f="#5a4a3a" w={6} /><circle cx={600} cy={480} r={42} fill="#f0d08a" /><P d="M530,330V700M360,515H700" s="#6b4a2e" w={14} />
      <P d="M330,320C340,430 420,440 440,330ZM730,320C720,430 640,440 620,330Z" f="#7a2f35" w={9} />
      <P d="M790,330H1140V1640H790Z" f="#b3ae98" w={13} /><P d="M790,760H1140" w={10} /><P d="M826,600V710M826,810V980" s="#6f6a58" w={20} />
      <P d="M880,420l90,-8l8,100l-90,8Z" f="#d8cda8" w={7} /><P d="M896,490l24,-44l20,26l14,-20l16,30" s="#8f3a2c" w={6} /><P d="M1000,460h56v70h-56Z" f="#8aa07a" w={7} /><circle cx={925} cy={414} r={12} fill="#b3312c" stroke={INK} strokeWidth={5} /><circle cx={1028} cy={462} r={12} fill="#c99a3c" stroke={INK} strokeWidth={5} /><P d="M880,570h70v90h-70Z" f="#d8cda8" w={7} />
      <P d="M40,1106c-10,-90 130,-90 120,0Z" f="#7a2f35" w={10} /><P d="M160,1060q50,-10 40,40M100,1032v-20" w={12} /><P d="M250,1106v-80h20v80M284,1106v-104h20v104" f="#8a6a2c" w={8} />
    </g>
    <g filter="url(#bg)"><P d="M540,-300V60" w={12} /><P d="M400,170Q420,50 540,50T680,170Z" f="#4f6040" w={12} /></g><ellipse cx={540} cy={176} rx={120} ry={22} fill="#ffe2a0" />
  </g>
);

export const Table: React.FC<{ y?: number }> = ({ y = 1600 }) => <g filter="url(#bg)"><P d={`M-100,${y}H1180V2300H-100Z`} f="#84582f" w={13} /><path d={`M-100,${y + 9}H1180V${y + 38}H-100Z`} fill="#a87440" />{[110, 200, 290].map((d, i) => <P key={d} d={`M${-60 + i * 130},${y + d}q300,${i % 2 ? 22 : -18} 620,4t700,0`} s="#5f3d20" w={6} />)}</g>;

/** A handwritten note. Red line is the rule. */
export const Note: React.FC<{ lines: { t: string; red?: boolean }[]; tilt?: number; big?: boolean }> = ({ lines, tilt = -3, big }) => {
  const rows: { t: string; red?: boolean }[] = [];
  for (const l of lines) { let cur = ""; for (const w of l.t.split(" ")) { if (cur && (cur + " " + w).length > (big ? 10 : l.red ? 13 : 17)) { rows.push({ t: cur, red: l.red }); cur = w; } else cur = cur ? cur + " " + w : w; } if (cur) rows.push({ t: cur, red: l.red }); }
  const step = Math.min(big ? 190 : 126, 760 / Math.max(rows.length, 1));
  return (
    <g filter="url(#boil)"><g transform={`translate(540,800) rotate(${tilt})`}>
      <path d="M-340,-470H400V500H-340Z" fill="#0a0709" opacity={0.4} /><P d="M-370,-500H370V420L300,480H-370Z" f="#ddd2ae" w={12} /><P d="M370,420L292,410L300,480Z" f="#b3a880" w={9} />
      {Array.from({ length: 7 }, (_, i) => <path key={i} d={`M-358,${-340 + i * 116}H358`} stroke="#a3a9bd" strokeWidth={4} opacity={0.7} />)}
      {rows.map((r, i) => <text key={i} x={-300} y={(big ? 20 - ((rows.length - 1) * step) / 2 : -372) + i * step + (r.red ? 6 : 0)} fontFamily="Hand" fontSize={(big ? 134 : r.red ? 90 : 68) * Math.min(1, step / (big ? 150 : 110))} fill={r.red ? "#a01f1c" : "#28202a"}>{r.t}</text>)}
    </g></g>
  );
};
export const HandArm: React.FC<{ pts: Pt[]; k: Look; w?: number }> = ({ pts, k, w = 92 }) => <Limb pts={pts} w={w} c={k.cloth} shade={k.cloth2} />;
