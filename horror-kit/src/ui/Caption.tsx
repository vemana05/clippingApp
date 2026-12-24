import React from 'react';
import {AbsoluteFill} from 'remotion';
import {H, SPEAKER_COLORS} from '../style/palette';

// Bold rounded caption, centered in the lower third, colored by speaker.
export const Caption: React.FC<{text: string; speaker?: string; color?: string}> = ({text, speaker = 'narrator', color}) => {
	const fill = color ?? SPEAKER_COLORS[speaker] ?? SPEAKER_COLORS.narrator;
	return (
		<AbsoluteFill style={{justifyContent: 'flex-start', alignItems: 'center'}}>
			<div
				style={{
					position: 'absolute',
					top: H * 0.66,
					transform: 'translateY(-50%)',
					width: 860,
					textAlign: 'center',
					fontFamily: '"Arial Rounded MT Bold", "Arial Black", Arial, sans-serif',
					fontWeight: 900,
					fontSize: 70,
					lineHeight: 1.12,
					color: fill,
					WebkitTextStroke: '3px #120d09',
					paintOrder: 'stroke fill',
					textShadow: '0 4px 0 #120d09, 0 0 18px rgba(0,0,0,0.75)',
				}}
			>
				{text}
			</div>
		</AbsoluteFill>
	);
};
