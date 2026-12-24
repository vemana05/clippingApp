import React from 'react';
import {C, LINE} from '../style/palette';

// Small objects for any story. Sizes are real-world: a bill is about a sixth of a person's height
// wide at the same depth, so scale them with the people around them.
const ink = {stroke: C.ink, strokeWidth: LINE.mid, strokeLinejoin: 'round' as const, strokeLinecap: 'round' as const};

const BILL = '#a8b48c';
const BILL_DARK = '#7c8a64';

// A banded stack of bills lying on a table, seen from slightly above. (x, y) = bottom center.
export const MoneyStack: React.FC<{x: number; y: number; s?: number; tilt?: number; value?: string}> = ({x, y, s = 1, tilt = 0, value = '20'}) => (
	<g transform={`translate(${x} ${y}) rotate(${tilt}) scale(${s})`}>
		<path d="M-62 0 L62 0 L62 -26 L-62 -26Z" fill={BILL_DARK} {...ink} strokeWidth={5} />
		{[-20, -13, -6].map((yy) => <path key={yy} d={`M-60 ${yy} L60 ${yy}`} stroke="#5e6a4a" strokeWidth={2} />)}
		<path d="M-62 -26 L-48 -44 L76 -44 L62 -26Z" fill={BILL} {...ink} strokeWidth={5} />
		<path d="M62 0 L76 -18 L76 -44 L62 -26Z" fill={BILL_DARK} {...ink} strokeWidth={5} />
		<path d="M-10 -26 L4 -44 L22 -44 L8 -26Z" fill="#d8cfae" stroke={C.ink} strokeWidth={3} />
		<path d="M-10 0 L-10 -26 L8 -26 L8 0Z" fill="#d8cfae" stroke={C.ink} strokeWidth={3} />
		<text x={-38} y={-31} fontSize={14} fontFamily="Georgia, serif" fontWeight={700} fill="#3e4a30" transform="skewX(-35)">{value}</text>
	</g>
);

// One bill lying flat on the floor (foreshortened), slightly curled.
export const Bill: React.FC<{x: number; y: number; s?: number; tilt?: number}> = ({x, y, s = 1, tilt = 0}) => (
	<g transform={`translate(${x} ${y}) rotate(${tilt}) scale(${s})`}>
		<ellipse cx={4} cy={10} rx={84} ry={16} fill="#000" opacity={0.25} />
		<path d="M-80 0 Q-40 -10 0 -4 Q40 2 80 -8 L70 22 Q30 30 -4 24 Q-40 20 -86 26Z" fill={BILL} {...ink} strokeWidth={5} />
		<path d="M-60 6 Q-30 0 0 4 Q30 8 60 2 L54 16 Q26 22 -2 18 Q-30 14 -64 18Z" fill="none" stroke={BILL_DARK} strokeWidth={3} />
		<ellipse cx={-2} cy={11} rx={16} ry={9} fill="none" stroke={BILL_DARK} strokeWidth={3} />
		<text x={-74} y={18} fontSize={15} fontFamily="Georgia, serif" fontWeight={700} fill="#3e4a30">10</text>
		<text x={52} y={12} fontSize={15} fontFamily="Georgia, serif" fontWeight={700} fill="#3e4a30">10</text>
	</g>
);

// Bills fanned in a hand (draw in a hand's local frame: holdL / holdR).
export const HeldStacks: React.FC<{n?: number}> = ({n = 2}) => (
	<g transform="translate(0 30) rotate(-90)">
		{Array.from({length: n}, (_, i) => (
			<g key={i} transform={`translate(${i * 10 - 6} ${-i * 8})`}>
				<rect x={-56} y={-18} width={112} height={34} rx={3} fill={i % 2 ? BILL_DARK : BILL} {...ink} strokeWidth={4} />
				<rect x={-8} y={-18} width={16} height={34} fill="#d8cfae" stroke={C.ink} strokeWidth={3} />
			</g>
		))}
	</g>
);

// A revolver gripped in a hand (hand local frame), barrel along +y (pointing where the forearm points).
export const Gun: React.FC = () => (
	<g transform="translate(0 6)">
		<path d="M-10 -6 L12 -6 L14 26 L-12 26Z" fill="#2a2522" {...ink} strokeWidth={4} />
		<rect x={-9} y={22} width={20} height={36} rx={5} fill="#3b3836" {...ink} strokeWidth={4} />
		<rect x={-5} y={56} width={11} height={58} rx={3} fill="#4a4744" {...ink} strokeWidth={4} />
		<path d="M-4 28 L-4 50" stroke="#6b6764" strokeWidth={3} />
	</g>
);

// Candlestick telephone: base, stem, mouthpiece. (x, y) = base bottom center.
export const CandlestickPhone: React.FC<{x: number; y: number; s?: number}> = ({x, y, s = 1}) => (
	<g transform={`translate(${x} ${y}) scale(${s})`}>
		<ellipse cx={0} cy={-10} rx={56} ry={16} fill="#1c1a19" {...ink} />
		<path d="M-12 -14 L-9 -190 L9 -190 L12 -14Z" fill="#26231f" {...ink} />
		<path d="M-34 -200 Q0 -240 34 -200 L22 -186 Q0 -212 -22 -186Z" fill="#26231f" {...ink} />
		<circle cx={0} cy={-206} r={18} fill="#100e0d" {...ink} strokeWidth={4} />
		<path d="M-8 -60 Q-80 -40 -110 10" fill="none" stroke="#1c1a19" strokeWidth={6} />
	</g>
);

// The earpiece on its cord, held to the ear (hand local frame).
export const Earpiece: React.FC = () => (
	<g transform="translate(0 10) rotate(180)">
		<rect x={-11} y={-30} width={22} height={70} rx={8} fill="#26231f" {...ink} strokeWidth={4} />
		<ellipse cx={0} cy={-36} rx={22} ry={12} fill="#1c1a19" {...ink} strokeWidth={4} />
	</g>
);

// A small mantel clock. time = 'h:mm'. (x, y) = bottom center.
export const MantelClock: React.FC<{x: number; y: number; s?: number; time?: string; swing?: number}> = ({x, y, s = 1, time = '10:00', swing = 0}) => {
	const [h, m] = time.split(':').map(Number);
	const ha = ((h % 12) + m / 60) * 30;
	const ma = m * 6;
	return (
		<g transform={`translate(${x} ${y}) scale(${s})`}>
			<path d="M-70 0 L-70 -90 Q-70 -170 0 -176 Q70 -170 70 -90 L70 0Z" fill="#5a3a22" {...ink} />
			<rect x={-82} y={-12} width={164} height={14} rx={4} fill="#3e2816" {...ink} strokeWidth={5} />
			<circle cx={0} cy={-104} r={50} fill="#e8dfc6" {...ink} />
			{Array.from({length: 12}, (_, i) => (
				<path key={i} d={`M0 -146 L0 ${i % 3 ? -140 : -134}`} transform={`rotate(${i * 30} 0 -104)`} stroke={C.ink} strokeWidth={i % 3 ? 3 : 5} />
			))}
			<path d="M0 -104 L0 -132" transform={`rotate(${ha} 0 -104)`} stroke={C.ink} strokeWidth={7} strokeLinecap="round" />
			<path d="M0 -104 L0 -144" transform={`rotate(${ma} 0 -104)`} stroke={C.ink} strokeWidth={4} strokeLinecap="round" />
			<circle cx={0} cy={-104} r={5} fill={C.ink} />
			{/* pendulum window */}
			<rect x={-24} y={-46} width={48} height={36} rx={4} fill="#2a1a10" stroke={C.ink} strokeWidth={4} />
			<g transform={`rotate(${swing * 14} 0 -46)`}>
				<path d="M0 -46 L0 -20" stroke="#c9a54a" strokeWidth={3} />
				<circle cx={0} cy={-18} r={7} fill="#c9a54a" stroke={C.ink} strokeWidth={2} />
			</g>
		</g>
	);
};

// A pointing hand coming into frame from the top (first-person close-up insert).
export const PointingHand: React.FC<{x: number; y: number; angle?: number; sleeve?: string; skin?: string}> = ({x, y, angle = 0, sleeve = '#7a6247', skin = C.skin}) => (
	<g transform={`translate(${x} ${y}) rotate(${angle})`}>
		<path d="M-70 -520 L-64 -120 L74 -120 L80 -520Z" fill={sleeve} {...ink} strokeWidth={LINE.front} />
		<path d="M-70 -150 L76 -150 L74 -112 L-66 -112Z" fill="#ece6d6" {...ink} strokeWidth={6} />
		{/* fist with the index finger pointing down */}
		<path d="M-58 -112 Q-70 -40 -40 -4 L44 -4 Q70 -40 58 -112Z" fill={skin} {...ink} strokeWidth={LINE.front} />
		{[-30, -6, 18].map((fx) => <path key={fx} d={`M${fx} -30 q10 18 22 0`} fill="none" stroke={C.ink} strokeWidth={5} />)}
		<rect x={30} y={-24} width={30} height={124} rx={15} fill={skin} {...ink} strokeWidth={7} />
		<path d="M-58 -80 Q-90 -60 -70 -30" fill={skin} {...ink} strokeWidth={6} />
	</g>
);
