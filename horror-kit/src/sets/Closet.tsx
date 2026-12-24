import React from 'react';
import {C, H, W} from '../style/palette';
import {Boil} from '../fx/Fx';

// Hiding in the closet: louvered doors in the foreground, the room visible through one gap.
// `open` widens the gap between the two doors (0..1). Children = the scene seen through the gap.
export const Closet: React.FC<{open?: number; children?: React.ReactNode}> = ({open = 0.3, children}) => {
	const gap = 60 + 260 * open;
	const left = 540 - gap / 2;
	const right = 540 + gap / 2;
	const slats = (x0: number, x1: number) =>
		Array.from({length: 26}, (_, i) => (
			<g key={i}>
				<rect x={x0 + 50} y={120 + i * 66} width={x1 - x0 - 100} height={30} fill="#2a2016" />
				<path d={`M${x0 + 50} ${150 + i * 66} L${x1 - 50} ${150 + i * 66}`} stroke="#6d5236" strokeWidth={12} />
			</g>
		));
	return (
		<g>
			<g>{children}</g>
			<Boil id="boilFront">
				<rect x={-20} y={-20} width={left + 20} height={H + 40} fill="#4d3824" stroke={C.ink} strokeWidth={8} />
				<rect x={right} y={-20} width={W - right + 20} height={H + 40} fill="#4d3824" stroke={C.ink} strokeWidth={8} />
				{slats(-20, left)}
				{slats(right, W + 20)}
				<rect x={left - 40} y={-20} width={40} height={H + 40} fill="#3b2a1a" stroke={C.ink} strokeWidth={6} />
				<rect x={right} y={-20} width={40} height={H + 40} fill="#3b2a1a" stroke={C.ink} strokeWidth={6} />
			</Boil>
		</g>
	);
};
