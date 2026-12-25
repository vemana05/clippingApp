import React from 'react';
import {AbsoluteFill, useCurrentFrame} from 'remotion';
import {Character} from '../rig/Character';
import type {CharacterProps} from '../rig/Character';
import {Frame} from '../fx/Frame';
import {Boil, Falloff, Glow, rand} from '../fx/Fx';
import {Kitchen} from '../sets/Kitchen';
import {Hallway} from '../sets/Hallway';
import {Caption} from '../ui/Caption';
import {jawFromVolume, lerp, pushIn, snap, sway} from '../motion/motion';
import {headPoint} from '../story/cast';
import {C, H, W} from '../style/palette';
import {depth, LIB, Library, Table} from './Library';
import {Bill, CandlestickPhone, Gun, HeldStacks, MoneyStack, PointingHand} from './props';
import {clamp, ease, look, mutter, num, str} from './common';
import type {Ctx, Opt, Shot} from './common';
import {NET_SHOTS} from './DeadNet';
import {FOLK_SHOTS} from './Folk';

// Any story told line by line, word for word: each section names a shot and its options, and the
// cast is described in the story file. Flashback sections are drawn in old-photo sepia.
// Python side: videotypes/reddit_story/screenplay.py.

export type Section = {role: string; line: string; start: number; end: number; shot: string; opt?: Opt; flash?: boolean; then?: Then | Then[]};
type Then = {shot: string; at: number; opt?: Opt};
export type Cue = {start: number; end: number; text: string; speaker: string};
export type ScreenplayProps = {
	title: string;
	cast: Record<string, CharacterProps>;
	sections: Section[];
	captions: Cue[];
	talk: {start: number; end: number; speaker: string}[];
	vol: number[];
	colors: Record<string, string>;
	card?: {title: string; sub?: string};
	cardStart: number;
	total: number;
};

export const DEMO_PLAY: ScreenplayProps = {title: 'demo', cast: {}, sections: [], captions: [], talk: [], vol: [], colors: {}, cardStart: 60, total: 90};


const person = (c: Ctx, id: string, x: number, y: number, over: Partial<CharacterProps> = {}, scale?: number) => (
	<Boil id="boil">
		<Character {...look(c, id, over)} x={x} y={y} scale={scale ?? depth(y)} />
	</Boil>
);
const headOf = (c: Ctx, id: string, x: number, y: number, over: Partial<CharacterProps> = {}, scale?: number) => headPoint({...c.cast[id], ...over}, x, y, scale ?? depth(y));

const morning = (
	<>
		<Glow x={900} y={760} r={760} strength={0.32} />
		<Falloff x={700} y={1000} r={1500} dark={0.42} />
	</>
);

// Where people stand in the library when they talk (so close-ups keep the same background).
const SPOT: Record<string, [number, number]> = {left: [320, 1740], right: [770, 1700]};

const SHOTS: Record<string, Shot> = {
	// --- the library (present) -------------------------------------------------------------
	two_shot: (c) => {
		const a = str(c.opt, 'left', 'valet');
		const b = str(c.opt, 'right', 'fordney');
		return {
			frame: {zoom: pushIn(c.lf, c.len, 1.02, 1.1), focus: [545, 1230], ...sway(c.f, 0.6)},
			body: (
				<>
					<Library />
					<Table />
					{person(c, a, SPOT.left[0], SPOT.left[1], {pupils: [0.8, 0], headTilt: 3})}
					{person(c, b, SPOT.right[0], SPOT.right[1], {pupils: [-0.8, 0], headTilt: -3, armAngles: [6, 2, 6, 2]})}
					{morning}
				</>
			),
		};
	},
	close: (c) => {
		const id = str(c.opt, 'who', 'fordney');
		const [x, y] = SPOT[str(c.opt, 'at', id === 'fordney' ? 'right' : 'left')];
		const turn = num(c.opt, 'snap', -1);
		const k = turn >= 0 ? snap(c.lf, Math.round(c.len * turn), 300, 12) : 0;
		const over: Partial<CharacterProps> = {
			brows: (k > 0.5 ? str(c.opt, 'brows_to', str(c.opt, 'brows', 'flat')) : str(c.opt, 'brows', 'flat')) as CharacterProps['brows'],
			pupils: [lerp(num(c.opt, 'lx', 0), num(c.opt, 'lx_to', num(c.opt, 'lx', 0)), k) + (c.opt.dart ? 0.5 * Math.sin(c.f / 6) : 0), num(c.opt, 'ly', 0)],
			headTilt: lerp(num(c.opt, 'tilt', 0), num(c.opt, 'tilt_to', num(c.opt, 'tilt', 0)), k) + 1.5 * Math.sin(c.f / 17),
			sweat: c.opt.sweat ? clamp(num(c.opt, 'sweat', 0) + 0.4 * c.u) : 0,
			glint: c.opt.glint ? clamp((c.u - num(c.opt, 'glint', 0.5)) * 4) : 0,
			eyeState: (str(c.opt, 'eyes', '') || undefined) as CharacterProps['eyeState'],
		};
		const hp = headOf(c, id, x, y, over);
		const z0 = num(c.opt, 'zoom', 2.3) * 1.3;
		return {
			frame: {zoom: pushIn(c.lf, c.len, z0, z0 * num(c.opt, 'push', 1.05)), focus: hp, target: [540, num(c.opt, 'ty', 780)], ...sway(c.f, 0.5)},
			body: (
				<>
					<Library />
					<Table />
					{person(c, id, x, y, over)}
					{morning}
				</>
			),
		};
	},
	wide: (c) => {
		const who = str(c.opt, 'who', 'fordney');
		const other = str(c.opt, 'other', 'valet');
		const k = ease(c.u);
		return {
			frame: {zoom: 1.22, focus: [lerp(330, 760, k), 1080], ...sway(c.f, 0.5)},
			body: (
				<>
					<Library />
					<Table />
					{person(c, other, 230, 1560, {pupils: [0.6, 0.2]})}
					{person(c, who, 760, 1640, {pupils: [lerp(-1, 1, k), -0.6], headTilt: lerp(-10, 10, k), brows: 'flat'})}
					{morning}
				</>
			),
		};
	},
	bill: (c) => {
		const reach = ease(c.u * 2.2);
		const sleeve = (c.cast[str(c.opt, 'who', 'fordney')]?.colors?.cloth as string) ?? '#7a6247';
		return {
			frame: {zoom: pushIn(c.lf, c.len, 2.2, 2.35), focus: [640, 1470], target: [540, 1080], ...sway(c.f, 0.4)},
			body: (
				<>
					<Library />
					<Bill x={660} y={1520} s={0.9} tilt={-8} />
					<Boil id="boilFront">
						<PointingHand x={lerp(560, 600, reach)} y={lerp(1060, 1360, reach)} angle={-14} sleeve={sleeve} />
					</Boil>
					{morning}
				</>
			),
		};
	},
	clock: (c) => ({
		frame: {zoom: pushIn(c.lf, c.len, 3.4, 3.6), focus: [230, 790], target: [540, 900], ...sway(c.f, 0.3)},
		body: (
			<>
				<Library clock={str(c.opt, 'time', '10:00')} />
				{morning}
			</>
		),
	}),

	// --- the kitchen (remembered) --------------------------------------------------------------
	kitchen_enter: (c) => {
		const who = str(c.opt, 'who', 'walker');
		const host = str(c.opt, 'host', 'valet');
		const k = ease(c.u / 0.6);
		const moving = c.u < 0.6;
		const turn = snap(c.lf, Math.round(c.len * 0.35), 280, 12);
		return {
			frame: {zoom: 1.05, focus: [lerp(420, 560, k), 1060], ...sway(c.f, 0.7)},
			body: (
				<>
					<Kitchen lighting="day" />
					{person(c, host, 800, 1520, {armAngles: [12, -6, 40 + 12 * Math.sin(c.f / 4), 70], pupils: [lerp(0.6, -1, turn), 0.2], headTilt: lerp(6, -6, turn), brows: turn > 0.5 ? 'raised' : 'flat'}, 0.95)}
					{person(c, who, lerp(-180, 330, k), 1600, {step: moving ? c.f / 3.2 : undefined, pupils: [0.8, 0], brows: 'worried', lean: moving ? 4 : 0}, 1.0)}
					<Glow x={540} y={380} r={700} strength={0.3} />
					<Falloff x={540} y={800} r={1600} dark={0.35} />
				</>
			),
		};
	},
	kitchen_talk: (c) => {
		const who = str(c.opt, 'who', 'walker');
		const host = str(c.opt, 'host', 'valet');
		const point = !!c.opt.point;
		const raise = snap(c.lf, Math.round(c.len * 0.15), 260, 12);
		const over: Partial<CharacterProps> = point
			? {armAngles: [lerp(10, 100, raise), lerp(4, -6, raise), 10, 4], pupils: [-0.9, -0.1], headTilt: -5, brows: 'flat', jawOpen: mutter(c.f, 2)}
			: {armAngles: [10, 4, lerp(10, 18, raise), lerp(4, -132, raise)], holdR: raise > 0.6 ? <PocketWatch /> : undefined, pupils: [0.2, 0.8], brows: 'worried', jawOpen: mutter(c.f, 1)};
		return {
			frame: {zoom: pushIn(c.lf, c.len, 1.45, 1.52), focus: [520, 1030], ...sway(c.f, 0.6)},
			body: (
				<>
					<Kitchen lighting="day" />
					{person(c, host, 820, 1560, {pupils: point ? [-1, -0.1] : [-1, 0], headTilt: point ? 0 : -4 + 3 * Math.sin(c.f / 7)}, 0.95)}
					{person(c, who, 360, 1620, over, 1.0)}
					<Glow x={540} y={380} r={700} strength={0.3} />
					<Falloff x={540} y={800} r={1600} dark={0.35} />
				</>
			),
		};
	},
	money_table: (c) => ({
		frame: {zoom: pushIn(c.lf, c.len, 2.5, 2.7), focus: [540, 1120], target: [540, 1000], ...sway(c.f, 0.4)},
		body: (
			<>
				<Library />
				<Table>
					<Stacks n={4} />
				</Table>
				{morning}
			</>
		),
	}),

	// --- the hall and the study door (remembered) ---------------------------------------------
	hall_walk: (c) => {
		const id = str(c.opt, 'who', 'valet');
		const stopAt = num(c.opt, 'stop', 0.75);
		const k = ease(c.u / stopAt);
		const walking = c.u < stopAt;
		const y = lerp(1240, 1640, k);
		const s = 0.47 + ((y - 1130) / 790) * 0.55;
		const heard = c.u > stopAt ? snap(c.lf, Math.round(c.len * stopAt), 300, 11) : 0;
		return {
			frame: {zoom: 1.08, focus: [540, lerp(1000, 1150, k)], ...sway(c.f, 0.7)},
			body: (
				<>
					<Hallway lighting="day" doorOpen={0} />
					{person(c, id, 540, y, {step: walking ? c.f / 3.4 : undefined, pupils: [lerp(0, 1, heard), 0], headTilt: lerp(0, 9, heard), brows: heard > 0.5 ? 'raised' : 'flat'}, s)}
					<Glow x={880} y={720} r={420} strength={0.35} />
					<Falloff x={540} y={900} r={1500} dark={0.45} />
				</>
			),
		};
	},
	door_listen: (c) => {
		const id = str(c.opt, 'who', 'valet');
		const lean = ease((c.u - 0.15) / 0.3);
		return {
			frame: {zoom: pushIn(c.lf, c.len, 1.12, 1.2), focus: [600, 1050], ...sway(c.f, 0.6)},
			body: (
				<>
					<StudyDoor open={0.12} />
					{person(c, id, lerp(330, 360, lean), 1640, {lean: lerp(0, 9, lean), headTilt: lerp(0, 16, lean), pupils: [1, 0.3], eyeState: lean > 0.8 ? 'closed' : undefined, brows: 'worried', armAngles: [10, 4, lerp(8, 30, lean), lerp(4, 120, lean)]}, 0.92)}
				</>
			),
		};
	},
	door_gap: (c) => {
		const push = !!c.opt.push;
		const open = push ? lerp(0.12, 0.32, ease((c.u - 0.25) / 0.5)) : 0.12;
		const shadow = !!c.opt.shadow;
		const sx = shadow ? lerp(-200, 260, ease((c.u - 0.15) / 0.6)) : -999;
		return {
			frame: {zoom: pushIn(c.lf, c.len, 2.0, 2.15), focus: [690, 1240], target: [540, 960], ...sway(c.f, 0.5)},
			body: (
				<>
					<StudyDoor open={open} shadowX={sx} />
					{push ? (
						<Boil id="boilFront">
							<g transform={`translate(${lerp(500, 612 + 300 * open - 150, ease((c.u - 0.1) / 0.3))} 1210) rotate(-90)`}>
								<path d="M-30 40 L-30 -200 L34 -200 L34 40Z" fill={str(c.opt, 'sleeve', '#17151a')} stroke={C.ink} strokeWidth={7} />
								<path d="M-26 40 Q-34 90 -20 120 L22 120 Q36 90 30 40Z" fill={(c.cast[str(c.opt, 'who', 'valet')]?.colors?.skin as string) ?? C.skin} stroke={C.ink} strokeWidth={7} />
								{[-14, -2, 10, 22].map((x) => <rect key={x} x={x - 6} y={110} width={12} height={34} rx={6} fill={(c.cast[str(c.opt, 'who', 'valet')]?.colors?.skin as string) ?? C.skin} stroke={C.ink} strokeWidth={5} />)}
							</g>
						</Boil>
					) : null}
				</>
			),
		};
	},
	peek: (c) => {
		const id = str(c.opt, 'who', 'thief');
		const t = c.lf / 30;
		// Hesitating: looks one way, the other, back. The gun hangs in his hand.
		const lookX = Math.sin(t * 1.7) > 0 ? 0.9 : -0.9;
		return {
			frame: {zoom: pushIn(c.lf, c.len, 1.75, 1.85), focus: [300, 1010], target: [400, 960], ...sway(c.f, 0.4), dx: lerp(-30, 0, ease(c.u * 2)) + sway(c.f, 0.4).dx},
			body: (
				<>
					<Library dust={false} />
					{person(c, id, 290, 1280, {pupils: [lookX, 0.1], headTilt: lookX * 6, brows: 'narrow', armAngles: [8, 2, 16, -34], holdR: <g transform="scale(1.6)"><Gun /></g>})}
					<Table />
					{morning}
				</>
			),
			// The edge of the door the valet is peering around, close to the camera.
			over: <DoorEdge open={lerp(0.85, 1, ease(c.u * 1.5))} />,
		};
	},
	thief_table: (c) => {
		const id = str(c.opt, 'who', 'thief');
		const n = 4;
		const taken = Math.min(n, Math.floor(clamp((c.u - 0.15) / 0.7) * n + (c.u > 0.15 ? 1 : 0)));
		const reach = 0.5 + 0.5 * Math.sin((c.u - 0.15) * n * Math.PI * 2 / 0.7);
		return {
			frame: {zoom: pushIn(c.lf, c.len, 1.55, 1.62), focus: [540, 1040], ...sway(c.f, 0.5)},
			body: (
				<>
					<Library />
					{person(c, id, 540, 1300, {pupils: [0, 0.8], brows: 'narrow', headTilt: 4 * Math.sin(c.f / 9), armAngles: [lerp(-10, -34, reach), lerp(-20, -50, reach), 14, -10], holdL: taken ? <HeldStacks n={taken} /> : undefined, holdR: <Gun />})}
					<Table>
						<Stacks n={n} taken={taken} />
					</Table>
					{morning}
				</>
			),
		};
	},
	thief_window: (c) => {
		const id = str(c.opt, 'who', 'thief');
		const w = LIB.window;
		const u = c.u;
		const walk = ease(u / 0.32);
		const open = ease((u - 0.32) / 0.14);
		const climb = ease((u - 0.48) / 0.12);
		const out = u > 0.62;
		const drop = ease((u - 0.62) / 0.08);
		const x = lerp(640, (w.x0 + w.x1) / 2, walk);
		const y = lerp(1300, LIB.floorY + 10, walk);
		const body = {back: true, pupils: [0, 0] as [number, number], holdL: <HeldStacks n={4} />, holdR: <Gun />};
		const arms: [number, number, number, number] = open > 0 && open < 1 ? [150, 10, 150, 10] : [10, 4, 14, -6];
		return {
			frame: {zoom: pushIn(c.lf, c.len, 1.5, 1.6), focus: [820, 940], ...sway(c.f, 0.5)},
			body: (
				<>
					<Library windowOpen={open} curtain={out ? 1 : open * 0.4} />
					<defs>
						<clipPath id="windowGap">
							<rect x={w.x0 + 8} y={w.y0} width={w.x1 - w.x0 - 16} height={w.y1 - w.y0} />
						</clipPath>
					</defs>
					{!out ? (
						<g transform={`translate(${x} ${y - 230 * climb}) scale(1 ${1 - 0.22 * climb}) translate(${-x} ${-y})`}>
							{person(c, id, x, y, {...body, step: u < 0.32 ? c.f / 3.4 : undefined, armAngles: arms}, depth(y) * (1 - 0.1 * climb))}
						</g>
					) : drop < 1 ? (
						<g clipPath="url(#windowGap)">{person(c, id, x, y - 230 + 520 * drop, {...body, armAngles: [150, 10, 150, 10]}, depth(y) * 0.85)}</g>
					) : null}
					{morning}
				</>
			),
		};
	},
	phone: (c) => {
		// Close on the call: the candlestick's mouthpiece in front of his mouth, the earpiece held to his ear.
		const id = str(c.opt, 'who', 'valet');
		const x = 540;
		const y = 1720;
		const s = 0.95;
		const over: Partial<CharacterProps> = {jawOpen: mutter(c.f, 3) * 0.6, noRightArm: true, noLeftArm: true, pupils: [-0.5, 0.4], brows: 'worried', headTilt: 4 + 2 * Math.sin(c.f / 13)};
		const hp = headOf(c, id, x, y, over, s);
		const P = c.cast[id] ?? {};
		const build = (P.build ?? 70) * s;
		const sh: [number, number] = [x + build, y - (P.height ?? 600) * s + 14 * s];
		const hand: [number, number] = [hp[0] + 66 * s, hp[1] + 12 * s];
		const elbow: [number, number] = [hand[0] + 120 * s, sh[1] + 70 * s];
		const sleeve = (P.colors?.cloth as string) ?? '#1b1a20';
		const skin = (P.colors?.skin as string) ?? C.skin;
		const arm = `M${sh[0]} ${sh[1]} L${elbow[0]} ${elbow[1]} L${hand[0] + 14} ${hand[1] + 30}`;
		// The other hand holds the candlestick by its stem, in front of his chest.
		const ps = 0.8;
		const base: [number, number] = [hp[0] - 40 * s, hp[1] + 96 * s + 206 * ps];
		const grip: [number, number] = [base[0], base[1] - 95 * ps];
		const shL: [number, number] = [x - build, sh[1]];
		const elbowL: [number, number] = [shL[0] - 30 * s, grip[1] + 150 * s];
		const armL = `M${shL[0]} ${shL[1]} L${elbowL[0]} ${elbowL[1]} L${grip[0] - 4} ${grip[1] + 22}`;
		return {
			frame: {zoom: pushIn(c.lf, c.len, 2.5, 2.62), focus: [hp[0] + 30, hp[1] + 60], target: [540, 820], ...sway(c.f, 0.5)},
			body: (
				<>
					<Hallway lighting="day" doorOpen={0.12} />
					{person(c, id, x, y, over, s)}
					<Boil id="boil">
						<path d={armL} fill="none" stroke={C.ink} strokeWidth={44} strokeLinejoin="round" strokeLinecap="round" />
						<path d={armL} fill="none" stroke={sleeve} strokeWidth={30} strokeLinejoin="round" strokeLinecap="round" />
						<CandlestickPhone x={base[0]} y={base[1]} s={ps} />
						<g transform={`translate(${grip[0]} ${grip[1]})`}>
							<path d="M-24 -18 Q-30 14 -18 26 L20 26 Q30 10 24 -18Z" fill={skin} stroke={C.ink} strokeWidth={6} strokeLinejoin="round" />
							{[-10, 0, 10].map((k) => <path key={k} d={`M-22 ${k} l40 0`} stroke={C.ink} strokeWidth={4} strokeLinecap="round" />)}
						</g>
						<path d={arm} fill="none" stroke={C.ink} strokeWidth={44} strokeLinejoin="round" strokeLinecap="round" />
						<path d={arm} fill="none" stroke={sleeve} strokeWidth={30} strokeLinejoin="round" strokeLinecap="round" />
						<g transform={`translate(${hand[0]} ${hand[1]})`}>
							<rect x={-12} y={-44} width={26} height={78} rx={9} fill="#26231f" stroke={C.ink} strokeWidth={5} />
							<ellipse cx={-6} cy={-46} rx={14} ry={22} fill="#1c1a19" stroke={C.ink} strokeWidth={5} />
							<path d="M-16 -6 Q-22 30 -4 40 L30 40 Q40 10 28 -10Z" fill={skin} stroke={C.ink} strokeWidth={6} strokeLinejoin="round" />
							{[-2, 10, 20].map((k) => <path key={k} d={`M${k} -8 l-16 6`} stroke={C.ink} strokeWidth={4} strokeLinecap="round" />)}
							<path d="M14 40 Q20 90 -10 120" fill="none" stroke="#1c1a19" strokeWidth={5} />
						</g>
					</Boil>
					<Glow x={880} y={720} r={420} strength={0.35} />
					<Falloff x={540} y={900} r={1500} dark={0.4} />
				</>
			),
		};
	},
	// --- other stories' sets (DeadNet.tsx) ---
	...NET_SHOTS,
	...FOLK_SHOTS,
};

const PocketWatch: React.FC = () => (
	<g transform="translate(0 40)">
		<path d="M0 -30 Q-30 -60 -50 -90" fill="none" stroke="#c9a54a" strokeWidth={4} />
		<circle cx={0} cy={0} r={26} fill="#c9a54a" stroke={C.ink} strokeWidth={5} />
		<circle cx={0} cy={0} r={18} fill="#efe8d6" stroke={C.ink} strokeWidth={3} />
		<path d="M0 0 L0 -12 M0 0 L9 4" stroke={C.ink} strokeWidth={3} strokeLinecap="round" />
	</g>
);

const STACKS: [number, number, number][] = [[470, 1150, -6], [560, 1162, 4], [610, 1138, 10], [500, 1128, -2]];
const Stacks: React.FC<{n: number; taken?: number}> = ({n, taken = 0}) => (
	<Boil id="boil">
		{STACKS.slice(0, n).map(([x, y, t], i) => (i >= taken ? <MoneyStack key={i} x={x} y={y} s={0.72} tilt={t} value={i % 2 ? '10' : '20'} /> : null))}
	</Boil>
);

// A wall with the study door in it; the door stands slightly open with light in the gap.
// shadowX moves a shadow across the light on the floor (someone moving about inside).
const StudyDoor: React.FC<{open: number; shadowX?: number}> = ({open, shadowX = -999}) => {
	const d = {x0: 560, x1: 860, y0: 560, y1: 1500};
	const gap = (d.x1 - d.x0) * open;
	return (
		<g>
			<Boil id="boilBack">
				<rect x={-200} y={-200} width={W + 400} height={1500 + 200} fill="#5d5a3c" />
				{Array.from({length: 22}, (_, i) => <path key={i} d={`M${-200 + i * 70} 300 L${-200 + i * 70} 1180`} stroke="#545236" strokeWidth={20} />)}
				<rect x={-200} y={1180} width={W + 400} height={320} fill="#4d3420" stroke={C.ink} strokeWidth={6} />
				<rect x={-200} y={1500} width={W + 400} height={H} fill="#6b4a2b" stroke={C.ink} strokeWidth={6} />
				{Array.from({length: 9}, (_, i) => <path key={i} d={`M${-200 + i * 180} 1500 L${-400 + i * 230} ${H}`} stroke="#4d3420" strokeWidth={5} />)}
				{/* the room beyond the gap is bright with morning light */}
				<rect x={d.x0} y={d.y0} width={d.x1 - d.x0} height={d.y1 - d.y0} fill="#e9dcb0" />
				<path d={`M${d.x0} ${d.y1} L${d.x0 + gap} ${d.y1} L${d.x0 + gap + 160 + 300 * open} ${H} L${d.x0 - 60} ${H}Z`} fill="#f3e2b0" opacity={0.55} />
				<g clipPath="url(#doorLight)">
					<ellipse cx={d.x0 + shadowX} cy={d.y1 + 120} rx={90} ry={200} fill="#1b140e" opacity={0.55} />
				</g>
				<defs>
					<clipPath id="doorLight">
						<path d={`M${d.x0} ${d.y0} L${d.x0 + gap} ${d.y0} L${d.x0 + gap} ${d.y1} L${d.x0 + gap + 160 + 300 * open} ${H} L${d.x0 - 60} ${H} L${d.x0} ${d.y1}Z`} />
					</clipPath>
				</defs>
				<path d={`M${d.x0 + gap} ${d.y0} L${d.x1} ${d.y0} L${d.x1} ${d.y1} L${d.x0 + gap} ${d.y1}Z`} fill="#6b4a2b" stroke={C.ink} strokeWidth={6} />
				{[0.22, 0.6].map((k) => <rect key={k} x={d.x0 + gap + 34} y={d.y0 + (d.y1 - d.y0) * k} width={Math.max(10, d.x1 - d.x0 - gap - 68)} height={(d.y1 - d.y0) * 0.3} fill="none" stroke="#4d3420" strokeWidth={8} />)}
				<circle cx={d.x0 + gap + 36} cy={1060} r={14} fill="#c9a54a" stroke={C.ink} strokeWidth={4} />
				<path d={`M${d.x0 - 26} ${d.y1} L${d.x0 - 26} ${d.y0 - 26} L${d.x1 + 26} ${d.y0 - 26} L${d.x1 + 26} ${d.y1}`} fill="none" stroke="#3a2616" strokeWidth={30} />
			</Boil>
		</g>
	);
};

// Screen-space edge of the door, filling the right of the frame (the valet peering around it).
const DoorEdge: React.FC<{open: number}> = ({open}) => {
	const x = lerp(700, 790, open);
	return (
		<svg width={W} height={H} style={{position: 'absolute', inset: 0}}>
			<rect x={x} y={-20} width={W - x + 20} height={H + 40} fill="#3e2816" stroke={C.ink} strokeWidth={10} />
			<rect x={x + 60} y={200} width={W - x - 40} height={640} fill="none" stroke="#2a1a10" strokeWidth={14} />
			<rect x={x + 60} y={980} width={W - x - 40} height={640} fill="none" stroke="#2a1a10" strokeWidth={14} />
			<rect x={x} y={-20} width={34} height={H + 40} fill="#5a3a22" stroke={C.ink} strokeWidth={8} />
			<rect x={0} y={0} width={140} height={H} fill="#120d09" opacity={0.75} />
		</svg>
	);
};

// A name that won't come through: the picture tears and the caption is a black bar.
const Static: React.FC<{f: number}> = ({f}) => (
	<AbsoluteFill style={{pointerEvents: 'none'}}>
		{Array.from({length: 14}, (_, i) => {
			const y = rand(Math.floor(f / 2), i, 3) * H;
			const h = 6 + rand(f, i, 4) * 60;
			return <div key={i} style={{position: 'absolute', left: 0, right: 0, top: y, height: h, background: i % 3 ? 'rgba(255,255,255,0.22)' : 'rgba(0,0,0,0.6)', transform: `translateX(${(rand(f, i) - 0.5) * 120}px)`}} />;
		})}
		<AbsoluteFill style={{background: 'rgba(200,210,220,0.08)', mixBlendMode: 'screen'}} />
	</AbsoluteFill>
);
const SepiaFlash: React.FC<{k: number}> = ({k}) => (k > 0 ? <AbsoluteFill style={{background: '#fff6dc', opacity: k}} /> : null);

const Card: React.FC<{f: number; title: string; sub?: string}> = ({f, title, sub}) => {
	const k = snap(f, 0, 360, 12);
	const k2 = snap(f, 10, 300, 12);
	const font = '"Arial Rounded MT Bold", "Arial Black", Arial, sans-serif';
	return (
		<AbsoluteFill style={{background: 'radial-gradient(circle at 50% 40%, #2a2016 0%, #0e0a07 75%)', alignItems: 'center', justifyContent: 'center', gap: 60}}>
			<div style={{fontFamily: font, fontWeight: 900, fontSize: 124, lineHeight: 1.02, textAlign: 'center', color: '#f4f1e8', WebkitTextStroke: '5px #120d09', textShadow: '0 8px 0 #120d09', transform: `scale(${0.5 + 0.5 * k})`, width: 960}}>
				{title.split(' ').map((w, i, all) => (
					<span key={i} style={{color: i >= all.length - 2 ? '#e0353b' : undefined}}>{w} </span>
				))}
			</div>
			{sub ? <div style={{fontFamily: font, fontWeight: 900, fontSize: 56, color: '#e9e2cc', opacity: k2, transform: `translateY(${(1 - k2) * 40}px)`}}>{sub}</div> : null}
		</AbsoluteFill>
	);
};

export const Screenplay: React.FC<ScreenplayProps> = (props) => {
	const f = useCurrentFrame();
	const {sections, captions, talk, vol, cardStart, cast, colors} = props;
	if (f >= cardStart || !sections.length) {
		return props.card ? <Card f={f - cardStart} title={props.card.title} sub={props.card.sub} /> : <AbsoluteFill style={{background: '#0e0a07'}} />;
	}
	const i = Math.max(0, sections.findIndex((x) => f >= x.start && f < x.end));
	const sec = sections[i];
	const end = Math.min(sec.end, cardStart);
	let shot = sec.shot;
	let opt = sec.opt ?? {};
	let start = sec.start;
	// Cuts inside a line (on a word), in order.
	for (const t of sec.then ? (Array.isArray(sec.then) ? sec.then : [sec.then]) : []) {
		if (f >= sec.start + (end - sec.start) * t.at) {
			start = Math.round(sec.start + (end - sec.start) * t.at);
			shot = t.shot;
			opt = t.opt ?? {};
		}
	}
	const len = Math.max(1, end - start);
	const lf = f - start;
	const speaking = talk.find((t) => f >= t.start && f < t.end)?.speaker ?? 'narrator';
	const c: Ctx = {f, lf, len, u: lf / len, opt, cast, speaking, v: vol[f] ?? 0};
	const draw = SHOTS[shot] ?? SHOTS.two_shot;
	const {frame, body, over} = draw(c);
	const cue = captions.find((x) => f >= x.start && f < x.end);
	// Flashbacks: old-photo sepia with a flicker, and a white flash when the memory starts or ends.
	const flash = !!sec.flash;
	const prev = sections[i - 1];
	const edge = i > 0 && !!prev?.flash !== flash ? 1 - clamp((f - sec.start) / 7) : 0;
	const flicker = flash ? 0.94 + 0.06 * rand(Math.floor(f / 2), 5) : 1;
	return (
		<AbsoluteFill>
			<AbsoluteFill style={flash ? {filter: `sepia(0.85) saturate(0.75) contrast(1.06) brightness(${flicker})`} : undefined}>
				<Frame {...frame} overlay={over}>
					{body}
				</Frame>
				{flash ? <AbsoluteFill style={{boxShadow: 'inset 0 0 220px 60px rgba(30,18,8,0.75)'}} /> : null}
			</AbsoluteFill>
			<SepiaFlash k={edge * 0.85} />
			{speaking === 'static' ? <Static f={f} /> : null}
			{cue ? <Caption text={cue.text.replace(/\(REDACTED\)/g, '█████')} color={colors[cue.speaker] ?? colors.narrator ?? '#f4f1e8'} /> : null}
		</AbsoluteFill>
	);
};

// Every shot this composition knows (screenplay.py checks story files against this list).
export const SHOT_NAMES = Object.keys(SHOTS);
