import React from 'react';
import {C, H, LINE, W} from '../style/palette';
import {Boil} from '../fx/Fx';

// Kitchen: cabinets, counter, stove, fridge, window over the sink, checker floor, pendant lamp.
// `inRoom` is drawn standing on the floor, in front of the counter.
export const KITCHEN = {floorY: 1180, lamp: [540, 330] as [number, number]};
const ink = {stroke: C.ink, strokeWidth: LINE.mid, strokeLinejoin: 'round' as const};

export const Kitchen: React.FC<{lighting?: 'night' | 'day'; inRoom?: React.ReactNode}> = ({lighting = 'day', inRoom}) => {
	const night = lighting === 'night';
	const f = KITCHEN.floorY;
	const tiles: React.ReactNode[] = [];
	for (let r = 0; r < 7; r++) {
		const y0 = f + ((H - f) * (r / 7) ** 1.35);
		const y1 = f + ((H - f) * ((r + 1) / 7) ** 1.35);
		const k0 = 0.55 + 0.45 * (r / 7);
		const k1 = 0.55 + 0.45 * ((r + 1) / 7);
		for (let c = -6; c < 6; c++) {
			if ((r + c) % 2) continue;
			const x = (k: number, cc: number) => 540 + cc * 150 * k * 1.5;
			tiles.push(<path key={`${r}${c}`} d={`M${x(k0, c)} ${y0} L${x(k0, c + 1)} ${y0} L${x(k1, c + 1)} ${y1} L${x(k1, c)} ${y1}Z`} fill="#2a2620" />);
		}
	}
	return (
		<g>
			<Boil id="boilBack">
				<rect width={W} height={f} fill={night ? '#4a4934' : '#77734f'} />
				<rect y={0} width={W} height={180} fill={C.shadow} />
				{/* window with daylight or night */}
				<rect x={400} y={430} width={280} height={260} fill={night ? C.nightDeep : '#b4c7c4'} {...ink} />
				<path d="M540 430 L540 690 M400 560 L680 560" stroke={C.woodDark} strokeWidth={12} />
				<rect x={385} y={415} width={310} height={290} fill="none" stroke={C.woodDark} strokeWidth={18} />
				{/* upper cabinets */}
				{[60, 210, 740, 890].map((x) => (
					<g key={x}>
						<rect x={x} y={230} width={140} height={300} fill="#8a7a55" {...ink} />
						<rect x={x + 18} y={250} width={104} height={260} fill="none" stroke="#6a5c3e" strokeWidth={6} />
						<circle cx={x + (x < 540 ? 118 : 22)} cy={500} r={6} fill={C.ink} />
					</g>
				))}
				{/* backsplash, counter, lower cabinets */}
				<rect x={0} y={760} width={W} height={150} fill="#bfc1b0" {...ink} />
				{Array.from({length: 18}, (_, i) => <path key={i} d={`M${i * 60} 760 L${i * 60} 910`} stroke="#9a9c8c" strokeWidth={3} />)}
				<rect x={-10} y={900} width={W + 20} height={34} fill="#d4cfbd" {...ink} />
				<rect x={0} y={934} width={W} height={f - 934} fill="#7d6f4e" {...ink} />
				{[0, 180, 360, 720, 900].map((x) => <rect key={x} x={x + 14} y={956} width={152} height={f - 980} fill="none" stroke="#5f5439" strokeWidth={6} />)}
				{/* stove */}
				<rect x={540} y={880} width={180} height={f - 880} fill="#d9d6c8" {...ink} />
				<rect x={560} y={980} width={140} height={150} fill="#2a2a2e" {...ink} />
				{/* floor */}
				<rect x={0} y={f} width={W} height={H - f} fill="#8c8670" {...ink} />
				{tiles}
				{/* pendant lamp */}
				<path d="M540 0 L540 300" stroke={C.ink} strokeWidth={5} />
				<path d="M440 360 Q540 260 640 360Z" fill="#3c4a3a" {...ink} />
				<ellipse cx={540} cy={360} rx={100} ry={14} fill={C.light} {...ink} strokeWidth={4} />
			</Boil>
			<g>{inRoom}</g>
		</g>
	);
};
