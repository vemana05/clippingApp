import React from 'react';
import {C, H, LINE, W} from '../style/palette';
import {Boil} from '../fx/Fx';

// One-point-perspective hallway looking toward a door at the end. Lighting: 'night' or 'day'.
// The door can stand open (0..1) and something can be placed in the doorway via `inDoor`.
export const HALL = {
	vx: 540,
	back: {x0: 330, x1: 750, y0: 560, y1: 1130},
	door: {x0: 430, x1: 650, y0: 700, y1: 1130},
};

const ink = {stroke: C.ink, strokeWidth: LINE.mid, strokeLinejoin: 'round' as const};

export const Hallway: React.FC<{
	lighting?: 'night' | 'day';
	doorOpen?: number;
	inDoor?: React.ReactNode;
	wall?: string;
}> = ({lighting = 'night', doorOpen = 1, inDoor, wall = C.wall}) => {
	const {back: b, door: d} = HALL;
	const night = lighting === 'night';
	const wallLit = night ? wall : '#7a7652';
	const wallSide = night ? C.wallDark : '#66623f';
	const beyond = night ? C.nightDeep : '#3a3d2c';
	// Floor boards converge on the vanishing point.
	const boards = Array.from({length: 13}, (_, i) => {
		const t = i / 12;
		const xb = b.x0 + (b.x1 - b.x0) * t;
		const xf = -260 + (W + 520) * t;
		return `M${xb} ${b.y1} L${xf} ${H}`;
	}).join(' ');
	const runner = (k: number) => {
		// rug runner edges at depth k (0 = back wall, 1 = front edge)
		const y = b.y1 + (H - b.y1) * k;
		const half = 70 + 300 * k;
		return [540 - half, 540 + half, y] as const;
	};
	const [rx0, rx1] = runner(0.02);
	const [fx0, fx1] = runner(1);
	const diamonds = [0.18, 0.42, 0.75].map((k) => {
		const [a, z, y] = runner(k);
		const w = (z - a) * 0.22;
		const h = w * 0.55;
		const dia = (k2: number) => `M540 ${y - h * k2} L${540 + w * k2} ${y} L540 ${y + h * k2} L${540 - w * k2} ${y}Z`;
		return {d: dia(1), inner: dia(0.45)};
	});
	const doorGap = (d.x1 - d.x0) * doorOpen;
	return (
		<g>
			<Boil id="boilBack">
				{/* ceiling */}
				<path d={`M0 0 L${W} 0 L${b.x1} ${b.y0} L${b.x0} ${b.y0}Z`} fill={C.shadow} {...ink} />
				{/* side walls with wainscot */}
				<path d={`M0 0 L${b.x0} ${b.y0} L${b.x0} ${b.y1} L0 ${H - 300}Z`} fill={wallSide} {...ink} />
				<path d={`M${W} 0 L${b.x1} ${b.y0} L${b.x1} ${b.y1} L${W} ${H - 300}Z`} fill={wallSide} {...ink} />
				<path d={`M0 ${H - 740} L${b.x0} ${b.y1 - 190} L${b.x0} ${b.y1} L0 ${H - 300}Z`} fill={C.woodDark} {...ink} />
				<path d={`M${W} ${H - 740} L${b.x1} ${b.y1 - 190} L${b.x1} ${b.y1} L${W} ${H - 300}Z`} fill={C.woodDark} {...ink} />
				{[0.25, 0.55, 0.8].map((t, i) => (
					<g key={i}>
						<path d={`M${b.x0 * t} ${H - 740 + (b.y1 - 190 - (H - 740)) * t + 30} L${b.x0 * t} ${H - 300 + (b.y1 - (H - 300)) * t - 20}`} {...ink} fill="none" />
						<path d={`M${W - (W - b.x1) * t} ${H - 740 + (b.y1 - 190 - (H - 740)) * t + 30} L${W - (W - b.x1) * t} ${H - 300 + (b.y1 - (H - 300)) * t - 20}`} {...ink} fill="none" />
					</g>
				))}
				{/* back wall */}
				<rect x={b.x0} y={b.y0} width={b.x1 - b.x0} height={b.y1 - b.y0} fill={wallLit} {...ink} />
				<rect x={b.x0} y={b.y1 - 120} width={b.x1 - b.x0} height={120} fill={C.wood} {...ink} />
				{/* floor */}
				<path d={`M${b.x0} ${b.y1} L${b.x1} ${b.y1} L${W + 260} ${H} L-260 ${H}Z`} fill={C.wood} {...ink} />
				<path d={boards} stroke={C.woodDark} strokeWidth={4} fill="none" />
				{/* runner rug */}
				<path d={`M${rx0} ${b.y1 + 8} L${rx1} ${b.y1 + 8} L${fx1} ${H} L${fx0} ${H}Z`} fill={C.rug} {...ink} />
				<path d={`M${rx0 + 14} ${b.y1 + 16} L${rx1 - 14} ${b.y1 + 16} L${fx1 - 60} ${H} L${fx0 + 60} ${H}Z`} fill="none" stroke={C.rugDark} strokeWidth={10} />
				<path d={`M${rx0 + 30} ${b.y1 + 24} L${rx1 - 30} ${b.y1 + 24} L${fx1 - 110} ${H} L${fx0 + 110} ${H}Z`} fill="none" stroke="#b89a6a" strokeWidth={6} opacity={0.7} />
				{diamonds.map((p, i) => (
					<g key={i}>
						<path d={p.d} fill="#a8875a" {...ink} />
						<path d={p.inner} fill="#2b3550" stroke={C.ink} strokeWidth={4} />
					</g>
				))}
				{/* doorway: dark beyond, frame, door leaf swung inward */}
				<rect x={d.x0} y={d.y0} width={d.x1 - d.x0} height={d.y1 - d.y0} fill={beyond} />
			</Boil>
			<g>{inDoor}</g>
			<Boil id="boilBack">
				<path d={`M${d.x0 + doorGap} ${d.y0} L${d.x1} ${d.y0} L${d.x1} ${d.y1} L${d.x0 + doorGap} ${d.y1}Z`} fill={C.wood} {...ink} />
				<path d={`M${d.x0} ${d.y0} L${d.x0} ${d.y1}`} stroke={C.woodDark} strokeWidth={10} />
				<path d={`M${d.x0 - 22} ${d.y1} L${d.x0 - 22} ${d.y0 - 22} L${d.x1 + 22} ${d.y0 - 22} L${d.x1 + 22} ${d.y1}`} fill="none" stroke={C.ink} strokeWidth={30} />
				<path d={`M${d.x0 - 22} ${d.y1} L${d.x0 - 22} ${d.y0 - 22} L${d.x1 + 22} ${d.y0 - 22} L${d.x1 + 22} ${d.y1}`} fill="none" stroke={C.woodDark} strokeWidth={20} />
				{/* framed picture on the left wall, wall sconce on the right */}
				<path d="M120 700 L250 740 L250 900 L120 880Z" fill="#3f3a2a" {...ink} strokeWidth={6} />
				<path d="M140 730 L230 756 L230 870 L140 856Z" fill="#6d6a55" {...ink} />
				<path d="M150 862 Q152 820 172 812 Q160 796 166 780 Q178 760 196 772 Q208 786 198 808 Q220 816 224 868Z" fill="#3c3a2c" opacity={0.85} />
				<path d="M860 760 L900 748 L900 830 L860 836Z" fill={C.woodDark} {...ink} strokeWidth={6} />
				<path d="M845 700 L915 690 L905 750 L855 756Z" fill={C.light} {...ink} strokeWidth={6} />
			</Boil>
		</g>
	);
};
