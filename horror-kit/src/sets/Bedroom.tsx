import React from 'react';
import {C, H, LINE, W} from '../style/palette';
import {Boil} from '../fx/Fx';

// The kid's bedroom seen from the bed (first person). Door on the left wall, window on the right,
// the protector's armchair in the right foreground, nightstand with lamp and clock on the left.
export const ROOM = {
	floorY: 1250,
	door: {x0: 150, x1: 470, y0: 520, y1: 1250, knob: [432, 905] as [number, number]},
	window: {x0: 640, x1: 960, y0: 420, y1: 860},
	chair: {x: 850, seatY: 1400},
	lamp: [120, 1290] as [number, number],
};

const ink = {stroke: C.ink, strokeWidth: LINE.mid, strokeLinejoin: 'round' as const, strokeLinecap: 'round' as const};

export const Bedroom: React.FC<{
	lighting?: 'night' | 'day';
	doorOpen?: number; // 0 shut .. 1 wide open (swings into the room)
	windowOpen?: number; // 0 shut .. 1 lower sash raised
	inDoor?: React.ReactNode; // drawn in the dark doorway, behind the door leaf
	inWindow?: React.ReactNode; // drawn behind the glass
	inChair?: React.ReactNode; // the protector, drawn between chair back and chair front
	chair?: boolean;
	clock?: string;
	knobTurn?: number; // degrees
	wall?: string;
}> = ({lighting = 'night', doorOpen = 0, windowOpen = 0, inDoor, inWindow, inChair, chair = true, clock, knobTurn = 0, wall}) => {
	const night = lighting === 'night';
	const {door: d, window: w, floorY} = ROOM;
	const wallC = wall ?? (night ? '#4b4a36' : '#7b7655');
	const sky = night ? C.nightDeep : '#9fb6bf';
	const gap = (d.x1 - d.x0) * doorOpen;
	const sash = (w.y1 - w.y0) * 0.5 * windowOpen;
	return (
		<g>
			<Boil id="boilBack">
				{/* ceiling, wall, wallpaper stripes, skirting, floor */}
				<rect x={0} y={0} width={W} height={300} fill={C.shadow} />
				<rect x={0} y={280} width={W} height={floorY - 280} fill={wallC} {...ink} />
				{Array.from({length: 14}, (_, i) => (
					<rect key={i} x={20 + i * 80} y={290} width={22} height={floorY - 300} fill="#000" opacity={0.07} />
				))}
				<rect x={0} y={floorY - 50} width={W} height={50} fill={C.woodDark} {...ink} />
				<path d={`M0 ${floorY} L${W} ${floorY} L${W} ${H} L0 ${H}Z`} fill={C.wood} {...ink} />
				{Array.from({length: 9}, (_, i) => (
					<path key={i} d={`M${-200 + i * 180} ${H} L${100 + i * 110} ${floorY}`} stroke={C.woodDark} strokeWidth={4} />
				))}
				{/* rug */}
				<path d="M250 1420 L830 1420 L930 1640 L150 1640Z" fill={C.rug} {...ink} />
				<path d="M290 1440 L790 1440 L870 1620 L210 1620Z" fill="none" stroke="#b89a6a" strokeWidth={6} opacity={0.6} />
				{/* doorway */}
				<rect x={d.x0} y={d.y0} width={d.x1 - d.x0} height={d.y1 - d.y0} fill={night ? '#0b0f16' : '#3a3d2c'} />
			</Boil>
			<g>{inDoor}</g>
			<Boil id="boilBack">
				{/* door leaf: hinged on the left, swings toward us so it narrows and darkens as it opens */}
				<path
					d={`M${d.x0 + gap} ${d.y0 + gap * 0.12} L${d.x1 + gap * 0.25} ${d.y0 - gap * 0.08} L${d.x1 + gap * 0.25} ${d.y1 + gap * 0.08} L${d.x0 + gap} ${d.y1 - gap * 0.02}Z`}
					fill={doorOpen > 0.02 ? C.woodDark : C.wood}
					{...ink}
					transform={doorOpen > 0.02 ? `translate(${-gap} 0)` : undefined}
				/>
				{doorOpen <= 0.02 ? (
					<g>
						<rect x={d.x0 + 40} y={d.y0 + 50} width={d.x1 - d.x0 - 80} height={230} fill="none" stroke={C.woodDark} strokeWidth={8} />
						<rect x={d.x0 + 40} y={d.y0 + 340} width={d.x1 - d.x0 - 80} height={320} fill="none" stroke={C.woodDark} strokeWidth={8} />
						<g transform={`rotate(${knobTurn} ${d.knob[0]} ${d.knob[1]})`}>
							<circle cx={d.knob[0]} cy={d.knob[1]} r={20} fill="#b08a3e" {...ink} strokeWidth={5} />
							<rect x={d.knob[0] - 3} y={d.knob[1] - 14} width={6} height={28} fill="#6e5424" />
						</g>
					</g>
				) : null}
				<path d={`M${d.x0 - 20} ${d.y1} L${d.x0 - 20} ${d.y0 - 20} L${d.x1 + 20} ${d.y0 - 20} L${d.x1 + 20} ${d.y1}`} fill="none" stroke={C.ink} strokeWidth={30} />
				<path d={`M${d.x0 - 20} ${d.y1} L${d.x0 - 20} ${d.y0 - 20} L${d.x1 + 20} ${d.y0 - 20} L${d.x1 + 20} ${d.y1}`} fill="none" stroke={C.woodDark} strokeWidth={19} />
				{/* window: sky, whatever is outside, glass, sashes, curtains */}
				<rect x={w.x0} y={w.y0} width={w.x1 - w.x0} height={w.y1 - w.y0} fill={sky} />
				{night ? <circle cx={w.x1 - 70} cy={w.y0 + 80} r={34} fill="#d8dccb" opacity={0.75} /> : null}
				{night ? <path d={`M${w.x0} ${w.y1 - 70} Q${w.x0 + 90} ${w.y1 - 140} ${w.x0 + 170} ${w.y1 - 90} T${w.x1} ${w.y1 - 110} L${w.x1} ${w.y1} L${w.x0} ${w.y1}Z`} fill="#0a0e12" /> : null}
			</Boil>
			<g>{inWindow}</g>
			<Boil id="boilBack">
				<rect x={w.x0} y={w.y0} width={w.x1 - w.x0} height={w.y1 - w.y0} fill="#9fb3c6" opacity={0.08} />
				<path d={`M${w.x0} ${w.y0 + (w.y1 - w.y0) / 2 - sash} L${w.x1} ${w.y0 + (w.y1 - w.y0) / 2 - sash}`} stroke={C.woodDark} strokeWidth={16} />
				<path d={`M${(w.x0 + w.x1) / 2} ${w.y0} L${(w.x0 + w.x1) / 2} ${w.y0 + (w.y1 - w.y0) / 2 - sash}`} stroke={C.woodDark} strokeWidth={10} />
				{windowOpen < 0.05 ? <path d={`M${(w.x0 + w.x1) / 2} ${(w.y0 + w.y1) / 2} L${(w.x0 + w.x1) / 2} ${w.y1}`} stroke={C.woodDark} strokeWidth={10} /> : null}
				{/* latch */}
				<rect x={(w.x0 + w.x1) / 2 - 22} y={(w.y0 + w.y1) / 2 - 14 - sash} width={44} height={14} rx={4} fill="#8a7a4a" {...ink} strokeWidth={4} />
				<rect x={w.x0 - 14} y={w.y0 - 14} width={w.x1 - w.x0 + 28} height={w.y1 - w.y0 + 28} fill="none" stroke={C.woodDark} strokeWidth={22} />
				<rect x={w.x0 - 14} y={w.y0 - 14} width={w.x1 - w.x0 + 28} height={w.y1 - w.y0 + 28} fill="none" stroke={C.ink} strokeWidth={5} />
				<path d={`M${w.x0 - 60} ${w.y0 - 50} Q${w.x0 - 10} ${(w.y0 + w.y1) / 2} ${w.x0 - 50} ${w.y1 + 120} L${w.x0 + 10} ${w.y1 + 120} Q${w.x0 + 40} ${(w.y0 + w.y1) / 2} ${w.x0 + 30} ${w.y0 - 50}Z`} fill="#6b2f2a" {...ink} />
				<path d={`M${w.x1 + 60} ${w.y0 - 50} Q${w.x1 + 10} ${(w.y0 + w.y1) / 2} ${w.x1 + 50} ${w.y1 + 120} L${w.x1 - 10} ${w.y1 + 120} Q${w.x1 - 40} ${(w.y0 + w.y1) / 2} ${w.x1 - 30} ${w.y0 - 50}Z`} fill="#6b2f2a" {...ink} />
				<rect x={w.x0 - 90} y={w.y0 - 66} width={w.x1 - w.x0 + 180} height={16} rx={8} fill={C.woodDark} {...ink} strokeWidth={4} />
				{/* chair back */}
				{chair ? <path d="M700 1090 Q710 1020 860 1010 Q1010 1020 1020 1090 L1030 1420 L690 1420Z" fill="#5a4a3a" {...ink} /> : null}
			</Boil>
			<g>{inChair}</g>
			<Boil id="boil">
				{chair ? (
					<g>
						<path d="M660 1370 L1060 1370 L1070 1700 L650 1700Z" fill="#4e3f31" {...ink} />
						<path d="M630 1250 Q640 1220 690 1222 L700 1520 L640 1520Z" fill="#5f4e3c" {...ink} />
						<path d="M1090 1250 Q1080 1220 1030 1222 L1020 1520 L1080 1520Z" fill="#5f4e3c" {...ink} />
						<path d="M700 1400 L1020 1400" stroke="#3a2f24" strokeWidth={10} />
					</g>
				) : null}
				{/* nightstand, lamp, clock */}
				<path d="M-20 1360 L280 1360 L270 1720 L-20 1720Z" fill={C.woodDark} {...ink} />
				<path d="M-20 1360 L280 1360 L300 1320 L0 1320Z" fill={C.wood} {...ink} />
				<path d="M70 1320 L90 1240 L150 1240 L170 1320Z" fill="#6d6248" {...ink} strokeWidth={5} />
				<path d="M40 1240 L200 1240 L170 1140 L70 1140Z" fill={C.light} {...ink} />
				{clock ? (
					<g>
						<rect x={175} y={1262} width={110} height={56} rx={8} fill="#1a1512" {...ink} strokeWidth={5} />
						<text x={230} y={1302} textAnchor="middle" fontFamily="Courier New, monospace" fontWeight={900} fontSize={34} fill="#d8433a">
							{clock}
						</text>
					</g>
				) : null}
				{/* the blanket over the viewer's legs */}
				<path d="M-40 1740 Q300 1690 560 1720 Q820 1750 1120 1700 L1120 1960 L-40 1960Z" fill="#5c6b7a" {...ink} strokeWidth={LINE.front} />
				<path d="M-40 1800 Q300 1760 560 1790 Q820 1820 1120 1770" fill="none" stroke="#45525e" strokeWidth={10} />
			</Boil>
		</g>
	);
};
