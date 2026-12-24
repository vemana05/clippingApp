import React from 'react';
import {useCurrentFrame} from 'remotion';
import {Character} from '../rig/Character';
import type {CharacterProps} from '../rig/Character';
import {Frame} from '../fx/Frame';
import {Boil, Falloff, Glow} from '../fx/Fx';
import {Bedroom, ROOM} from '../sets/Bedroom';
import {Kitchen} from '../sets/Kitchen';
import {Hands} from '../ui/Hands';
import {Caption} from '../ui/Caption';
import {EndCard} from '../ui/EndCard';
import {AsleepBeside, BigHead, Cat, Darken, HushHand, Note, UnderDoor, UpsideDown, WindowEscape, silhouette} from '../shots/Shots';
import {blinking, jawFromVolume, lerp, pushIn, snap, sway} from '../motion/motion';
import {creatureOf, headPoint, protectorOf, seeded} from './cast';
import type {StoryInfo} from './cast';

// One horror short. The Python side (videotypes/reddit_story/kit.py) sends the story, the frame
// where each line starts, the captions with their speakers, and the dialogue volume per frame.

export type Section = {role: string; line: string; start: number; end: number};
export type Cue = {start: number; end: number; text: string; speaker: string};
export type StoryProps = {
	story: StoryInfo;
	sections: Section[];
	captions: Cue[];
	talk: {start: number; end: number; speaker: string}[]; // who is speaking when
	vol: number[]; // dialogue loudness per frame, 0..1
	cardStart: number;
	total: number;
};

export const DEMO: StoryProps = {
	story: {title: 'demo', who: 'mom', creature: 'llorona', entry: 'window', twist: 'protector_turn', time: '1:14'},
	sections: [],
	captions: [],
	talk: [],
	vol: [],
	cardStart: 60,
	total: 130,
};

const CAPTION_COLORS: Record<string, string> = {narrator: '#f4f1e8', creature: '#bfe9c4'};
const PROTECTOR_COLOR = '#f5d547';

type Ctx = {
	f: number; // absolute frame
	lf: number; // frame inside this line
	len: number;
	u: number; // 0..1 through this line
	line: string;
	s: StoryInfo;
	P: CharacterProps;
	M: CharacterProps;
	jawP: number;
	jawM: number;
	sleeve: string;
};

const night = (c: Ctx) => ({lamp: <Glow x={ROOM.lamp[0]} y={ROOM.lamp[1] - 90} r={520} strength={0.55} />, dark: <Falloff x={ROOM.lamp[0] + 160} y={ROOM.lamp[1] - 200} r={1500} dark={0.66} salt={c.f % 7 === 0 ? 2 : 1} />});

// Protector sitting in the armchair beside the bed.
const inChair = (P: CharacterProps, over: Partial<CharacterProps> = {}) => {
	const scale = 0.85;
	const h = P.height ?? 560;
	return (
		<Boil id="boil">
			<Character {...P} {...over} armAngles={[20, -50, 20, -50]} x={ROOM.chair.x} y={ROOM.chair.seatY + 0.652 * h * scale} scale={scale} />
		</Boil>
	);
};
const chairHead = (P: CharacterProps, over: Partial<CharacterProps> = {}): [number, number] => {
	const scale = 0.85;
	const h = P.height ?? 560;
	return headPoint({...P, ...over}, ROOM.chair.x, ROOM.chair.seatY + 0.652 * h * scale, scale);
};

const entryFocus = (s: StoryInfo): [number, number] =>
	s.entry === 'window' ? [(ROOM.window.x0 + ROOM.window.x1) / 2, (ROOM.window.y0 + ROOM.window.y1) / 2] : [(ROOM.door.x0 + ROOM.door.x1) / 2, 900];

// Something outside the entry before it gets in: never inside the room, never through a shut door.
const outside = (c: Ctx, near: number) => {
	const {s, M} = c;
	if (s.entry === 'window') {
		const w = ROOM.window;
		return {inWindow: <g opacity={0.8 + 0.2 * near}><Character {...silhouette(M)} x={(w.x0 + w.x1) / 2 + 40} y={w.y1 + 420} scale={0.55 + 0.25 * near} /></g>};
	}
	return {inDoor: null, under: <UnderDoor x0={ROOM.door.x0} x1={ROOM.door.x1} y={ROOM.floorY} feet={near > 0.3 ? 1 : 0} light={0.6} />};
};

const shotFor = (role: string, c: Ctx): {frame: Omit<React.ComponentProps<typeof Frame>, 'children' | 'overlay'>; body: React.ReactNode} => {
	const {s, P, M, lf, len, u, f} = c;
	const hand = s.entry === 'window';
	const sw = sway(f, 0.8);
	const n = night(c);
	const clock = s.time;
	const knock = /knock|bang|pound/i.test(c.line);
	const hit = knock || /tap|creak|step|scrap|claw/i.test(c.line) ? snap(lf, Math.round(len * 0.25), 520, 9) : 1;
	const bed = s.sleeps === 'bed';
	// Where the protector is: in the chair, or (bed) lying beside you asleep / sitting up once awake.
	const seat = (over: Partial<CharacterProps> = {}) =>
		!bed ? inChair(P, over) : over.eyeState === 'closed' ? <AsleepBeside p={P} /> : (
			<>
				{inChair(P, over)}
				<Boil id="boil"><path d="M600 1400 Q760 1350 1100 1380 L1100 1760 L580 1760Z" fill="#7a5c4e" stroke="#1b140e" strokeWidth={8} strokeLinejoin="round" /></Boil>
			</>
		);
	const head = (over: Partial<CharacterProps>): [number, number] => (bed && over.eyeState === 'closed' ? [820, 1460] : chairHead(P, over));
	// The pet: on the bed, then it jumps down and sits facing the door, watching.
	const door = ROOM.door;
	const catAtDoor = <Cat x={(door.x0 + door.x1) / 2 + 20} y={door.y1 - 4} scale={0.72} tail={Math.sin(f / 11)} color="#4a433d" />;
	const catLeaving = () => {
		if (lf < len * 0.3) return <Cat x={560} y={1730} scale={0.9} tail={Math.sin(f / 9)} color="#4a433d" />;
		const k = Math.min(1, (lf - len * 0.3) / (len * 0.18));
		if (k < 1) {
			const x = lerp(560, (door.x0 + door.x1) / 2 + 20, k);
			const y = lerp(1700, door.y1 - 30, k) - Math.sin(k * Math.PI) * 260;
			return <Cat x={x} y={y} scale={lerp(0.9, 0.72, k)} pose="leap" color="#4a433d" />;
		}
		return catAtDoor;
	};
	const pet = (role: string) => (s.pet !== 'cat' ? null : role === 'first_sign' ? catLeaving() : catAtDoor);
	switch (role) {
		case 'hook':
		case 'rule': {
			const x = 540;
			const y = 1560;
			const scale = 1.05;
			const tilt = role === 'rule' ? 6 : 0;
			const body = (
				<>
					<Kitchen lighting="day" inRoom={<Boil id="boil"><Character {...P} headTilt={tilt} jawOpen={c.jawP} eyeState={blinking(lf, [Math.round(len * 0.6)]) ? 'closed' : P.eyeState} armAngles={role === 'hook' ? [10, 0, 150, 30] : [12, -10, 12, -10]} x={x} y={y} scale={scale} /></Boil>} />
					<Glow x={540} y={380} r={700} strength={0.35} />
					<Falloff x={540} y={700} r={1700} dark={0.45} />
				</>
			);
			if (role === 'hook') return {frame: {zoom: pushIn(lf, len, 1.0, 1.06), focus: [540, 900], ...sw}, body};
			const hp = headPoint({...P, headTilt: tilt}, x, y, scale);
			return {frame: {zoom: pushIn(lf, len, 2.3, 2.42), focus: hp, target: [540, 760], ...sw}, body};
		}
		case 'first_sign':
		case 'step1':
		case 'mimic':
		case 'step2': {
			const near = role === 'first_sign' ? 0 : role === 'step1' ? 0.25 : role === 'mimic' ? 0.5 : 0.85;
			const o = outside(c, near);
			const scratch = role === 'step2' && /scrap|scratch|claw/i.test(c.line) && s.entry !== 'window';
			const zoomBase = role === 'first_sign' ? 1.0 : role === 'step1' ? 1.35 : role === 'mimic' ? 1.6 : 1.9;
			const shake = knock || role === 'step2' ? (1 - hit) * 14 * Math.sin(lf * 2.1) : 0;
			return {
				frame: {zoom: pushIn(lf, len, zoomBase, zoomBase * 1.06), focus: role === 'first_sign' ? [540, 1000] : entryFocus(s), target: role === 'first_sign' ? undefined : [540, 900], dx: sw.dx + shake, dy: sw.dy, rotate: sw.rotate},
				body: (
					<>
						<Bedroom chair={!bed} lighting="night" clock={clock} inWindow={o.inWindow} inChair={seat({eyeState: 'closed', headTilt: 16})} />
						{o.under}
						{pet(role)}
						{scratch ? <path d={`M330 ${800 + 0} l40 ${200 * (1 - hit) + 40} M360 790 l40 ${220 * (1 - hit) + 40} M390 800 l40 ${200 * (1 - hit) + 40}`} stroke="#1a120c" strokeWidth={7} opacity={0.8} /> : null}
						{n.lamp}
						{n.dark}
						{role === 'first_sign' ? <Hands pose="hold" shake={0} /> : role === 'step2' ? <Hands pose="raised" shake={Math.sin(f * 1.9) * 4} /> : null}
					</>
				),
			};
		}
		case 'asleep':
		case 'wake': {
			const closed = {eyeState: 'closed' as const, headTilt: 16};
			const shakeP = role === 'wake' ? Math.sin(lf * 0.9) * 3 : 0;
			const body = (
				<>
					<Bedroom chair={!bed} lighting="night" clock={clock} inChair={<g transform={`translate(${shakeP} 0)`}>{seat(closed)}</g>} />
					{n.lamp}
					{n.dark}
					{role === 'wake' ? <g transform={bed ? 'translate(-120 190)' : undefined}><Hands pose="reach" shake={Math.sin(lf * 0.9) * 10} /></g> : null}
				</>
			);
			if (role === 'asleep') return {frame: {zoom: pushIn(lf, len, 1.15, 1.25), focus: [760, 1250], target: [600, 1000], ...sw}, body};
			if (bed) return {frame: {zoom: pushIn(lf, len, 1.2, 1.28), focus: [760, 1300], target: [600, 1000], ...sw}, body};
			return {frame: {zoom: pushIn(lf, len, 2.0, 2.1), focus: head(closed), target: [540, 800], ...sw}, body};
		}
		case 'knob': {
			// The knob (or latch) turns by itself: slow, then a jerk. Nothing opens yet.
			const turn = -55 * Math.min(1, u * 1.4) + (u > 0.7 ? -10 * snap(lf, Math.round(len * 0.7)) : 0);
			const focus: [number, number] = hand ? [(ROOM.window.x0 + ROOM.window.x1) / 2, (ROOM.window.y0 + ROOM.window.y1) / 2 - 10] : ROOM.door.knob;
			const o = outside(c, 1);
			return {
				frame: {zoom: pushIn(lf, len, 3.2, 3.5), focus, target: [540, 900], dx: sw.dx * 0.5 + (hand ? Math.sin(lf * 3) * 2 : 0), dy: sw.dy * 0.5},
				body: (
					<>
						<Bedroom chair={!bed} lighting="night" knobTurn={hand ? 0 : turn} windowOpen={0} inWindow={o.inWindow} inChair={seat({eyeState: 'closed', headTilt: 16})} />
						{o.under}
						{n.lamp}
						{n.dark}
					</>
				),
			};
		}
		case 'grab':
		case 'whisper': {
			const turn = role === 'grab' ? lerp(16, -6, snap(lf, 4)) : -6;
			const over = {eyeState: 'wide' as const, headTilt: turn, jawOpen: c.jawP, pupils: [0.6, 0] as [number, number]};
			return {
				frame: {zoom: pushIn(lf, len, 2.2, 2.35), focus: chairHead(P, over), target: [540, 780], ...sw},
				body: (
					<>
						<Bedroom chair={!bed} lighting="night" clock={clock} inChair={seat(over)} />
						{n.lamp}
						{n.dark}
					</>
				),
			};
		}
		case 'hush': {
			const over = {eyeState: 'wide' as const, headTilt: -6, pupils: [0.6, 0] as [number, number]};
			return {
				frame: {zoom: 1.5, focus: [420, 900], target: [540, 760], ...sw},
				body: (
					<>
						<Bedroom chair={!bed} lighting="night" clock={clock} inChair={seat(over)} />
						{n.lamp}
						{n.dark}
						<Darken on={0.15} />
						<HushHand p={P} cover={snap(lf, 3, 420, 13)} />
					</>
				),
			};
		}
		case 'enters': {
			// Holds still in the opening, then the head snaps toward you (overshoot, settle).
			const k = snap(lf, Math.round(len * 0.45));
			if (s.entry === 'window') {
				const w = ROOM.window;
				return {
					frame: {zoom: pushIn(lf, len, 1.5, 1.6), focus: entryFocus(s), target: [540, 900], ...sw},
					body: (
						<>
							<Bedroom chair={!bed} lighting="night" windowOpen={1} inWindow={<Boil id="boil"><Character {...M} headTilt={lerp(30, -8, k)} armAngles={[150, 20, 150, 20]} x={(w.x0 + w.x1) / 2} y={w.y1 + 560} scale={0.62} /></Boil>} inChair={seat({eyeState: 'wide', headTilt: -6})} />
							{n.lamp}
							{n.dark}
						</>
					),
				};
			}
			const d = ROOM.door;
			return {
				frame: {zoom: pushIn(lf, len, 1.35, 1.45), focus: [(d.x0 + d.x1) / 2, 900], target: [540, 960], ...sw},
				body: (
					<>
						<Bedroom
							chair={!bed}
							lighting="night"
							doorOpen={0.15 + 0.65 * snap(lf, 0, 200, 16)}
							inDoor={<Boil id="boil"><Character {...M} headTilt={lerp(28, -10, k)} x={(d.x0 + d.x1) / 2} y={d.y1 - 2} scale={0.6} /></Boil>}
							inChair={seat({eyeState: 'wide', headTilt: -6})}
						/>
						{n.lamp}
						{n.dark}
					</>
				),
			};
		}
		case 'close': {
			if (s.close_shot === 'window_escape') return {frame: {zoom: 1, focus: [540, 960]}, body: <WindowEscape f={f} lf={lf} len={len} figure={M} />};
			// Upside down: the neck bends over the bed until its face is right over yours.
			const drop = 0.25 + 0.75 * snap(lf, Math.round(len * 0.3), 140, 14);
			return {
				frame: {zoom: 1.0, focus: [540, 960], ...sway(f, 0.4)},
				body: (
					<>
						<g transform="translate(540 960) scale(1.6) translate(-540 -760)">
							<Bedroom lighting="night" chair={false} />
						</g>
						<Darken on={0.35} />
						<UpsideDown p={M} drop={drop} jaw={c.jawM} sway={Math.sin(lf / 17) * 6} />
						{n.dark}
					</>
				),
			};
		}
		case 'twist': {
			if (s.twist === 'note') {
				return {
					frame: {zoom: 1, focus: [540, 960], ...sway(f, 0.5)},
					body: (
						<>
							<Bedroom chair={!bed} lighting="night" clock={clock} />
							<Darken on={0.4} />
							<Note text={s.twist_note || '...'} sleeve={c.sleeve} lift={snap(lf, 2, 200, 16)} />
						</>
					),
				};
			}
			if (s.twist === 'protector_turn') {
				const over = {eyeState: 'hollow' as const, mouth: 'grin' as const, teeth: true, headTilt: lerp(0, 22, snap(lf, Math.round(len * 0.4))), jawOpen: c.jawP};
				return {
					frame: {zoom: pushIn(lf, len, 2.3, 2.5), focus: chairHead(P, over), target: [540, 780], ...sw},
					body: (
						<>
							<Bedroom chair={!bed} lighting="night" inChair={seat(over)} />
							{n.lamp}
							{n.dark}
						</>
					),
				};
			}
			if (s.twist === 'window_face') {
				const w = ROOM.window;
				return {
					frame: {zoom: pushIn(lf, len, 2.0, 2.15), focus: entryFocus(s), target: [540, 900], ...sw},
					body: (
						<>
							<Bedroom lighting="night" inWindow={<BigHead p={M} x={(w.x0 + w.x1) / 2} y={w.y1 - 20} scale={1.3} tilt={lerp(20, 0, snap(lf, Math.round(len * 0.4)))} />} chair={false} />
							{n.lamp}
							{n.dark}
						</>
					),
				};
			}
			// empty_chair (default): the chair beside the bed is empty.
			return {
				frame: {zoom: pushIn(lf, len, 1.3, 1.5), focus: [850, 1250], target: [540, 1000], ...sw},
				body: (
					<>
						<Bedroom chair={!bed} lighting="night" clock={clock} />
						{n.lamp}
						{n.dark}
					</>
				),
			};
		}
		case 'last':
		default: {
			// The creature's last words, face filling the frame, jaw following its voice.
			const x = 540;
			const y = 1700;
			const scale = 1.0;
			const over = {headTilt: lerp(-14, 8, snap(lf, 2, 300, 10)), jawOpen: c.jawM};
			return {
				frame: {zoom: pushIn(lf, len, 2.6, 2.8), focus: headPoint({...M, ...over}, x, y, scale), target: [540, 760], ...sway(f, 0.5)},
				body: (
					<>
						<Bedroom lighting="night" chair={false} />
						<Boil id="boil">
							<Character {...M} {...over} x={x} y={y} scale={scale} />
						</Boil>
						{n.dark}
					</>
				),
			};
		}
	}
};

export const Story: React.FC<StoryProps> = (props) => {
	const f = useCurrentFrame();
	const {story, sections, captions, talk, vol, cardStart} = props;
	if (f >= cardStart || !sections.length) {
		return <EndCard f={f - cardStart} a={story.card_a || 'RUN'} b={story.card_b || 'STAY STILL'} />;
	}
	const i = Math.max(0, sections.findIndex((x) => f >= x.start && f < x.end));
	const sec = sections[i];
	const len = Math.max(1, Math.min(sec.end, cardStart) - sec.start);
	const lf = f - sec.start;
	const P = protectorOf(story);
	const M = creatureOf(story);
	const who = talk.find((t) => f >= t.start && f < t.end)?.speaker ?? 'narrator';
	const v = jawFromVolume(vol[f] ?? 0);
	const jawP = who === story.who ? v : 0; // the mimic borrows the voice, not the face
	const jawM = who === 'creature' ? v : 0;
	const sleeve = ['#3e5a46', '#4b5a7a', '#6b4a5a', '#5a5a3a'][Math.floor(seeded(story.title + '|kid')() * 4)];
	const c: Ctx = {f, lf, len, u: lf / len, line: sec.line, s: story, P, M, jawP, jawM, sleeve};
	const {frame, body} = shotFor(sec.role, c);
	const cue = captions.find((x) => f >= x.start && f < x.end);
	const color = cue ? CAPTION_COLORS[cue.speaker] ?? PROTECTOR_COLOR : undefined;
	return (
		<Frame {...frame} overlay={cue ? <Caption text={cue.text} color={color} /> : null}>
			{body}
		</Frame>
	);
};
