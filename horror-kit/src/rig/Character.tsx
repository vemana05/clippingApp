import React from 'react';
import {C, LINE} from '../style/palette';

// A reusable character rig. Every story builds new characters from these props.
// Coordinates: origin at the point between the feet, up is negative y. Units are pixels at scale 1.

export type EyeState = 'open' | 'closed' | 'wide' | 'hollow' | 'blank' | 'tiny';
export type HeadShape = 'oval' | 'long' | 'round' | 'square';
export type Hair = 'none' | 'stringy' | 'bun' | 'bob' | 'slick' | 'shaggy' | 'side';
export type Clothes = 'dress' | 'sweater' | 'shirt' | 'nightgown' | 'coat' | 'suit' | 'butler' | 'overcoat';
export type Brows = 'none' | 'flat' | 'raised' | 'narrow' | 'worried' | 'angry';
export type Hat = 'none' | 'fedora' | 'cap';

// Extras for any story's cast (all optional; leaving them out draws the original rig).
export interface Extras {
	brows?: Brows;
	glasses?: boolean;
	mustache?: boolean;
	mask?: boolean; // a robber's black eye mask
	hat?: Hat;
	sweat?: number; // 0..1, a drop of sweat running down the temple
	glint?: number; // 0..1, light flashing across the glasses
	back?: boolean; // seen from behind: no face
}

export interface Palette {
	skin: string;
	skinShade: string;
	hair: string;
	cloth: string;
	clothShade: string;
	trim: string;
	legs: string;
}

export interface CharacterProps extends Extras {
	step?: number; // walk cycle phase in radians; feet lift in turn and the body bobs (leave out when standing)
	holdL?: React.ReactNode; // drawn in the left hand (hand center at 0,10; fingers point to +y)
	holdR?: React.ReactNode;
	rightOverHead?: boolean; // draw the right arm in front of the head (a hand at the ear or face)
	noRightArm?: boolean; // the shot draws this arm itself
	noLeftArm?: boolean;
	height?: number; // shoulders to feet, before the neck
	build?: number; // shoulder half-width
	neckLength?: number;
	headTilt?: number; // degrees, + leans right
	headSize?: number;
	jawOpen?: number; // 0..1
	armAngles?: [number, number, number, number]; // left shoulder, left elbow, right shoulder, right elbow (degrees, 0 = hanging down)
	armLength?: number;
	eyeState?: EyeState;
	pupils?: [number, number]; // where the eyes look, -1..1
	head?: HeadShape;
	hair?: Hair;
	clothes?: Clothes;
	colors?: Partial<Palette>;
	teeth?: boolean;
	mouth?: 'line' | 'grin' | 'frown';
	eyeColor?: string; // pupil color for 'tiny' eyes (glowing eyes on dark faces)
	fingers?: number; // finger length
	lean?: number; // whole body lean, degrees
}

export const DEFAULT_COLORS: Palette = {
	skin: C.skin,
	skinShade: C.skinShade,
	hair: '#2b2118',
	cloth: '#5b6b5a',
	clothShade: '#46533f',
	trim: '#9a8a62',
	legs: '#2e2a26',
};

const ink = {stroke: C.ink, strokeWidth: LINE.front, strokeLinejoin: 'round' as const, strokeLinecap: 'round' as const};

const HEADS: Record<HeadShape, (s: number) => string> = {
	oval: (s) => `M${-60 * s} ${-40 * s} Q${-66 * s} ${-150 * s} 0 ${-158 * s} Q${66 * s} ${-150 * s} ${60 * s} ${-40 * s} Q${52 * s} ${18 * s} 0 ${22 * s} Q${-52 * s} ${18 * s} ${-60 * s} ${-40 * s}Z`,
	long: (s) => `M${-52 * s} ${-30 * s} Q${-58 * s} ${-188 * s} 0 ${-196 * s} Q${58 * s} ${-188 * s} ${52 * s} ${-30 * s} Q${40 * s} ${30 * s} 0 ${36 * s} Q${-40 * s} ${30 * s} ${-52 * s} ${-30 * s}Z`,
	round: (s) => `M${-72 * s} ${-60 * s} Q${-74 * s} ${-150 * s} 0 ${-152 * s} Q${74 * s} ${-150 * s} ${72 * s} ${-60 * s} Q${70 * s} ${12 * s} 0 ${16 * s} Q${-70 * s} ${12 * s} ${-72 * s} ${-60 * s}Z`,
	square: (s) => `M${-64 * s} ${-20 * s} L${-66 * s} ${-140 * s} Q${-60 * s} ${-160 * s} 0 ${-162 * s} Q${60 * s} ${-160 * s} ${66 * s} ${-140 * s} L${64 * s} ${-20 * s} Q${50 * s} ${20 * s} 0 ${22 * s} Q${-50 * s} ${20 * s} ${-64 * s} ${-20 * s}Z`,
};

const Eye: React.FC<{x: number; y: number; s: number; state: EyeState; look: [number, number]; color?: string}> = ({x, y, s, state, look, color = C.ink}) => {
	const px = x + look[0] * 6 * s;
	const py = y + look[1] * 5 * s;
	switch (state) {
		case 'closed':
			return <path d={`M${x - 16 * s} ${y} Q${x} ${y + 9 * s} ${x + 16 * s} ${y}`} fill="none" {...ink} strokeWidth={6} />;
		case 'wide':
			return (
				<g>
					<ellipse cx={x} cy={y} rx={19 * s} ry={22 * s} fill="#ece6d2" {...ink} strokeWidth={6} />
					<circle cx={px} cy={py} r={5 * s} fill={C.ink} />
				</g>
			);
		case 'hollow':
			return <ellipse cx={x} cy={y} rx={20 * s} ry={25 * s} fill="#0e0a07" {...ink} strokeWidth={5} />;
		case 'blank':
			return <ellipse cx={x} cy={y} rx={17 * s} ry={13 * s} fill="#e9e4d6" {...ink} strokeWidth={6} />;
		case 'tiny':
			return <circle cx={px} cy={py} r={4.5 * s} fill={C.ink} />;
		default:
			return (
				<g>
					<ellipse cx={x} cy={y} rx={14 * s} ry={15 * s} fill="#ece6d2" {...ink} strokeWidth={5} />
					<circle cx={px} cy={py} r={6 * s} fill={C.ink} />
				</g>
			);
	}
};

const HairShape: React.FC<{kind: Hair; s: number; color: string; top: number}> = ({kind, s, color, top}) => {
	const t = top;
	switch (kind) {
		case 'stringy':
			return (
				<g>
					<path d={`M${-70 * s} ${t + 70 * s} Q${-80 * s} ${t - 10 * s} 0 ${t - 8 * s} Q${80 * s} ${t - 10 * s} ${70 * s} ${t + 70 * s} L${60 * s} ${t + 60 * s} Q${30 * s} ${t + 20 * s} 0 ${t + 30 * s} Q${-30 * s} ${t + 20 * s} ${-60 * s} ${t + 60 * s}Z`} fill={color} {...ink} />
					{[-62, -50, 50, 62, -38, 40].map((x, i) => (
						<path key={i} d={`M${x * s} ${t + 50 * s} q${(i % 2 ? 8 : -8) * s} ${90 * s} ${(i % 2 ? -4 : 4) * s} ${(170 + i * 22) * s}`} fill="none" {...ink} stroke={color} strokeWidth={13 * s} />
					))}
					{[-62, -50, 50, 62, -38, 40].map((x, i) => (
						<path key={`o${i}`} d={`M${x * s} ${t + 50 * s} q${(i % 2 ? 8 : -8) * s} ${90 * s} ${(i % 2 ? -4 : 4) * s} ${(170 + i * 22) * s}`} fill="none" stroke={C.ink} strokeWidth={3} opacity={0.6} />
					))}
				</g>
			);
		case 'bun':
			return (
				<g>
					<circle cx={0} cy={t - 18 * s} r={34 * s} fill={color} {...ink} />
					<path d={`M${-66 * s} ${t + 60 * s} Q${-70 * s} ${t} 0 ${t - 2 * s} Q${70 * s} ${t} ${66 * s} ${t + 60 * s} Q${30 * s} ${t + 24 * s} 0 ${t + 26 * s} Q${-30 * s} ${t + 24 * s} ${-66 * s} ${t + 60 * s}Z`} fill={color} {...ink} />
				</g>
			);
		case 'bob':
			return <path d={`M${-78 * s} ${t + 130 * s} Q${-88 * s} ${t - 10 * s} 0 ${t - 10 * s} Q${88 * s} ${t - 10 * s} ${78 * s} ${t + 130 * s} L${58 * s} ${t + 128 * s} Q${50 * s} ${t + 30 * s} 0 ${t + 34 * s} Q${-50 * s} ${t + 30 * s} ${-58 * s} ${t + 128 * s}Z`} fill={color} {...ink} />;
		case 'slick':
			return <path d={`M${-66 * s} ${t + 70 * s} Q${-72 * s} ${t - 6 * s} 0 ${t - 8 * s} Q${72 * s} ${t - 6 * s} ${66 * s} ${t + 70 * s} Q${40 * s} ${t + 18 * s} ${-10 * s} ${t + 30 * s} Q${-50 * s} ${t + 36 * s} ${-66 * s} ${t + 70 * s}Z`} fill={color} {...ink} />;
		case 'side':
			// Bald on top, a band of hair around the sides and back.
			return (
				<g>
					<path d={`M${-64 * s} ${t + 118 * s} Q${-76 * s} ${t + 70 * s} ${-58 * s} ${t + 40 * s} L${-44 * s} ${t + 52 * s} Q${-56 * s} ${t + 80 * s} ${-50 * s} ${t + 118 * s}Z`} fill={color} {...ink} strokeWidth={5} />
					<path d={`M${64 * s} ${t + 118 * s} Q${76 * s} ${t + 70 * s} ${58 * s} ${t + 40 * s} L${44 * s} ${t + 52 * s} Q${56 * s} ${t + 80 * s} ${50 * s} ${t + 118 * s}Z`} fill={color} {...ink} strokeWidth={5} />
				</g>
			);
		case 'shaggy':
			return (
				<path
					d={`M${-74 * s} ${t + 80 * s} l${-10 * s} ${-30 * s} l${12 * s} ${-14 * s} l${-6 * s} ${-34 * s} Q${0} ${t - 30 * s - t} ${70 * s} ${t - 10 * s - t + t} l${10 * s} ${30 * s} l${-6 * s} ${20 * s} l${12 * s} ${40 * s} Q${30 * s} ${t + 26 * s} ${-10 * s} ${t + 34 * s}Z`}
					fill={color}
					{...ink}
				/>
			);
		default:
			return null;
	}
};

// Brows, mask, glasses, sweat and hat, drawn over the face.
const BROWS: Record<Exclude<Brows, 'none'>, [number, number, number, number]> = {
	// [left inner, left outer, right inner, right outer] y offsets (negative = up)
	flat: [0, -2, 0, -2],
	raised: [0, -2, -14, -16], // one brow up: doubtful
	narrow: [9, -3, 9, -3], // suspicious
	angry: [13, -9, 13, -9],
	worried: [-12, 4, -12, 4],
};
const FaceExtras: React.FC<{p: Extras & {colors: Palette}; s: number; eyeY: number; top: number}> = ({p, s, eyeY, top}) => {
	const b = eyeY - 32 * s;
	const hatColor = p.colors.legs;
	return (
		<g>
			{p.mask ? (
				<g>
					<path
						fillRule="evenodd"
						d={`M${-66 * s} ${eyeY - 20 * s} Q0 ${eyeY - 34 * s} ${66 * s} ${eyeY - 20 * s} L${64 * s} ${eyeY + 18 * s} Q${30 * s} ${eyeY + 30 * s} 0 ${eyeY + 14 * s} Q${-30 * s} ${eyeY + 30 * s} ${-64 * s} ${eyeY + 18 * s}Z M${-26 * s - 19 * s} ${eyeY} a${19 * s} ${15 * s} 0 1 0 ${38 * s} 0 a${19 * s} ${15 * s} 0 1 0 ${-38 * s} 0Z M${26 * s - 19 * s} ${eyeY} a${19 * s} ${15 * s} 0 1 0 ${38 * s} 0 a${19 * s} ${15 * s} 0 1 0 ${-38 * s} 0Z`}
						fill="#111014"
						{...ink}
						strokeWidth={5}
					/>
					<path d={`M${64 * s} ${eyeY - 8 * s} q${22 * s} ${-6 * s} ${30 * s} ${10 * s} M${64 * s} ${eyeY + 4 * s} q${18 * s} ${10 * s} ${20 * s} ${30 * s}`} fill="none" stroke="#111014" strokeWidth={9 * s} strokeLinecap="round" />
				</g>
			) : null}
			{p.brows && p.brows !== 'none'
				? [-1, 1].map((k) => {
						const o = BROWS[p.brows as Exclude<Brows, 'none'>];
						const inner = k < 0 ? o[0] : o[2];
						const outer = k < 0 ? o[1] : o[3];
						const d = `M${k * 12 * s} ${b + inner * s} Q${k * 28 * s} ${b + Math.min(inner, outer) * s - 6 * s} ${k * 44 * s} ${b + outer * s}`;
						return (
							<g key={k}>
								<path d={d} fill="none" stroke={C.ink} strokeWidth={15 * s} strokeLinecap="round" />
								<path d={d} fill="none" stroke={p.colors.hair} strokeWidth={8 * s} strokeLinecap="round" />
							</g>
						);
					})
				: null}
			{p.glasses ? (
				<g>
					{[-26, 26].map((x) => (
						<circle key={x} cx={x * s} cy={eyeY} r={23 * s} fill="#dce6e2" fillOpacity={0.16} stroke={C.ink} strokeWidth={5} />
					))}
					<path d={`M${-4 * s} ${eyeY - 4 * s} Q0 ${eyeY - 10 * s} ${4 * s} ${eyeY - 4 * s} M${-49 * s} ${eyeY - 4 * s} L${-60 * s} ${eyeY - 10 * s} M${49 * s} ${eyeY - 4 * s} L${60 * s} ${eyeY - 10 * s}`} fill="none" stroke={C.ink} strokeWidth={5} strokeLinecap="round" />
					{p.glint ? (
						[-26, 26].map((x) => {
							const g = Math.max(0, Math.min(1, p.glint ?? 0));
							const cx = x * s + (g * 2 - 1) * 30 * s;
							return (
								<g key={x} opacity={Math.sin(g * Math.PI)}>
									<circle cx={x * s} cy={eyeY} r={22 * s} fill="#fffbe8" opacity={0.45} />
									<path d={`M${cx - 10 * s} ${eyeY + 16 * s} L${cx + 10 * s} ${eyeY - 16 * s}`} stroke="#fffbe8" strokeWidth={7 * s} strokeLinecap="round" />
								</g>
							);
						})
					) : null}
				</g>
			) : null}
			{p.sweat ? (
				<path
					d={`M${50 * s} ${eyeY - 40 * s + p.sweat * 70 * s} q${-8 * s} ${14 * s} 0 ${20 * s} q${8 * s} ${-6 * s} 0 ${-20 * s}Z`}
					fill="#cfe3ee"
					stroke={C.ink}
					strokeWidth={3}
					opacity={Math.min(1, p.sweat * 3)}
				/>
			) : null}
			{p.hat === 'fedora' ? (
				<g>
					<path d={`M${-60 * s} ${top + 34 * s} L${-54 * s} ${top - 40 * s} Q${-30 * s} ${top - 62 * s} 0 ${top - 48 * s} Q${30 * s} ${top - 62 * s} ${54 * s} ${top - 40 * s} L${60 * s} ${top + 34 * s}Z`} fill={hatColor} {...ink} strokeWidth={6} />
					<path d={`M${-59 * s} ${top + 10 * s} L${59 * s} ${top + 10 * s} L${60 * s} ${top + 30 * s} L${-60 * s} ${top + 30 * s}Z`} fill="#1a1512" stroke={C.ink} strokeWidth={4} />
					<ellipse cx={0} cy={top + 36 * s} rx={108 * s} ry={18 * s} fill={hatColor} {...ink} strokeWidth={6} />
				</g>
			) : p.hat === 'cap' ? (
				<g>
					<path d={`M${-70 * s} ${top + 50 * s} Q${-78 * s} ${top - 14 * s} 0 ${top - 20 * s} Q${78 * s} ${top - 14 * s} ${70 * s} ${top + 50 * s}Z`} fill={hatColor} {...ink} strokeWidth={6} />
					<path d={`M${-62 * s} ${top + 46 * s} Q0 ${top + 30 * s} ${62 * s} ${top + 46 * s} L${58 * s} ${top + 64 * s} Q0 ${top + 52 * s} ${-58 * s} ${top + 64 * s}Z`} fill="#141113" {...ink} strokeWidth={5} />
				</g>
			) : null}
		</g>
	);
};

// Head with face, drawn with its chin pivot at (0, 0).
export const Head: React.FC<{p: Required<Pick<CharacterProps, 'head' | 'headSize' | 'jawOpen' | 'eyeState' | 'pupils' | 'hair' | 'teeth' | 'mouth'>> & {eyeColor?: string} & {colors: Palette} & Extras}> = ({p}) => {
	const s = p.headSize;
	const shape = HEADS[p.head];
	const top = p.head === 'long' ? -196 * s : p.head === 'round' ? -152 * s : -160 * s;
	const eyeY = p.head === 'long' ? -110 * s : -90 * s;
	const jaw = Math.max(0, Math.min(1, p.jawOpen));
	const mouthY = p.head === 'long' ? -36 * s : -30 * s;
	const mw = 34 * s;
	const mh = 6 * s + 46 * s * jaw;
	return (
		<g>
			{p.hair === 'stringy' || p.hair === 'bob' ? <HairShape kind={p.hair} s={s} color={p.colors.hair} top={top} /> : null}
			<path d={shape(s)} fill={p.colors.skin} {...ink} />
			<path d={`M${30 * s} ${top + 30 * s} Q${58 * s} ${top + 90 * s} ${40 * s} ${mouthY + 40 * s}`} fill="none" stroke={p.colors.skinShade} strokeWidth={14 * s} opacity={0.6} strokeLinecap="round" />
			{p.back ? (
				// Seen from behind: hair covers the back of the head.
				p.hair !== 'none' ? <path d={`M${-56 * s} ${top + 40 * s} Q0 ${top - 6 * s} ${56 * s} ${top + 40 * s} L${50 * s} ${-30 * s} Q0 ${-6 * s} ${-50 * s} ${-30 * s}Z`} fill={p.colors.hair} {...ink} strokeWidth={5} /> : null
			) : (
			<>
			<Eye x={-26 * s} y={eyeY} s={s} state={p.eyeState} look={p.pupils} color={p.eyeColor} />
			<Eye x={26 * s} y={eyeY} s={s} state={p.eyeState} look={p.pupils} color={p.eyeColor} />
			<path d={`M${-3 * s} ${eyeY + 22 * s} q${-8 * s} ${26 * s} ${4 * s} ${30 * s}`} fill="none" {...ink} strokeWidth={5} />
			{p.mouth === 'grin' ? (
				<g>
					<path d={`M${-mw * 1.7} ${mouthY - 22 * s} Q0 ${mouthY + 26 * s + jaw * 110 * s} ${mw * 1.7} ${mouthY - 22 * s} Q0 ${mouthY + 4 * s} ${-mw * 1.7} ${mouthY - 22 * s}Z`} fill="#1a0c0a" {...ink} strokeWidth={6} />
					{jaw > 0.08 ? <path d={Array.from({length: 9}, (_, i) => { const t = 0.12 + (i / 8) * 0.76; const x = (-1.7 + 3.4 * t) * mw; const yb = mouthY - 22 * s + (48 * s + jaw * 110 * s) * 2 * t * (1 - t) - 3 * s; return `M${x - 6 * s} ${yb + 2 * s} L${x} ${yb - 12 * s} L${x + 6 * s} ${yb + 2 * s}`; }).join(' ')} fill="#e3dcc2" stroke={C.ink} strokeWidth={2.5} /> : null}
					<path
						d={Array.from({length: 13}, (_, i) => {
							const t = i / 12;
							const x = (-1.55 + 3.1 * t) * mw;
							const yTop = mouthY - 20 * s + 26 * s * (1 - (2 * t - 1) ** 2);
							return `M${x - 6 * s} ${yTop - 2 * s} L${x} ${yTop + 13 * s} L${x + 6 * s} ${yTop - 2 * s}`;
						}).join(' ')}
						fill="#e3dcc2"
						stroke={C.ink}
						strokeWidth={2.5}
					/>
					<path d={`M${-mw * 1.75} ${mouthY - 24 * s} q${-8 * s} ${-6 * s} ${-10 * s} ${-14 * s} M${mw * 1.75} ${mouthY - 24 * s} q${8 * s} ${-6 * s} ${10 * s} ${-14 * s}`} fill="none" {...ink} strokeWidth={5} />
				</g>
			) : jaw < 0.05 ? (
				<path d={`M${-mw} ${mouthY + (p.mouth === 'frown' ? 4 * s : 0)} Q0 ${mouthY + (p.mouth === 'frown' ? -9 * s : 8 * s)} ${mw} ${mouthY + (p.mouth === 'frown' ? 4 * s : 0)}`} fill="none" {...ink} strokeWidth={6} />
			) : (
				<g>
					<path d={`M${-mw} ${mouthY - 4 * s} Q0 ${mouthY - 10 * s} ${mw} ${mouthY - 4 * s} Q${mw * 0.8} ${mouthY + mh} 0 ${mouthY + mh} Q${-mw * 0.8} ${mouthY + mh} ${-mw} ${mouthY - 4 * s}Z`} fill="#3a0f10" {...ink} strokeWidth={6} />
					{p.teeth ? (
						<path
							d={Array.from({length: 7}, (_, i) => {
								const x = -mw + 6 * s + i * ((2 * mw - 12 * s) / 6);
								return `M${x - 5 * s} ${mouthY - 5 * s} L${x} ${mouthY + 8 * s + 6 * s * jaw} L${x + 5 * s} ${mouthY - 5 * s}`;
							}).join(' ')}
							fill="#e8e2cc"
							stroke={C.ink}
							strokeWidth={2.5}
						/>
					) : null}
				</g>
			)}
			</>
			)}
			{p.mustache && !p.back ? (
				<path d={`M${-40 * s} ${mouthY - 2 * s} Q${-30 * s} ${mouthY - 22 * s} ${-4 * s} ${mouthY - 16 * s} Q0 ${mouthY - 20 * s} ${4 * s} ${mouthY - 16 * s} Q${30 * s} ${mouthY - 22 * s} ${40 * s} ${mouthY - 2 * s} Q${22 * s} ${mouthY - 8 * s} 0 ${mouthY - 6 * s} Q${-22 * s} ${mouthY - 8 * s} ${-40 * s} ${mouthY - 2 * s}Z`} fill={p.colors.hair} {...ink} strokeWidth={5} />
			) : null}
			{p.hair !== 'stringy' && p.hair !== 'bob' && p.hair !== 'none' ? <HairShape kind={p.hair} s={s} color={p.colors.hair} top={top} /> : null}
			<FaceExtras p={p.back ? {...p, brows: 'none', glasses: false, mask: false, sweat: 0} : p} s={s} eyeY={eyeY} top={top} />
		</g>
	);
};

// One arm: shoulder at (0,0), angles in degrees (0 = straight down), bony hand with long fingers.
const Arm: React.FC<{a1: number; a2: number; len: number; colors: Palette; sleeve: boolean; fingers: number; mirror: number; hold?: React.ReactNode}> = ({
	a1,
	a2,
	len,
	colors,
	sleeve,
	fingers,
	mirror,
	hold,
}) => {
	const upper = len * 0.5;
	const lower = len * 0.5;
	return (
		<g transform={`rotate(${a1 * mirror})`}>
			<path d={`M0 0 L0 ${upper}`} {...ink} stroke={C.ink} strokeWidth={sleeve ? 40 : 26} />
			<path d={`M0 0 L0 ${upper}`} stroke={sleeve ? colors.cloth : colors.skin} strokeWidth={sleeve ? 26 : 13} strokeLinecap="round" />
			<g transform={`translate(0 ${upper}) rotate(${a2 * mirror})`}>
				<path d={`M0 0 L0 ${lower}`} stroke={C.ink} strokeWidth={24} strokeLinecap="round" />
				<path d={`M0 0 L0 ${lower}`} stroke={colors.skin} strokeWidth={11} strokeLinecap="round" />
				<g transform={`translate(0 ${lower})`}>
					<ellipse cx={0} cy={10} rx={15} ry={18} fill={colors.skin} {...ink} strokeWidth={5} />
					{[-12, -4, 4, 12].map((x, i) => (
						<g key={i}>
							<path d={`M${x} 18 q${x * 0.4} ${fingers * 0.5} ${x * 0.9} ${fingers}`} fill="none" stroke={C.ink} strokeWidth={11} strokeLinecap="round" />
							<path d={`M${x} 18 q${x * 0.4} ${fingers * 0.5} ${x * 0.9} ${fingers}`} fill="none" stroke={colors.skin} strokeWidth={4} strokeLinecap="round" />
						</g>
					))}
					{hold}
				</g>
			</g>
		</g>
	);
};

const Torso: React.FC<{kind: Clothes; w: number; h: number; colors: Palette}> = ({kind, w, h, colors}) => {
	const hip = -h * 0.42;
	const hem = kind === 'dress' || kind === 'nightgown' ? -h * 0.12 : kind === 'coat' ? -h * 0.3 : kind === 'overcoat' ? h * 0.02 : kind === 'suit' || kind === 'butler' ? hip + h * 0.06 : hip;
	const flare = kind === 'dress' || kind === 'nightgown' || kind === 'coat' ? w * 0.55 : kind === 'overcoat' ? w * 0.3 : 0;
	const tailored = kind === 'suit' || kind === 'butler' || kind === 'overcoat';
	const vTop = -h - 8;
	const vDeep = kind === 'butler' ? -h * 0.5 : -h * 0.62;
	const d = `M${-w * 0.7} ${-h - 10} Q${-w - 14} ${-h - 4} ${-w} ${-h + 30} Q${-w - 6} ${-h + 60} ${-w * 0.8} ${hip} L${-w * 0.8 - flare} ${hem} L${w * 0.8 + flare} ${hem} L${w * 0.8} ${hip} Q${w + 6} ${-h + 60} ${w} ${-h + 30} Q${w + 14} ${-h - 4} ${w * 0.7} ${-h - 10} Q0 ${-h - 18} ${-w * 0.7} ${-h - 10}Z`;
	return (
		<g>
			{kind === 'butler' ? (
				// Tailcoat tails hang down beside the legs.
				<path d={`M${-w * 0.82} ${hip} L${-w * 0.78} ${h * 0.2} L${-w * 0.42} ${hip + 30} M${w * 0.82} ${hip} L${w * 0.78} ${h * 0.2} L${w * 0.42} ${hip + 30}`} fill={colors.cloth} {...ink} />
			) : null}
			<path d={d} fill={colors.cloth} {...ink} />
			{/* shade on the side away from the light (light comes from the right) */}
			<path d={`M${-w * 0.55} ${-h + 10} L${-w * 0.7} ${hip} L${-w * 0.7 - flare * 0.9} ${hem}`} fill="none" stroke={colors.clothShade} strokeWidth={34} opacity={0.85} />
			{kind === 'dress' || kind === 'nightgown' ? (
				<g fill="none" stroke={colors.clothShade} strokeLinecap="round">
					<path d={`M${-w * 0.3} ${hip + 10} L${-w * 0.45 - flare * 0.4} ${hem - 6}`} strokeWidth={7} />
					<path d={`M${w * 0.15} ${hip + 20} L${w * 0.2 + flare * 0.3} ${hem - 6}`} strokeWidth={7} />
					<path d={`M${-w * 0.8 - flare + 6} ${hem - 18} L${w * 0.8 + flare - 6} ${hem - 18}`} strokeWidth={14} opacity={0.8} />
					<path d={`M${-w * 0.7} ${hip} Q0 ${hip + 14} ${w * 0.7} ${hip}`} strokeWidth={9} />
				</g>
			) : null}
			{kind === 'sweater' ? <path d={`M${-w * 0.8} ${hip + 4} L${w * 0.8} ${hip + 4}`} stroke={colors.trim} strokeWidth={16} /> : null}
			{kind === 'shirt' || kind === 'coat' ? <path d={`M0 ${-h} L0 ${hem}`} stroke={C.ink} strokeWidth={4} /> : null}
			{tailored ? (
				<g>
					{/* white shirt front in the V of the lapels, then the lapels, then a tie or bow tie */}
					<path d={`M${-w * 0.42} ${vTop} L0 ${vDeep} L${w * 0.42} ${vTop}Z`} fill="#ece6d6" {...ink} strokeWidth={5} />
					<path d={`M${-w * 0.42} ${vTop} L${-w * 0.08} ${vDeep + 6} L${-w * 0.3} ${vTop + h * 0.2}Z M${w * 0.42} ${vTop} L${w * 0.08} ${vDeep + 6} L${w * 0.3} ${vTop + h * 0.2}Z`} fill={colors.clothShade} {...ink} strokeWidth={5} />
					{kind === 'butler' ? (
						<path d={`M0 ${vTop + 14} L${-26} ${vTop + 2} L${-26} ${vTop + 28} Z M0 ${vTop + 14} L${26} ${vTop + 2} L${26} ${vTop + 28} Z`} fill="#141113" {...ink} strokeWidth={4} />
					) : (
						<path d={`M-9 ${vTop + 6} L9 ${vTop + 6} L12 ${vDeep - 6} L0 ${vDeep + 8} L-12 ${vDeep - 6}Z`} fill={colors.trim} {...ink} strokeWidth={4} />
					)}
					{[0.0, 0.16].map((k) => <circle key={k} cx={w * 0.12} cy={vDeep + 30 + k * h} r={6} fill={C.ink} />)}
					<path d={`M${w * 0.06} ${vDeep + 10} L${w * 0.06} ${hem}`} stroke={C.ink} strokeWidth={4} />
				</g>
			) : (
				<path d={`M${-w * 0.35} ${-h - 6} Q0 ${-h + 26} ${w * 0.35} ${-h - 6}`} fill="none" stroke={colors.trim} strokeWidth={10} />
			)}
		</g>
	);
};

// The whole standing character. Wrap in <Boil> for the hand-drawn wobble.
export const Character: React.FC<CharacterProps & {x?: number; y?: number; scale?: number}> = (props) => {
	const {
		x = 0,
		y = 0,
		scale = 1,
		height = 620,
		build = 70,
		neckLength = 60,
		headTilt = 0,
		headSize = 1,
		jawOpen = 0,
		armAngles = [8, 4, 8, 4],
		armLength = 330,
		eyeState = 'open',
		pupils = [0, 0],
		head = 'oval',
		hair = 'none',
		clothes = 'shirt',
		teeth = false,
		mouth = 'line',
		eyeColor,
		fingers = 30,
		lean = 0,
		step,
	} = props;
	const extras: Extras = {brows: props.brows, glasses: props.glasses, mustache: props.mustache, mask: props.mask, hat: props.hat, sweat: props.sweat, glint: props.glint, back: props.back};
	// Walking: each foot lifts in turn and the body bobs; standing when step is left out.
	const lift = (k: number) => (step === undefined ? 0 : Math.max(0, Math.sin(step + (k > 0 ? Math.PI : 0))) * 34);
	const bob = step === undefined ? 0 : -Math.abs(Math.cos(step)) * 9;
	const rightArm = (
		<g transform={`translate(${build} ${-height + 14})`}>
			<Arm a1={-armAngles[2]} a2={-armAngles[3]} len={armLength} colors={{...DEFAULT_COLORS, ...props.colors}} sleeve={clothes !== 'nightgown'} fingers={fingers} mirror={1} hold={props.holdR} />
		</g>
	);
	const colors = {...DEFAULT_COLORS, ...props.colors};
	const torsoH = height * 0.6;
	const shoulderY = -height;
	const legTop = shoulderY + torsoH * 0.58; // the hips
	const neckTop = shoulderY - neckLength;
	const sleeve = clothes !== 'nightgown';
	const bend = headTilt * 0.6;
	const nx = Math.sin((bend * Math.PI) / 180) * neckLength;
	return (
		<g transform={`translate(${x} ${y}) scale(${scale}) rotate(${lean})`}>
			{/* contact shadow: feet stand on the floor */}
			<ellipse cx={0} cy={2} rx={build * 1.6} ry={22} fill="#000" opacity={0.35} />
			<g transform={`translate(0 ${bob})`}>
			{/* legs */}
			{[-1, 1].map((k) => (
				<g key={k}>
					<path d={`M${k * build * 0.35} ${legTop} L${k * build * 0.42} ${-8 - lift(k) - bob}`} stroke={C.ink} strokeWidth={34} strokeLinecap="round" />
					<path d={`M${k * build * 0.35} ${legTop} L${k * build * 0.42} ${-8 - lift(k) - bob}`} stroke={colors.legs} strokeWidth={20} strokeLinecap="round" />
					<ellipse cx={k * build * 0.5} cy={-4 - lift(k) - bob} rx={28} ry={13} fill="#231c16" {...ink} strokeWidth={5} />
				</g>
			))}
			<g transform={`translate(${-build} ${shoulderY + 14})`}>
				{props.noLeftArm ? null : <Arm a1={armAngles[0]} a2={armAngles[1]} len={armLength} colors={colors} sleeve={sleeve} fingers={fingers} mirror={1} hold={props.holdL} />}
			</g>
			{/* neck */}
			<path d={`M0 ${shoulderY + 10} Q${nx * 0.2} ${shoulderY - neckLength * 0.5} ${nx} ${neckTop}`} fill="none" stroke={C.ink} strokeWidth={40} strokeLinecap="round" />
			<path d={`M0 ${shoulderY + 10} Q${nx * 0.2} ${shoulderY - neckLength * 0.5} ${nx} ${neckTop}`} fill="none" stroke={colors.skin} strokeWidth={24} strokeLinecap="round" />
			<path d={`M6 ${shoulderY} Q${nx * 0.2 + 6} ${shoulderY - neckLength * 0.5} ${nx + 6} ${neckTop + 10}`} fill="none" stroke={colors.skinShade} strokeWidth={8} opacity={0.6} />
			<g transform={`translate(0 ${shoulderY + torsoH})`}>
				<Torso kind={clothes} w={build} h={torsoH} colors={colors} />
			</g>
			{props.rightOverHead || props.noRightArm ? null : rightArm}
			<g transform={`translate(${nx} ${neckTop + 14}) rotate(${headTilt})`}>
				<Head p={{head, headSize, jawOpen, eyeState, pupils, hair, teeth, mouth, colors, eyeColor, ...extras}} />
			</g>
			{props.rightOverHead && !props.noRightArm ? rightArm : null}
			</g>
		</g>
	);
};
