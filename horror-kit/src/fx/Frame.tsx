import React from 'react';
import {AbsoluteFill} from 'remotion';
import {H, W} from '../style/palette';
import {BoilDefs, Grain} from './Fx';

// One drawn frame: the SVG stage with the shared boil filters, a camera (push-in, sway, shake),
// then grain + vignette and any HTML overlays (captions) on top.
export const Frame: React.FC<{
	children: React.ReactNode;
	zoom?: number;
	focus?: [number, number];
	target?: [number, number]; // where the focus point lands on screen (defaults to the focus itself)
	dx?: number;
	dy?: number;
	rotate?: number;
	overlay?: React.ReactNode;
	grain?: number;
}> = ({children, zoom = 1, focus = [540, 960], dx = 0, dy = 0, rotate = 0, overlay, grain = 0.2, target}) => (
	<AbsoluteFill style={{backgroundColor: '#120d09'}}>
		<svg width={W} height={H} viewBox={`0 0 ${W} ${H}`} style={{position: 'absolute', inset: 0}}>
			<defs>
				<BoilDefs id="boil" strength={5} />
				<BoilDefs id="boilBack" strength={4} freq={0.018} />
				<BoilDefs id="boilFront" strength={6.5} freq={0.026} />
			</defs>
			<g
				transform={`translate(${(target ?? focus)[0] + dx} ${(target ?? focus)[1] + dy}) rotate(${rotate}) scale(${zoom}) translate(${-focus[0]} ${-focus[1]})`}
			>
				{children}
			</g>
		</svg>
		<Grain amount={grain} />
		{overlay}
	</AbsoluteFill>
);
