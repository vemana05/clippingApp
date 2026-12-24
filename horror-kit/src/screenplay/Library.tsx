import React from 'react';
import {useCurrentFrame} from 'remotion';
import {C, H, LINE, W} from '../style/palette';
import {Boil, rand} from '../fx/Fx';
import {MantelClock} from './props';

// A large, well-furnished library in the morning: fireplace on the left, bookshelves in the middle,
// a tall window on the right, a round table in the center of the room.
// Real scale: a person standing at the back wall (y = LIB.floorY) is ~420 px tall (depth() = 0.52).
export const LIB = {
	floorY: 1150,
	fire: {x0: 60, x1: 400, mantelY: 860, open: [140, 320, 975] as [number, number, number]},
	shelves: {x0: 430, x1: 730, y0: 420},
	window: {x0: 770, x1: 1030, y0: 560, y1: 960},
	table: {x: 540, y: 1370, rx: 190, top: 1150},
};

// Scale of a standing person whose feet are at floor height y.
export const depth = (y: number) => 0.52 + ((y - LIB.floorY) / (H - LIB.floorY)) * 0.5;

const ink = {stroke: C.ink, strokeWidth: LINE.mid, strokeLinejoin: 'round' as const, strokeLinecap: 'round' as const};
const back = {...ink, strokeWidth: LINE.back};

const SPINES = ['#6e2a24', '#2f4a3a', '#5a4630', '#2c3550', '#7a5a2e', '#4a2a3a', '#3b3b2c', '#8a6a3a'];

const Books: React.FC<{x0: number; x1: number; y: number; h: number; seed: number}> = ({x0, x1, y, h, seed}) => {
	const out: React.ReactNode[] = [];
	let x = x0 + 4;
	let i = 0;
	while (x < x1 - 14) {
		const w = 14 + Math.floor(rand(seed, i) * 16);
		const bh = h * (0.72 + rand(seed, i, 2) * 0.24);
		const gap = rand(seed, i, 3) < 0.06;
		if (!gap && x + w < x1 - 2) {
			const col = SPINES[Math.floor(rand(seed, i, 4) * SPINES.length)];
			out.push(
				<g key={i}>
					<rect x={x} y={y - bh} width={w} height={bh} fill={col} stroke={C.ink} strokeWidth={3} />
					<path d={`M${x + 3} ${y - bh + 12} L${x + w - 3} ${y - bh + 12} M${x + 3} ${y - 14} L${x + w - 3} ${y - 14}`} stroke="#c9a54a" strokeWidth={2} opacity={0.7} />
				</g>,
			);
		}
		x += w + (gap ? 18 : 1);
		i++;
	}
	return <g>{out}</g>;
};

export const Library: React.FC<{
	windowOpen?: number; // 0..1, lower sash raised
	curtain?: number; // 0..1, how hard the curtains blow
	clock?: string;
	fire?: boolean;
	dust?: boolean;
}> = ({windowOpen = 0, curtain = 0, clock = '10:00', fire = false, dust = true}) => {
	const f = useCurrentFrame();
	const {floorY, fire: fp, shelves: sh, window: w} = LIB;
	const sash = (w.y1 - w.y0) / 2;
	const lift = sash * 0.85 * windowOpen;
	const blow = curtain * (0.6 + 0.4 * Math.sin(f / 5));
	// Floor boards converge toward a point above the back wall.
	const boards = Array.from({length: 15}, (_, i) => {
		const t = i / 14;
		return `M${-60 + 1200 * t} ${floorY} L${-900 + 2880 * t} ${H}`;
	}).join(' ');
	return (
		<g>
			<Boil id="boilBack">
				{/* wall, wallpaper stripes, crown molding, wainscot */}
				<rect x={-200} y={-200} width={W + 400} height={floorY + 200} fill="#3c4836" />
				{Array.from({length: 24}, (_, i) => <path key={i} d={`M${-200 + i * 64} 380 L${-200 + i * 64} 980`} stroke="#334030" strokeWidth={18} />)}
				<rect x={-200} y={330} width={W + 400} height={50} fill="#5a4630" {...back} />
				<rect x={-200} y={-200} width={W + 400} height={530} fill="#241d16" />
				<rect x={-200} y={980} width={W + 400} height={floorY - 980} fill="#4d3420" {...back} />
				{Array.from({length: 12}, (_, i) => <rect key={i} x={-180 + i * 130} y={1000} width={104} height={124} fill="none" stroke="#3a2616" strokeWidth={6} />)}

				{/* fireplace with a painting above */}
				<rect x={120} y={540} width={220} height={250} fill="#3a2616" {...ink} />
				<rect x={138} y={558} width={184} height={214} fill="#6d7a72" {...back} />
				<path d="M138 700 Q190 650 240 690 Q280 640 322 680 L322 772 L138 772Z" fill="#4a5a4e" />
				<path d="M190 690 L206 610 L222 690Z M206 612 L206 700" fill="#d9cfb2" stroke={C.ink} strokeWidth={3} />
				<rect x={fp.x0 + 20} y={fp.mantelY + 20} width={fp.x1 - fp.x0 - 40} height={floorY - fp.mantelY - 20} fill="#8a8270" {...ink} />
				<rect x={fp.x0} y={fp.mantelY} width={fp.x1 - fp.x0} height={28} rx={4} fill="#9c9480" {...ink} />
				<path d={`M${fp.open[0]} ${floorY} L${fp.open[0]} ${fp.open[2] + 30} Q${(fp.open[0] + fp.open[1]) / 2} ${fp.open[2] - 30} ${fp.open[1]} ${fp.open[2] + 30} L${fp.open[1]} ${floorY}Z`} fill="#140e0a" {...ink} />
				<path d={`M${fp.open[0] + 20} ${floorY - 30} L${fp.open[1] - 20} ${floorY - 30} M${fp.open[0] + 30} ${floorY - 30} L${fp.open[0] + 30} ${floorY} M${fp.open[1] - 30} ${floorY - 30} L${fp.open[1] - 30} ${floorY}`} stroke="#3a3632" strokeWidth={8} />
				<path d={`M${fp.open[0] + 40} ${floorY - 40} L${fp.open[1] - 50} ${floorY - 56} L${fp.open[1] - 40} ${floorY - 36} L${fp.open[0] + 50} ${floorY - 22}Z`} fill="#3a2616" stroke={C.ink} strokeWidth={4} />
				{fire ? <ellipse cx={(fp.open[0] + fp.open[1]) / 2} cy={floorY - 50} rx={60} ry={34 + 6 * Math.sin(f / 3)} fill="#e07a2a" opacity={0.7} /> : null}
				{/* candlesticks on the mantel */}
				{[fp.x0 + 30, fp.x1 - 30].map((x) => (
					<g key={x}>
						<path d={`M${x - 14} ${fp.mantelY} L${x + 14} ${fp.mantelY} L${x + 5} ${fp.mantelY - 14} L${x + 4} ${fp.mantelY - 70} L${x - 4} ${fp.mantelY - 70} L${x - 5} ${fp.mantelY - 14}Z`} fill="#b08a3a" stroke={C.ink} strokeWidth={4} />
						<rect x={x - 5} y={fp.mantelY - 108} width={10} height={40} fill="#e8e0c8" stroke={C.ink} strokeWidth={3} />
					</g>
				))}

				{/* bookshelves, floor to ceiling */}
				<rect x={sh.x0} y={sh.y0} width={sh.x1 - sh.x0} height={floorY - sh.y0} fill="#2a1c12" {...ink} />
				{Array.from({length: 6}, (_, r) => {
					const y = sh.y0 + 40 + ((floorY - sh.y0 - 60) * (r + 1)) / 6;
					const hh = (floorY - sh.y0 - 60) / 6 - 10;
					return (
						<g key={r}>
							<Books x0={sh.x0 + 16} x1={sh.x1 - 16} y={y} h={hh} seed={r + 3} />
							<rect x={sh.x0 + 8} y={y} width={sh.x1 - sh.x0 - 16} height={12} fill="#5a3a22" stroke={C.ink} strokeWidth={4} />
						</g>
					);
				})}
				<rect x={sh.x0 - 10} y={sh.y0 - 20} width={sh.x1 - sh.x0 + 20} height={40} fill="#5a3a22" {...ink} />

				{/* window: morning outside, sashes, curtains */}
				<rect x={w.x0} y={w.y0} width={w.x1 - w.x0} height={w.y1 - w.y0} fill="#c4d2cc" />
				<path d={`M${w.x0} ${w.y1 - 70} Q${w.x0 + 80} ${w.y1 - 150} ${w.x0 + 160} ${w.y1 - 110} Q${w.x0 + 220} ${w.y1 - 170} ${w.x1} ${w.y1 - 120} L${w.x1} ${w.y1} L${w.x0} ${w.y1}Z`} fill="#7f9a7a" />
				<path d={`M${w.x0 + 60} ${w.y1} L${w.x0 + 66} ${w.y0 + 120} M${w.x0 + 64} ${w.y0 + 200} L${w.x0 + 20} ${w.y0 + 130} M${w.x0 + 65} ${w.y0 + 170} L${w.x0 + 120} ${w.y0 + 90}`} stroke="#4a4a3a" strokeWidth={10} strokeLinecap="round" />
				<circle cx={w.x0 + 70} cy={w.y0 + 110} r={70} fill="#6f8a66" opacity={0.85} />
				{/* upper sash (fixed) */}
				<rect x={w.x0} y={w.y0} width={w.x1 - w.x0} height={sash} fill="none" stroke="#e6dfcc" strokeWidth={16} />
				<path d={`M${(w.x0 + w.x1) / 2} ${w.y0} L${(w.x0 + w.x1) / 2} ${w.y0 + sash}`} stroke="#e6dfcc" strokeWidth={10} />
				{/* lower sash slides up in front of the upper one */}
				<g transform={`translate(0 ${-lift})`}>
					<rect x={w.x0} y={w.y0 + sash} width={w.x1 - w.x0} height={sash} fill="#c4d2cc" fillOpacity={0.12} stroke="#efe8d6" strokeWidth={16} />
					<path d={`M${(w.x0 + w.x1) / 2} ${w.y0 + sash} L${(w.x0 + w.x1) / 2} ${w.y1}`} stroke="#efe8d6" strokeWidth={10} />
				</g>
				<rect x={w.x0 - 14} y={w.y0 - 14} width={w.x1 - w.x0 + 28} height={w.y1 - w.y0 + 28} fill="none" stroke="#5a3a22" strokeWidth={20} />
				<rect x={w.x0 - 30} y={w.y1 + 4} width={w.x1 - w.x0 + 60} height={22} fill="#6b4a2b" {...ink} />
				{/* curtains, tied back; they blow inward when the window is open */}
				<path d={`M${w.x0 - 70} ${w.y0 - 60} L${w.x0 + 10} ${w.y0 - 60} Q${w.x0 - 10 + 60 * blow} ${w.y0 + 200} ${w.x0 - 20 + 90 * blow} ${w.y0 + 300} Q${w.x0 - 10} ${w.y1 + 60} ${w.x0 - 40 - 30 * blow} ${floorY - 20} L${w.x0 - 90} ${floorY - 20}Z`} fill="#6e2622" {...ink} />
				<path d={`M${w.x1 + 70} ${w.y0 - 60} L${w.x1 - 10} ${w.y0 - 60} Q${w.x1 + 10 - 60 * blow} ${w.y0 + 200} ${w.x1 + 20 - 90 * blow} ${w.y0 + 300} Q${w.x1 + 10} ${w.y1 + 60} ${w.x1 + 40 - 40 * blow} ${floorY - 20} L${w.x1 + 90} ${floorY - 20}Z`} fill="#6e2622" {...ink} />
				<path d={`M${w.x0 - 40} ${w.y0 - 20} L${w.x0 - 46} ${floorY - 30} M${w.x1 + 40} ${w.y0 - 20} L${w.x1 + 46} ${floorY - 30}`} stroke="#521b18" strokeWidth={12} />
				<rect x={w.x0 - 100} y={w.y0 - 80} width={w.x1 - w.x0 + 200} height={30} rx={8} fill="#8a2c26" {...ink} />

				{/* the floor and a big rug */}
				<rect x={-200} y={floorY} width={W + 400} height={H - floorY + 200} fill="#5e3e24" />
				<path d={boards} stroke="#4a301b" strokeWidth={5} fill="none" />
				<path d={`M150 1250 L930 1250 L1180 1820 L-100 1820Z`} fill="#6a2a26" {...ink} />
				<path d={`M190 1272 L890 1272 L1110 1790 L-30 1790Z`} fill="none" stroke="#c9a46a" strokeWidth={8} />
				<path d={`M240 1300 L840 1300 L1020 1750 L60 1750Z`} fill="none" stroke="#3e1a18" strokeWidth={14} />
				<path d={`M540 1360 L700 1520 L540 1680 L380 1520Z`} fill="#8a4a2e" stroke="#c9a46a" strokeWidth={6} />
				<path d={`M540 1430 L630 1520 L540 1610 L450 1520Z`} fill="#2c3550" stroke={C.ink} strokeWidth={4} />
			</Boil>
			{/* sunlight through the window onto the floor, with dust */}
			<path d={`M${w.x0} ${w.y0 + 20} L${w.x1} ${w.y0 + 20} L${w.x1 - 200} ${H} L${w.x0 - 600} ${H}Z`} fill="#f3e2b0" opacity={0.09} style={{mixBlendMode: 'screen'}} />
			{dust
				? Array.from({length: 26}, (_, i) => {
						const t = ((f * (0.6 + rand(i, 1) * 0.6)) / 300 + rand(i, 2)) % 1;
						const x = w.x0 - 300 * t - 200 * rand(i, 3) + 220;
						const y = w.y0 + 80 + t * 900 + 40 * Math.sin(f / 40 + i);
						return <circle key={i} cx={x} cy={y} r={2 + rand(i, 4) * 2.5} fill="#fff2cc" opacity={0.35 * Math.sin(t * Math.PI)} />;
					})
				: null}
			<Boil id="boilBack">
				<MantelClock x={(fp.x0 + fp.x1) / 2} y={fp.mantelY} s={0.62} time={clock} swing={Math.sin(f / 9)} />
			</Boil>
		</g>
	);
};

// The round pedestal table in the center of the room. Stacks are drawn on its top.
export const Table: React.FC<{children?: React.ReactNode}> = ({children}) => {
	const {x, y, rx, top} = LIB.table;
	return (
		<g>
			<Boil id="boilBack">
				<ellipse cx={x} cy={y + 4} rx={rx * 0.7} ry={22} fill="#000" opacity={0.3} />
				<path d={`M${x - 26} ${top + 30} L${x - 20} ${y - 40} L${x + 20} ${y - 40} L${x + 26} ${top + 30}Z`} fill="#4d3420" {...ink} />
				<path d={`M${x - 20} ${y - 40} Q${x - 90} ${y - 20} ${x - 110} ${y} M${x + 20} ${y - 40} Q${x + 90} ${y - 20} ${x + 110} ${y} M${x} ${y - 40} L${x} ${y}`} fill="none" stroke={C.ink} strokeWidth={22} strokeLinecap="round" />
				<path d={`M${x - 20} ${y - 40} Q${x - 90} ${y - 20} ${x - 110} ${y} M${x + 20} ${y - 40} Q${x + 90} ${y - 20} ${x + 110} ${y} M${x} ${y - 40} L${x} ${y}`} fill="none" stroke="#4d3420" strokeWidth={12} strokeLinecap="round" />
				<ellipse cx={x} cy={top + 14} rx={rx} ry={44} fill="#3e2816" {...ink} />
				<ellipse cx={x} cy={top} rx={rx} ry={44} fill="#6b4a2b" {...ink} />
				<ellipse cx={x - 30} cy={top - 8} rx={rx * 0.55} ry={16} fill="#8a6440" opacity={0.5} />
			</Boil>
			{children}
		</g>
	);
};
