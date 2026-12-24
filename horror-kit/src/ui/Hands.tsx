import React from 'react';
import {C, H, LINE, W} from '../style/palette';
import {Boil} from '../fx/Fx';

// The viewer's own hands and sleeves in the foreground (first person).
// pose: 'raised' (palms up, scared), 'reach' (one hand forward), 'hold' (both low, holding something).
const ink = {stroke: C.ink, strokeWidth: LINE.front, strokeLinejoin: 'round' as const, strokeLinecap: 'round' as const};

const Hand: React.FC<{x: number; y: number; angle: number; sleeve: string; flip?: boolean; spread?: number}> = ({
	x,
	y,
	angle,
	sleeve,
	flip,
	spread = 1,
}) => {
	const f = flip ? -1 : 1;
	return (
		<g transform={`translate(${x} ${y}) rotate(${angle}) scale(${f * 0.95} 0.95)`}>
			{/* sleeve runs off the bottom of the frame */}
			<path d="M-70 120 L-60 520 L80 520 L74 120 Q0 96 -70 120Z" fill={sleeve} {...ink} />
			<path d="M-66 128 Q0 104 70 128 L72 170 Q0 146 -68 172Z" fill={sleeve} {...ink} strokeWidth={6} />
			{/* palm */}
			<path d="M-52 120 Q-62 40 -48 -10 L52 -12 Q64 40 54 120Z" fill={C.skin} {...ink} />
			<path d="M24 0 Q40 60 30 116" fill="none" stroke={C.skinShade} strokeWidth={10} opacity={0.6} />
			{/* fingers */}
			{[-38, -13, 12, 36].map((fx, i) => {
				const len = [70, 88, 84, 66][i];
				const a = (i - 1.5) * 7 * spread;
				return (
					<g key={i} transform={`translate(${fx} -6) rotate(${a})`}>
						<rect x={-12} y={-len} width={24} height={len + 14} rx={12} fill={C.skin} {...ink} strokeWidth={6} />
						<path d={`M-6 ${-len + 14} q6 -5 12 0`} stroke={C.skinShade} strokeWidth={3} fill="none" />
					</g>
				);
			})}
			{/* thumb */}
			<g transform="translate(-50 60) rotate(-48)">
				<rect x={-12} y={-66} width={26} height={76} rx={13} fill={C.skin} {...ink} strokeWidth={6} />
			</g>
		</g>
	);
};

export const Hands: React.FC<{pose?: 'raised' | 'reach' | 'hold'; sleeve?: string; shake?: number}> = ({
	pose = 'raised',
	sleeve = '#3e5a46',
	shake = 0,
}) => {
	const s = shake;
	return (
		<g transform={`translate(${s} ${Math.abs(s) * 0.5})`}>
			<Boil id="boilFront">
				{pose === 'raised' && (
					<>
						<Hand x={290} y={H - 330} angle={-12} sleeve={sleeve} flip spread={0.7} />
						<Hand x={W - 290} y={H - 340} angle={12} sleeve={sleeve} spread={0.7} />
					</>
				)}
				{pose === 'reach' && <Hand x={W - 330} y={H - 380} angle={8} sleeve={sleeve} spread={1.3} />}
				{pose === 'hold' && (
					<>
						<Hand x={330} y={H - 220} angle={-8} sleeve={sleeve} flip spread={0.4} />
						<Hand x={W - 330} y={H - 220} angle={8} sleeve={sleeve} spread={0.4} />
					</>
				)}
			</Boil>
		</g>
	);
};
