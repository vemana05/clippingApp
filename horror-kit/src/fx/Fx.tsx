import React from 'react';
import {useCurrentFrame} from 'remotion';
import {C, H, W} from '../style/palette';

// Deterministic pseudo-random in [0, 1) from any number of integers.
export const rand = (...n: number[]) => {
	let h = 2166136261;
	for (const v of n) {
		h ^= Math.floor(v * 1000) | 0;
		h = Math.imul(h, 16777619);
	}
	h ^= h >>> 13;
	h = Math.imul(h, 1274126177);
	return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
};

// The outline "boil": a new turbulence seed every 4 frames, so lines wobble like redrawn ink.
// strength is the displacement in pixels.
export const BoilDefs: React.FC<{id?: string; strength?: number; freq?: number}> = ({
	id = 'boil',
	strength = 5,
	freq = 0.022,
}) => {
	const frame = useCurrentFrame();
	const seed = Math.floor(frame / 4) % 97;
	return (
		<filter id={id} x="-5%" y="-5%" width="110%" height="110%">
			<feTurbulence type="fractalNoise" baseFrequency={freq} numOctaves={2} seed={seed} result="n" />
			<feDisplacementMap in="SourceGraphic" in2="n" scale={strength} xChannelSelector="R" yChannelSelector="G" />
		</filter>
	);
};

// Everything inside wobbles together with the boil filter.
export const Boil: React.FC<{children: React.ReactNode; id?: string}> = ({children, id = 'boil'}) => (
	<g filter={`url(#${id})`}>{children}</g>
);

// Paper grain and grimy stains over the whole frame (multiplied), plus the vignette.
export const Grain: React.FC<{amount?: number}> = ({amount = 0.2}) => {
	const frame = useCurrentFrame();
	const seed = Math.floor(frame / 2) % 50;
	return (
		<svg width={W} height={H} viewBox={`0 0 ${W} ${H}`} style={{position: 'absolute', inset: 0}}>
			<defs>
				<filter id="grain">
					<feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves={2} seed={seed} />
					<feColorMatrix type="matrix" values="0 0 0 0 0.1  0 0 0 0 0.08  0 0 0 0 0.05  0 0 0 -1.6 1.15" />
				</filter>
				<filter id="stains">
					<feTurbulence type="fractalNoise" baseFrequency="0.006" numOctaves={3} seed={7} />
					<feColorMatrix type="matrix" values="0 0 0 0 0.12  0 0 0 0 0.09  0 0 0 0 0.05  0 0 0 -2.2 1.25" />
				</filter>
				<radialGradient id="vignette" cx="50%" cy="58%" r="75%">
					<stop offset="0.45" stopColor={C.ink} stopOpacity="0" />
					<stop offset="0.85" stopColor={C.ink} stopOpacity="0.55" />
					<stop offset="1" stopColor={C.ink} stopOpacity="0.85" />
				</radialGradient>
				<linearGradient id="topdark" x1="0" y1="0" x2="0" y2="1">
					<stop offset="0" stopColor={C.ink} stopOpacity="0.75" />
					<stop offset="0.28" stopColor={C.ink} stopOpacity="0" />
				</linearGradient>
			</defs>
			<rect width={W} height={H} filter="url(#stains)" opacity={0.35} style={{mixBlendMode: 'multiply'}} />
			<rect width={W} height={H} filter="url(#grain)" opacity={amount} style={{mixBlendMode: 'multiply'}} />
			<rect width={W} height={H} fill="url(#topdark)" />
			<rect width={W} height={H} fill="url(#vignette)" />
		</svg>
	);
};

// The one warm light: a glow that flickers down on single frames now and then.
export const useFlicker = (salt = 1) => {
	const frame = useCurrentFrame();
	const r = rand(frame, salt);
	return r < 0.04 ? 0.55 : r < 0.07 ? 0.8 : 1;
};

export const Glow: React.FC<{x: number; y: number; r: number; strength?: number; salt?: number}> = ({
	x,
	y,
	r,
	strength = 0.55,
	salt = 1,
}) => {
	const f = useFlicker(salt);
	const id = `glow${salt}`;
	return (
		<g style={{mixBlendMode: 'screen'}}>
			<defs>
				<radialGradient id={id}>
					<stop offset="0" stopColor={C.light} stopOpacity={strength * f} />
					<stop offset="0.35" stopColor={C.light} stopOpacity={strength * 0.35 * f} />
					<stop offset="1" stopColor={C.light} stopOpacity="0" />
				</radialGradient>
			</defs>
			<circle cx={x} cy={y} r={r} fill={`url(#${id})`} />
		</g>
	);
};

// Darkness everywhere except around the light, multiplied over a set.
export const Falloff: React.FC<{x: number; y: number; r: number; dark?: number; salt?: number}> = ({
	x,
	y,
	r,
	dark = 0.7,
	salt = 1,
}) => {
	const f = useFlicker(salt);
	const id = `fall${salt}`;
	const d = Math.min(0.95, dark + (1 - f) * 0.5);
	return (
		<>
			<defs>
				<radialGradient id={id} cx={x} cy={y} r={r} gradientUnits="userSpaceOnUse">
					<stop offset="0" stopColor={C.ink} stopOpacity={0.05} />
					<stop offset="0.5" stopColor={C.ink} stopOpacity={d * 0.5} />
					<stop offset="1" stopColor={C.ink} stopOpacity={d} />
				</radialGradient>
			</defs>
			<rect width={W} height={H} fill={`url(#${id})`} />
		</>
	);
};
