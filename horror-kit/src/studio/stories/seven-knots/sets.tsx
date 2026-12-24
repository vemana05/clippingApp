import React from "react";
import { Ctx, Drift, Layer, Light, mix, P, poly, Pt, rnd, Sky, Stars, THEME, Tint, Tube, Tuft } from "../../engine";

export type Tod = "night" | "day" | "dusk" | "dawn";
const SKY: Record<Tod, string[]> = { night: ["#0a0f2a", "#141d45", "#2b3568", "#4a4a78"], day: ["#5aa6cf", "#92cbdc", "#d6e6d2", "#f3dcae"], dusk: ["#2b2a5c", "#7a3f70", "#d8694f", "#f3ae62"], dawn: ["#31406f", "#8d6a8c", "#e79a78", "#f8d199"] };
const G: Record<Tod, [string, string, string]> = { night: ["#3a3650", "#2c2a42", "#4d4760"], day: ["#d1a26a", "#b98550", "#e4be88"], dusk: ["#a8654f", "#84483f", "#c98360"], dawn: ["#b58566", "#8f6350", "#d8a883"] };

/** The ranch: mesquite tree on the left, house on the right, nothing else for a mile. */
export const Ranch: React.FC<{ tod: Tod; f: number; lit?: boolean; inTree?: React.ReactNode; onRoof?: React.ReactNode; front?: React.ReactNode; porch?: React.ReactNode }> = ({ tod, f, lit = true, inTree, onRoof, front, porch }) => {
  const [g, g2, g3] = G[tod], n = tod === "night", wood = "#8b6c54", wood2 = "#6d5240";
  const cloud = (x: number, y: number, s: number) => <g transform={`translate(${x + ((f * 0.25 * s) % 400)},${y}) scale(${s})`} opacity={n ? 0.25 : 0.85}><path d="M-150,20C-190,20 -186,-36 -140,-34C-130,-84 -60,-84 -44,-50C-20,-90 60,-80 62,-34C110,-44 140,20 96,20Z" fill={n ? "#5a6396" : tod === "day" ? "#fff6e2" : "#f7bd92"} /></g>;
  return (<>
    <Layer d={0.06}><Sky id={"sky" + tod} stops={SKY[tod]} />{n && <><Stars n={130} /><Light x={820} y={330} r={420} kind="cold" o={0.7} /><circle cx={820} cy={330} r={82} fill="#eef0dc" />{[[-22, -18, 15], [22, 20, 20], [30, -30, 9]].map(([x, y, r]) => <circle key={x} cx={820 + x} cy={330 + y} r={r} fill="#cfd1bd" />)}</>}{tod !== "night" && <circle cx={tod === "day" ? 780 : 300} cy={tod === "day" ? 280 : 1010} r={90} fill="#fff1c4" />}</Layer>
    <Layer d={0.16}>{cloud(100, 520, 1.1)}{cloud(760, 640, 0.8)}{cloud(420, 380, 0.6)}</Layer>
    <Layer d={0.3}><path d="M-700,1180L-520,1010H-260L-190,1090L-40,1080L30,940H330L410,1060L620,1080L720,980H1010L1090,1100L1700,1060V1500H-700Z" fill={n ? "#232a55" : tod === "day" ? "#c08a72" : "#8b4f63"} /><path d="M30,940H330L410,1060L380,1200H-40ZM720,980H1010L1090,1100L1040,1200H680Z" fill={n ? "#1c2247" : tod === "day" ? "#a8735f" : "#74405a"} /></Layer>
    <Layer d={0.5}><path d="M-700,1230Q-200,1170 300,1214T1700,1190V1700H-700Z" fill={n ? "#2f3055" : tod === "day" ? "#c99e6a" : "#a0604f"} />{Array.from({ length: 26 }, (_, i) => <Tuft key={i} x={-500 + i * 80 + rnd(i) * 40} y={1226 + rnd(i + 9) * 24} n={5} h={26 + rnd(i) * 22} w={24} c={n ? "#1d2142" : tod === "day" ? "#7c8a4a" : "#5a4046"} seed={i} />)}
      <g transform="translate(560,1210)"><P d="M-26,0L-8,-250M26,0L8,-250M-20,-80H20M-15,-160H15M-20,-80L15,-160M20,-80L-15,-160" s={n ? "#171a35" : "#5d4638"} w={7} /><g transform={`translate(0,-262) rotate(${f * 1.4})`}>{Array.from({ length: 10 }, (_, i) => <path key={i} transform={`rotate(${i * 36})`} d="M-5,-12L-13,-66H13L5,-12Z" fill={n ? "#1d2142" : "#8c7060"} />)}</g></g></Layer>
    <Layer d={1}>
      <path d="M-900,1300Q-200,1262 400,1290T2000,1280V3200H-900Z" fill={g} /><path d="M-900,1420Q100,1370 900,1420T2000,1400V1460Q900,1470 300,1440T-900,1480Z" fill={g3} opacity={0.4} />
      <path d="M800,1330C700,1500 420,1560 380,1900L300,2600H900C860,2100 880,1700 1010,1330Z" fill={g3} opacity={0.75} />{Array.from({ length: 40 }, (_, i) => <ellipse key={i} cx={-500 + rnd(i) * 2100} cy={1360 + rnd(i + 60) * 700} rx={8 + rnd(i + 5) * 20} ry={4 + rnd(i + 5) * 7} fill={g2} opacity={0.75} />)}
      {/* fence */}
      {Array.from({ length: 9 }, (_, i) => <P key={i} d={`M${-560 + i * 130},1330V1220`} s={wood2} w={16} />)}<P d="M-600,1250Q-100,1262 480,1246M-600,1290Q-100,1302 480,1288" s={wood2} w={8} />
      {/* house */}
      <g>
        <P d="M560,930H1360V1320H560Z" f={wood} />{Array.from({ length: 11 }, (_, i) => <P key={i} d={`M562,${962 + i * 34}H1358`} s={wood2} w={4} />)}
        <P d="M500,950L700,700H1220L1420,950Z" f="#7b4a40" />{Array.from({ length: 13 }, (_, i) => <P key={i} d={`M${716 + i * 41},704L${530 + i * 73},946`} s="#5d352f" w={5} />)}<path d="M700,700H1220L1240,726H680Z" fill="#96604f" />
        <P d="M1130,640h70v110h-70Z" f="#8b5a4a" /><P d="M1120,628h90v24h-90Z" f="#74483b" />
        <P d="M650,1040H790V1190H650Z" f={lit ? "#ffcf73" : n ? "#1d2140" : "#4c5a6a"} w={8} /><P d="M720,1040V1190M650,1112H790" w={7} />{lit && <path d="M654,1044h30q-6,70 -30,96ZM786,1044h-30q6,70 30,96Z" fill="#a8433a" />}
        <P d="M880,1010H1010V1312H880Z" f="#5a7f7c" w={8} /><P d="M900,1034h90v100h-90ZM900,1160h90v126h-90Z" s="#3f5f5c" w={6} /><circle cx={992} cy={1170} r={8} fill="#e0b04e" stroke={THEME.ink} strokeWidth={4} />
        <P d="M1100,1040H1240V1190H1100Z" f={lit ? "#ffcf73" : n ? "#1d2140" : "#4c5a6a"} w={8} /><P d="M1170,1040V1190M1100,1112H1240" w={7} />
        <P d="M520,960H1400L1440,1016H480Z" f="#8f5a4c" /><P d="M480,1016H1440V1034H480Z" f="#6b4038" w={5} />
        {[540, 830, 1070, 1370].map((x) => <P key={x} d={`M${x - 13},1034h26V1322h-26Z`} f="#a98a6c" w={5} />)}
        <P d="M500,1310H1420V1352H500Z" f="#9a7857" /><P d="M860,1352H1040V1384H860ZM840,1384H1060V1420H840Z" f="#86674a" />{[620, 740, 1140, 1260].map((x) => <P key={x} d={`M${x},1312V1350`} s={wood2} w={4} />)}
        <g transform="translate(1290,1306)"><P d="M-60,0Q0,18 64,0" w={9} /><P d="M-44,-4V-70H40V-4M-44,-70L-56,-170M36,-70L30,-170M-56,-164H32" s="#5b4334" w={11} /></g>
        <g transform="translate(584,1310)"><P d="M-26,0L-34,-56H34L26,0Z" f="#b0563c" w={5} /><P d="M0,-56C-10,-110 -46,-110 -40,-140M0,-56C4,-120 30,-118 34,-150M0,-56V-150" s="#5f7a44" w={11} /></g>
      </g>
      {lit && n && <><Light x={720} y={1130} r={300} o={0.7} flicker={0.4} /><Light x={1170} y={1130} r={300} o={0.6} flicker={0.4} /><path d="M640,1352H800L900,1560H520Z" fill="#ffc56b" opacity={0.16} /></>}
      {onRoof}{porch}
      {/* mesquite tree */}
      <g><Tube p={[[96, 1370], [120, 1120], [60, 900], [160, 640]]} w={78} c="#5a4438" sh="#3f2e27" /><Tube p={[[90, 960], [-60, 820], [-210, 760]]} w={42} c="#5a4438" sh="#3f2e27" /><Tube p={[[110, 860], [270, 760], [420, 742]]} w={44} c="#5a4438" sh="#3f2e27" /><Tube p={[[140, 700], [50, 560], [10, 430]]} w={30} c="#5a4438" /><Tube p={[[160, 680], [260, 560], [330, 430]]} w={28} c="#5a4438" /><P d="M80,1180q26,40 8,90M110,1050q-20,60 6,110" s="#3a2a24" w={7} /><P d="M40,1376q-50,14 -90,40M150,1372q50,10 90,44" s="#5a4438" w={26} /></g>
      <g>{[[-220, 700, 130], [-90, 640, 150], [20, 480, 160], [180, 420, 170], [330, 480, 150], [430, 660, 130], [110, 590, 130], [-20, 380, 120], [260, 340, 120]].map(([x, y, r], i) => <g key={i} transform={`translate(${Math.sin(f * 0.03 + i) * 5},0)`} opacity={inTree && (i === 5 || i === 6) ? 0 : 1}><path d={Array.from({ length: 13 }, (_, k) => { const a = (k / 13) * Math.PI * 2, q = r * (0.8 + rnd(i * 20 + k) * 0.34); return `${k ? "L" : "M"}${x + Math.cos(a) * q},${y + Math.sin(a) * q * 0.62}`; }).join("") + "Z"} fill={n ? ["#26334a", "#2e3d55", "#1f2a40"][i % 3] : tod === "day" ? ["#7f9150", "#93a55e", "#6c7d44"][i % 3] : ["#6d5a48", "#7c6850", "#5b4a40"][i % 3]} strokeLinejoin="round" stroke={n ? "#26334a" : tod === "day" ? "#6c7d44" : "#5b4a40"} strokeWidth={14} />{Array.from({ length: 9 }, (_, k) => <Tuft key={k} x={x - r * 0.7 + k * r * 0.18} y={y + (rnd(i + k * 3) - 0.3) * r * 0.7} n={5} h={26} w={22} c={n ? "#42567a" : tod === "day" ? "#aebf72" : "#a08562"} seed={i * 9 + k} />)}</g>)}</g>
      {inTree}
      {Array.from({ length: 24 }, (_, i) => <Tuft key={i} x={-460 + i * 88 + rnd(i) * 50} y={1420 + rnd(i + 31) * 330} n={7} h={38 + rnd(i) * 34} w={34} c={n ? "#23263f" : tod === "day" ? "#9a9a55" : "#75543f"} seed={i * 5} />)}
      {front}
    </Layer>
    {n && <Layer d={1}><Tint c="#33407e" o={0.5} />{lit && <><Light x={720} y={1130} r={380} o={0.75} flicker={0.4} /><Light x={1170} y={1130} r={380} o={0.65} flicker={0.4} /></>}</Layer>}
    {tod !== "night" && <Layer d={1}><Tint c={tod === "day" ? "#ffd48a" : "#ff9c66"} o={0.13} mode="overlay" /></Layer>}
    <Layer d={1.5}><g transform="translate(-120,2060)"><P d="M-40,0C-70,-260 -50,-420 0,-430C50,-420 70,-260 40,0Z" f={n ? "#1a2138" : "#55703f"} /><P d="M34,-190C110,-190 120,-250 112,-330" s={n ? "#1a2138" : "#55703f"} w={50} /></g><Tuft x={1130} y={2080} n={13} h={190} w={150} c={n ? "#141930" : "#7d7a40"} seed={4} /></Layer>
    <Drift n={tod === "day" ? 30 : 22} c={n ? "#c8d4ff" : "#fff0c8"} size={3} o={0.4} />
  </>);
};

/** Inside: front door in the middle, window, table, saints on the wall. light: how much the lamp is on. sky: what the window shows. */
export const Room: React.FC<{ f: number; sky?: string; day?: number; door?: number; rope?: React.ReactNode; back?: React.ReactNode; children?: React.ReactNode; lamp?: boolean; scratch?: number; shadow?: React.ReactNode }> = ({ f, sky = "#1a2350", day = 0, rope, back, children, lamp = true, scratch = 0, shadow }) => (<>
  <Layer d={0.92}>
    <path d="M-700,-500H1800V1420H-700Z" fill="#6f7f78" /><path d="M-700,980H1800V1420H-700Z" fill="#4f6660" />{Array.from({ length: 30 }, (_, i) => <P key={i} d={`M${-680 + i * 84},980V1420`} s="#3f544f" w={6} />)}<P d="M-700,972H1800" s="#8a6a4c" w={24} />{Array.from({ length: 60 }, (_, i) => <path key={i} d={`M${-640 + (i % 15) * 160 + (Math.floor(i / 15) % 2) * 80},${330 + Math.floor(i / 15) * 170}q14,-26 28,0q-14,26 -28,0`} fill="#5f6f69" />)}
    {/* door */}
    <P d="M390,560H700V1420H390Z" f="#8a6a4c" w={8} /><P d="M418,590H672V1420H418Z" f="#4f7672" w={7} /><P d="M446,624H644V930H446ZM446,1010H644V1370H446Z" f="#456964" s="#2f4d49" w={6} /><circle cx={642} cy={1010} r={17} fill="#dcae4c" stroke={THEME.ink} strokeWidth={6} />
    {scratch > 0 && [0, 1, 2].map((i) => <path key={i} d={`M${480 + i * 44},${650 + i * 10}Q${500 + i * 44},${800} ${470 + i * 44 + scratch * 26},${660 + scratch * 270}`} stroke="#c9dcd4" strokeWidth={9} fill="none" strokeLinecap="round" />)}
    <path d="M424,1412H666V1424H424Z" fill={day > 0.4 ? "#ffd9a0" : "#8fa6e6"} opacity={0.8} />{shadow}{rope}
    {/* window */}
    <P d="M820,600H1090V920H820Z" f={sky} w={8} />{back}<P d="M820,600H1090V920H820ZM955,600V920M820,760H1090" s="#8a6a4c" w={20} /><P d="M808,588H1102V932H808Z" w={5} />
    {[-1, 1].map((q) => <P key={q} d={`M${955 + q * 190},572H${955 + q * 60}C${955 + q * 74},720 ${955 + q * 150},770 ${955 + q * 118},990H${955 + q * 200}Z`} f="#c25a44" />)}<P d="M770,570H1140" s="#6b4a34" w={14} />
    {/* wall things */}
    <P d="M150,560h120v160h-120Z" f="#c9a14c" /><P d="M166,576h88v128h-88Z" f="#3b5a86" w={4} /><P d="M210,596c-22,0 -26,34 -14,44l-16,56h60l-16,-56c12,-10 8,-44 -14,-44Z" f="#e6c79a" w={4} /><P d="M10,640V790M-40,684H60" s="#5b3f2c" w={20} />
    <P d="M100,800H320V822H100Z" f="#7a5a3e" w={5} />{[130, 190, 270].map((x, i) => <g key={x}><P d={`M${x - 14},800v${-46 - i * 8}h28v${46 + i * 8}Z`} f={["#c0483a", "#e6dcc0", "#d9a13b"][i]} w={4} />{!day && <><path d={`M${x},${752 - i * 8}q-9,-16 0,-32q9,16 0,32`} fill="#ffd98a" /><Light x={x} y={736 - i * 8} r={80} o={0.6} flicker={1} /></>}</g>)}
  </Layer>
  <Layer d={1}><path d="M-900,1420H2000V3000H-900Z" fill="#8c5f42" />{Array.from({ length: 9 }, (_, i) => <P key={i} d={`M-900,${1420 + i * i * 9 + i * 34}H2000`} s="#6d4731" w={6} />)}{Array.from({ length: 22 }, (_, i) => <P key={i} d={`M${540 + (i - 11) * 120},1420L${540 + (i - 11) * 230},2300`} s="#6d4731" w={4} />)}
    <ellipse cx={520} cy={1590} rx={430} ry={92} fill="#a8433a" stroke={THEME.ink} strokeWidth={6} /><ellipse cx={520} cy={1590} rx={350} ry={68} fill="none" stroke="#e0b765" strokeWidth={11} /><ellipse cx={520} cy={1590} rx={240} ry={42} fill="none" stroke="#3f7568" strokeWidth={11} />
    {children}</Layer>
  <Layer d={1}><Tint c={day ? "#ffcf9a" : "#2a3166"} o={day ? 0.25 * day : lamp ? 0.42 : 0.72} />{lamp && !day && <Light x={250} y={1080} r={720} o={0.65} flicker={0.3} />}{day > 0 && <path d="M830,610L1080,610L820,1800H260Z" fill="#ffe0a4" opacity={0.26 * day} />}</Layer>
  <Drift n={20} c="#ffe9c0" size={3} o={0.35} vy={-0.15} vx={0.2} />
</>);
export const TableLamp: React.FC<{ x: number; y: number }> = ({ x, y }) => <g transform={`translate(${x},${y})`}><P d="M-210,0H210V24H-210Z" f="#8a5f3e" /><P d="M-180,24L-196,250M180,24L196,250" s="#6b472e" w={18} /><P d="M-20,0q-24,-50 0,-80h40q24,30 0,80Z" f="#4f86a0" /><P d="M-60,-84L-34,-180H34L60,-84Z" f="#ffdc94" /><P d="M100,0a34,16 0 0 0 68,0Z" f="#e6dcc0" /></g>;

/** Close on the porch boards and door from outside. */
export const Porch: React.FC<{ tod: Tod; f: number; children?: React.ReactNode; over?: React.ReactNode; open?: number; inside?: React.ReactNode }> = ({ tod, f, children, over, open = 0, inside }) => { const n = tod === "night"; return (<>
  <Layer d={0.1}><Sky id={"p" + tod} stops={SKY[tod]} />{n && <Stars n={60} />}</Layer>
  <Layer d={0.35}><path d="M-700,1130Q200,1060 1700,1120V1600H-700Z" fill={n ? "#262c55" : tod === "day" ? "#c99e6a" : "#c98a6c"} />{Array.from({ length: 16 }, (_, i) => <Tuft key={i} x={-300 + i * 110} y={1150} n={5} h={34} w={28} c={n ? "#1b2042" : "#8a8a4c"} seed={i} />)}</Layer>
  <Layer d={1}><P d="M420,-300H1900V1420H420Z" f="#8b6c54" />{Array.from({ length: 22 }, (_, i) => <P key={i} d={`M422,${-240 + i * 78}H1900`} s="#6d5240" w={6} />)}
    <P d="M640,520H960V1420H640Z" f="#a98a6c" w={8} /><P d="M670,552H930V1420H670Z" f="#0a0812" w={7} />{inside}<g transform={`translate(670,0) scale(${1 - open * 0.86},1) translate(-670,0) skewY(${open * -3})`}><P d="M670,552H930V1420H670Z" f="#5a7f7c" w={7} /><P d="M700,590H900V900H700ZM700,980H900V1370H700Z" f="#4d716d" s="#365552" w={6} /><circle cx={900} cy={960} r={16} fill="#dcae4c" stroke={THEME.ink} strokeWidth={6} /></g>
    <P d="M150,-300H214V1470H150Z" f="#a98a6c" /><P d="M-900,1420H1900V1760H-900Z" f="#a07d5a" />{Array.from({ length: 24 }, (_, i) => <P key={i} d={`M${540 + (i - 12) * 118},1420L${540 + (i - 12) * 160},1760`} s="#77593e" w={6} />)}<P d="M-900,1760H1900V1840H-900Z" f="#7a5a3f" /><path d="M-900,1840H1900V3000H-900Z" fill={G[tod][0]} />
    {children}</Layer>
  <Layer d={1}>{n ? <Tint c="#33407e" o={0.55} /> : <Tint c={tod === "day" ? "#ffd48a" : "#ff9c66"} o={0.16} mode="overlay" />}</Layer>{over}
  <Drift n={18} c={n ? "#c8d4ff" : "#fff0c8"} size={3} o={0.4} />
</>); };

/** The only store for miles. */
export const Store: React.FC<{ children?: React.ReactNode; front?: React.ReactNode }> = ({ children, front }) => { const C = ["#c0483a", "#d9a13b", "#3f7568", "#e6dcc0", "#4f6f95", "#8a4f6b"]; return (<>
  <Layer d={0.85}><path d="M-600,-400H1700V1500H-600Z" fill="#c9a978" />{Array.from({ length: 20 }, (_, i) => <P key={i} d={`M${-560 + i * 116},-400V1500`} s="#b39262" w={7} />)}
    {[480, 690, 900].map((y, r) => <g key={y}>{Array.from({ length: 17 }, (_, i) => { const x = -190 + i * 88, h = 74 + rnd(i + r * 20) * 60, c = C[Math.floor(rnd(i * 3 + r * 7) * 6)]; return rnd(i + r * 40) > 0.6 ? <g key={i}><P d={`M${x},${y}v${-h}q26,-22 52,0v${h}Z`} f={c} w={5} /><path d={`M${x + 6},${y - h * 0.62}h40v${h * 0.32}h-40Z`} fill="#f3ead2" /></g> : <g key={i}><P d={`M${x},${y}v${-h}h56v${h}Z`} f={c} w={5} /><P d={`M${x + 10},${y - h * 0.5}h36`} s="#f3ead2" w={9} /></g>; })}<P d={`M-240,${y}H1360V${y + 24}H-240Z`} f="#8a5f3e" /></g>)}
    <P d="M330,190H760V316H330Z" f="#8a3b34" w={8} /><text x={545} y={276} textAnchor="middle" fontFamily="Studio" fontSize={62} fill="#f3dca8">ABARROTES</text>
    {[210, 880].map((x) => <g key={x}><P d={`M${x},-400V330`} w={7} /><P d={`M${x - 66},390Q${x},270 ${x + 66},390Z`} f="#3f7568" /><ellipse cx={x} cy={392} rx={56} ry={12} fill="#fff0bd" /></g>)}</Layer>
  <Layer d={1}>{children}<P d="M-600,1250H1700V1330H-600Z" f="#a87748" /><P d="M-600,1330H1700V2600H-600Z" f="#7f5636" />{Array.from({ length: 13 }, (_, i) => <P key={i} d={`M${-560 + i * 180},1360h140v420h-140Z`} s="#64422a" w={7} />)}
    <g transform="translate(860,1250)"><P d="M-92,0V-104H92V0Z" f="#4b5563" /><P d="M-74,-104L-54,-168H54L74,-104Z" f="#5f6b7a" /><P d="M-38,-152h76v32h-76Z" f="#cfe3c4" w={4} />{[-54, -18, 18, 54].map((x) => <circle key={x} cx={x} cy={-62} r={12} fill="#e6dcc0" stroke={THEME.ink} strokeWidth={4} />)}</g>
    <g transform="translate(150,1250)"><P d="M-50,0V-110Q0,-140 50,-110V0Z" f="#bcd6d2" o={0.92} />{Array.from({ length: 9 }, (_, i) => <circle key={i} cx={-30 + (i % 3) * 30} cy={-18 - Math.floor(i / 3) * 28} r={13} fill={C[i % 5]} />)}<P d="M-54,-116h108v-20h-108Z" f="#8a3b34" w={5} /></g>{front}</Layer>
  <Layer d={1}><Light x={210} y={420} r={620} o={0.45} /><Light x={880} y={420} r={620} o={0.45} /><Tint c="#7a3a20" o={0.2} /></Layer><Drift n={22} c="#fff0c8" size={3} o={0.4} />
</>); };

export const Bed: React.FC<{ f: number; tree?: React.ReactNode; children?: React.ReactNode }> = ({ f, tree, children }) => (<>
  <Layer d={0.9}><path d="M-600,-400H1700V1500H-600Z" fill="#5d6f8c" />{Array.from({ length: 20 }, (_, i) => <P key={i} d={`M${-560 + i * 120},-400V1500`} s="#52637e" w={26} />)}
    <P d="M470,360H1000V1000H470Z" f="#1b2654" w={8} /><clipPath id="bw"><path d="M470,360H1000V1000H470Z" /></clipPath><g clipPath="url(#bw)"><g transform="translate(470,0)"><Stars n={60} /></g><Light x={860} y={500} r={260} kind="cold" /><circle cx={860} cy={500} r={56} fill="#eef0dc" /><path d="M400,900Q700,850 1050,890V1040H400Z" fill="#121a3c" />{tree}</g>
    <P d="M470,360H1000V1000H470ZM735,360V1000M470,680H1000" s="#8a6a4c" w={24} /><P d="M456,346H1014V1014H456Z" w={5} />{[-1, 1].map((q) => <P key={q} d={`M${735 + q * 340},320H${735 + q * 150}C${735 + q * 160},560 ${735 + q * 290},700 ${735 + q * 226},1100H${735 + q * 360}Z`} f="#8a4f6b" />)}
    <P d="M110,560h170v130h-170Z" f="#c9a14c" /><P d="M126,576h138v98h-138Z" f="#d98a5a" w={4} /><path d="M128,672l40,-60l30,40l26,-28l38,48Z" fill="#7a4a5c" /></Layer>
  <Layer d={1}><path d="M-900,1480H2000V3000H-900Z" fill="#6d5240" /><P d="M-40,900V1640M-40,960Q-120,930 -160,960V1640" s="#5b3f2c" w={34} /><P d="M-160,1330H980Q1040,1330 1040,1400V1640H-160Z" f="#e6dcc0" /><P d="M-120,1330C-120,1210 140,1200 190,1320Z" f="#f3ecd8" />{children}
    <P d="M190,1330Q420,1240 700,1312T1060,1330V1700H150Q210,1500 190,1330Z" f="#a8433a" />{[[300, 1400], [470, 1390], [640, 1410], [810, 1400], [380, 1540], [550, 1530], [720, 1545], [900, 1540]].map(([x, y], i) => <P key={i} d={`M${x - 46},${y}l46,-40l46,40l-46,40Z`} f={["#e0b765", "#3f7568"][i % 2]} w={4} />)}<P d="M1040,1100V1660" s="#5b3f2c" w={34} /></Layer>
  <Layer d={1}><Tint c="#26306a" o={0.6} /><path d="M480,370H990L760,1800H60Z" fill="#a9c0ff" opacity={0.13} /></Layer><Drift n={16} c="#c8d4ff" size={3} o={0.4} />
</>);
export type { Ctx, Pt };
export { mix };
