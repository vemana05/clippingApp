import React from 'react';
import {Character} from '../rig/Character';
import type {CharacterProps} from '../rig/Character';
import {Boil, rand} from '../fx/Fx';
import {lerp, pushIn, snap, sway} from '../motion/motion';
import {headPoint} from '../story/cast';
import {C, H, W} from '../style/palette';
import {clamp, ease, look, mutter, num, str} from './common';
import type {Ctx, Opt, Shot} from './common';

// Sets for an old folk tale told at night: the dark forest, the hut on chicken legs, the fence of
// skulls, the witch (drawn by hand, not the rig: iron teeth, hooked nose, wild grey hair), the
// little wooden doll, the girl's cottage, and the burning skull that comes home with her.

const ink = {stroke: C.ink, strokeWidth: 6, strokeLinejoin: 'round' as const, strokeLinecap: 'round' as const};
const FIRE = '#ff8a2a';
const EMBER = '#ffcf5a';
const MOON = '#cfe0e8';

// ---------- light -------------------------------------------------------------------------
const uid = (s: string) => s.replace(/[^a-zA-Z0-9]/g, '');
const Light: React.FC<{x: number; y: number; r: number; color: string; a?: number}> = ({x, y, r, color, a = 0.5}) => {
	const id = 'fl' + uid(React.useId());
	return (
		<g style={{mixBlendMode: 'screen'}}>
			<defs>
				<radialGradient id={id}>
					<stop offset="0" stopColor={color} stopOpacity={a} />
					<stop offset="0.4" stopColor={color} stopOpacity={a * 0.35} />
					<stop offset="1" stopColor={color} stopOpacity="0" />
				</radialGradient>
			</defs>
			<circle cx={x} cy={y} r={r} fill={`url(#${id})`} />
		</g>
	);
};
const Dark: React.FC<{x: number; y: number; r: number; d?: number}> = ({x, y, r, d = 0.8}) => {
	const id = 'fd' + uid(React.useId());
	return (
		<>
			<defs>
				<radialGradient id={id} cx={x} cy={y} r={r} gradientUnits="userSpaceOnUse">
					<stop offset="0" stopColor="#04060a" stopOpacity={0} />
					<stop offset="0.55" stopColor="#04060a" stopOpacity={d * 0.55} />
					<stop offset="1" stopColor="#04060a" stopOpacity={d} />
				</radialGradient>
			</defs>
			<rect x={-600} y={-600} width={W + 1200} height={H + 1200} fill={`url(#${id})`} />
		</>
	);
};
const flick = (f: number, salt: number) => 0.85 + 0.15 * Math.sin(f / 2.7 + salt) * Math.sin(f / 4.1 + salt * 3);

// ---------- people -------------------------------------------------------------------------
const P = (c: Ctx, id: string, x: number, y: number, s: number, over: Partial<CharacterProps> = {}) => (
	<Boil id="boil">
		<Character {...look(c, id, over)} x={x} y={y} scale={s} />
	</Boil>
);

// ---------- the forest ---------------------------------------------------------------------
const Tree: React.FC<{x: number; y: number; h: number; fill: string; shake?: number; f: number; salt: number}> = ({x, y, h, fill, shake = 0, f, salt}) => {
	const lean = shake * 6 * Math.sin(f / 1.7 + salt) + 1.2 * Math.sin(f / 31 + salt);
	const w = h * 0.07;
	const br = Array.from({length: 5}, (_, i) => {
		const by = y - h * (0.35 + i * 0.13);
		const side = i % 2 ? 1 : -1;
		const len = h * (0.26 - i * 0.035);
		return `M${x} ${by} q ${side * len * 0.5} ${-len * 0.15} ${side * len} ${-len * 0.5} M${x + side * len * 0.55} ${by - len * 0.25} l ${side * len * 0.2} ${len * 0.12}`;
	}).join(' ');
	return (
		<g transform={`rotate(${lean} ${x} ${y})`}>
			<path d={`M${x - w} ${y + 40} L${x - w * 0.25} ${y - h} L${x + w * 0.25} ${y - h} L${x + w} ${y + 40} Z`} fill={fill} {...ink} />
			<path d={br} stroke={fill} strokeWidth={w * 0.5} fill="none" strokeLinecap="round" />
			<path d={br} stroke={C.ink} strokeWidth={3} fill="none" opacity={0.5} />
		</g>
	);
};
const ForestBg: React.FC<{c: Ctx; shake?: number; dusk?: number}> = ({c, shake = 0, dusk = 0}) => (
	<g>
		<defs>
			<linearGradient id="nightSky" x1="0" y1="0" x2="0" y2="1">
				<stop offset="0" stopColor={dusk ? '#3a2b3f' : '#0b1420'} />
				<stop offset="1" stopColor={dusk ? '#c77b4a' : '#1d3038'} />
			</linearGradient>
		</defs>
		<rect x={-400} y={-400} width={W + 800} height={H + 800} fill="url(#nightSky)" />
		<circle cx={790} cy={330} r={110} fill={MOON} opacity={dusk ? 0 : 0.9} />
		<Light x={790} y={330} r={420} color={MOON} a={dusk ? 0 : 0.35} />
		<Boil id="boilBack">
			{Array.from({length: 11}, (_, i) => (
				<Tree key={i} x={-150 + i * 135 + rand(i, 2) * 50} y={1260} h={900 + rand(i, 3) * 300} fill="#16232a" shake={shake * 0.6} f={c.f} salt={i} />
			))}
			<rect x={-400} y={1250} width={W + 800} height={900} fill="#121b1e" {...ink} />
			<path d="M-400 1420 Q 300 1360 540 1450 T 1500 1420" fill="none" stroke="#1d2a2c" strokeWidth={60} />
		</Boil>
	</g>
);
const ForestFront: React.FC<{c: Ctx; shake?: number}> = ({c, shake = 0}) => (
	<Boil id="boilFront">
		{[-1, 1].map((k) => {
			const x = k < 0 ? -70 : W + 70;
			const lean = shake * 3 * Math.sin(c.f / 1.7 + k) + 0.8 * Math.sin(c.f / 37 + k);
			return <path key={k} transform={`rotate(${lean} ${x} ${H + 200})`} d={`M${x - 110} ${H + 300} L${x - 60} -400 L${x + 60} -400 L${x + 110} ${H + 300} Z`} fill="#070b0d" {...ink} />;
		})}
	</Boil>
);

// ---------- the hut on chicken legs -------------------------------------------------------------
// y is the ground. rise 0 = squatting on the ground, 1 = standing tall. walk > 0 = stepping.
const Hut: React.FC<{x: number; y: number; s: number; f: number; walk?: number; rise?: number; glow?: number; shake?: number; witch?: boolean}> = ({
	x,
	y,
	s,
	f,
	walk = 0,
	rise = 1,
	glow = 1,
	shake = 0,
	witch = false,
}) => {
	const L = lerp(70, 360, ease(rise));
	const ph = f / 7;
	const bob = walk ? -Math.abs(Math.sin(ph)) * 18 * walk : 0;
	const jit = shake ? (rand(Math.floor(f / 2), 1) - 0.5) * 16 * shake : 0;
	const base = -L + bob;
	const leg = (k: number) => {
		const p = ph + (k > 0 ? Math.PI : 0);
		const hx = k * 80;
		const fx = hx + (walk ? Math.sin(p) * 90 * walk : k * 30);
		const lift = walk ? Math.max(0, Math.cos(p)) * 60 * walk : 0;
		const fy = -lift;
		const kx = (hx + fx) / 2 + 60 + 40 * (1 - rise);
		const ky = (base + fy) / 2;
		const path = `M${hx} ${base} L${kx} ${ky} L${fx} ${fy - 14}`;
		return (
			<g key={k}>
				<path d={path} stroke={C.ink} strokeWidth={50} fill="none" strokeLinejoin="round" strokeLinecap="round" />
				<path d={path} stroke="#c99a3e" strokeWidth={36} fill="none" strokeLinejoin="round" strokeLinecap="round" />
				{[0.2, 0.4, 0.6, 0.8].map((t) => {
					const sx = lerp(kx, fx, t);
					const sy = lerp(ky, fy - 14, t);
					return <path key={t} d={`M${sx - 14} ${sy} q 14 8 28 0`} stroke="#8a6524" strokeWidth={4} fill="none" />;
				})}
				{/* thigh feathers */}
				<ellipse cx={hx + 10} cy={base + 10} rx={60} ry={44} fill="#5a4630" {...ink} />
				{/* three toes forward, one back, with claws */}
				{[-40, 0, 40].map((a) => (
					<path key={a} d={`M${fx} ${fy - 10} l ${-70 * Math.cos((a * Math.PI) / 180)} ${-6 + 30 * Math.sin((a * Math.PI) / 180) * 0.4}`} stroke={C.ink} strokeWidth={22} strokeLinecap="round" />
				))}
				{[-40, 0, 40].map((a) => (
					<path key={'t' + a} d={`M${fx} ${fy - 10} l ${-70 * Math.cos((a * Math.PI) / 180)} ${-6 + 30 * Math.sin((a * Math.PI) / 180) * 0.4}`} stroke="#c99a3e" strokeWidth={12} strokeLinecap="round" />
				))}
				<path d={`M${fx} ${fy - 10} l 40 -4`} stroke={C.ink} strokeWidth={20} strokeLinecap="round" />
				<path d={`M${fx} ${fy - 10} l 40 -4`} stroke="#c99a3e" strokeWidth={10} strokeLinecap="round" />
			</g>
		);
	};
	return (
		<g transform={`translate(${x + jit} ${y}) scale(${s})`}>
			<ellipse cx={0} cy={4} rx={220} ry={30} fill="#000" opacity={0.4} />
			<Boil id="boil">
				{leg(1)}
				{leg(-1)}
				<g transform={`translate(0 ${base}) rotate(${walk ? 2.5 * Math.sin(ph) * walk : 0})`}>
					{/* log walls */}
					<rect x={-210} y={-300} width={420} height={300} fill="#4a3322" {...ink} />
					{Array.from({length: 6}, (_, i) => (
						<path key={i} d={`M-222 ${-30 - i * 50} Q 0 ${-22 - i * 50} 222 ${-30 - i * 50}`} stroke="#2e1f14" strokeWidth={10} fill="none" />
					))}
					{Array.from({length: 6}, (_, i) => (
						<circle key={i} cx={-214} cy={-30 - i * 50} r={18} fill="#6a4a30" {...ink} strokeWidth={4} />
					))}
					{/* window */}
					<rect x={-70} y={-220} width={140} height={120} fill={glow ? EMBER : '#120c08'} opacity={glow ? 0.6 + 0.4 * flick(f, 3) * glow : 1} {...ink} />
					{witch ? <path d="M-30 -100 Q -40 -170 0 -190 Q 30 -195 26 -170 L 60 -160 L 28 -150 Q 30 -120 40 -100 Z" fill="#120c08" /> : null}
					<path d="M0 -220 L0 -100 M-70 -160 L70 -160" stroke="#2e1f14" strokeWidth={10} />
					{/* thatched roof */}
					<path d="M-280 -280 L0 -500 L280 -280 Z" fill="#6b5a32" {...ink} />
					{Array.from({length: 12}, (_, i) => (
						<path key={i} d={`M${-260 + i * 46} -282 L${-250 + i * 44} ${-310 - 30 * Math.sin(i)}`} stroke="#4a3d20" strokeWidth={5} />
					))}
					<rect x={110} y={-500} width={50} height={130} fill="#3a2a1e" {...ink} />
				</g>
			</Boil>
			{glow ? <Light x={0} y={base - 160} r={320} color={FIRE} a={0.35 * glow} /> : null}
		</g>
	);
};

// ---------- skulls and the fence -----------------------------------------------------------------
const Skull: React.FC<{x: number; y: number; s: number; lit?: number; turn?: number; f: number; salt?: number; flame?: boolean}> = ({x, y, s, lit = 0, turn = 0, f, salt = 0, flame = false}) => {
	const fl = lit * flick(f, salt);
	const tx = turn * 26; // features slide when the skull turns its face
	return (
		<g transform={`translate(${x} ${y}) scale(${s})`}>
			{flame && lit ? (
				<g>
					{[0, 1, 2].map((i) => (
						<path key={i} d={`M${-34 + i * 34} -60 Q ${-50 + i * 34 + 10 * Math.sin(f / 3 + i)} ${-120 - 20 * rand(Math.floor(f / 3), i, salt)} ${-20 + i * 34} ${-170 - 30 * rand(Math.floor(f / 4), i)} Q ${-10 + i * 34} -110 ${-4 + i * 34} -60 Z`} fill={i === 1 ? EMBER : FIRE} opacity={0.9} />
					))}
				</g>
			) : null}
			<path d="M-62 -10 Q -70 -96 0 -100 Q 70 -96 62 -10 Q 58 20 40 30 L 36 62 L -36 62 L -40 30 Q -58 20 -62 -10 Z" fill="#e6dcc3" {...ink} />
			<path d="M40 -60 Q 56 -30 50 6" stroke="#b9ab8c" strokeWidth={10} fill="none" />
			{[-1, 1].map((k) => (
				<g key={k}>
					<ellipse cx={k * 26 + tx} cy={-18} rx={19} ry={22} fill="#120c08" />
					{lit ? <circle cx={k * 26 + tx} cy={-16} r={9} fill={EMBER} opacity={fl} /> : null}
				</g>
			))}
			<path d={`M${tx - 8} 12 L${tx} -2 L${tx + 8} 12 Z`} fill="#120c08" />
			{[-24, -8, 8, 24].map((t) => (
				<path key={t} d={`M${t} 36 L${t} 60`} stroke={C.ink} strokeWidth={4} />
			))}
			{lit ? (
				<>
					<Light x={tx} y={-16} r={130} color={FIRE} a={0.55 * fl} />
				</>
			) : null}
		</g>
	);
};
// A row of bone posts, near (left, big) to far (right, small), each with a skull on top.
// lit: how many skulls have their eyes on, as a fraction (they light one by one, left to right).
const fencePosts = Array.from({length: 7}, (_, i) => {
	const t = i / 6;
	return {x: lerp(120, 980, t) + 60 * Math.sin(t * 2), y: lerp(1560, 1210, t), s: lerp(1.5, 0.55, t)};
});
const Fence: React.FC<{c: Ctx; lit: number; torn?: number}> = ({c, lit, torn = -1}) => (
	<g>
		<Boil id="boil">
			<path d={`M${fencePosts[0].x} ${fencePosts[0].y - 160 * fencePosts[0].s} ${fencePosts.map((p) => `L${p.x} ${p.y - 160 * p.s}`).join(' ')}`} stroke="#d7ccb2" strokeWidth={22} fill="none" {...{strokeLinecap: 'round'}} />
			<path d={`M${fencePosts[0].x} ${fencePosts[0].y - 60 * fencePosts[0].s} ${fencePosts.map((p) => `L${p.x} ${p.y - 60 * p.s}`).join(' ')}`} stroke="#d7ccb2" strokeWidth={18} fill="none" />
			{fencePosts.map((p, i) => (
				<g key={i}>
					<rect x={p.x - 22 * p.s} y={p.y - 330 * p.s} width={44 * p.s} height={340 * p.s} rx={20 * p.s} fill="#e2d7bd" {...ink} />
					<circle cx={p.x} cy={p.y - 330 * p.s} r={30 * p.s} fill="#e2d7bd" {...ink} strokeWidth={4} />
					<path d={`M${p.x - 10 * p.s} ${p.y - 250 * p.s} l ${20 * p.s} ${30 * p.s} M${p.x + 8 * p.s} ${p.y - 120 * p.s} l ${-16 * p.s} ${24 * p.s}`} stroke="#a99c7e" strokeWidth={4} />
				</g>
			))}
		</Boil>
		{fencePosts.map((p, i) =>
			i === torn ? null : <Skull key={i} x={p.x} y={p.y - 420 * p.s} s={p.s} lit={clamp((lit * fencePosts.length - i) * 1.5)} f={c.f} salt={i} />,
		)}
	</g>
);

// ---------- the witch, close ---------------------------------------------------------------
// mode: stare | grin | sniff | speak | scream. Her mouth follows her own voice when she talks.
const YagaFace: React.FC<{c: Ctx; mode: string; x?: number; y?: number; s?: number}> = ({c, mode, x = 540, y = 980, s = 1}) => {
	const talking = c.speaking === 'yaga' ? clamp(c.v * 1.8) : 0;
	const scream = mode === 'scream' ? 0.75 + 0.25 * Math.sin(c.f / 2) : 0;
	const open = Math.max(talking * 0.8, scream * num(c.opt, 'open', 1), mode === 'grin' ? 0.12 : 0);
	const sniff = mode === 'sniff';
	const sway2 = sniff ? 26 * Math.sin(c.f / 9) : 4 * Math.sin(c.f / 23);
	const tilt = sniff ? 6 * Math.sin(c.f / 9) : 0;
	const shake = scream ? (rand(c.f, 4) - 0.5) * 18 : 0;
	const nostril = sniff ? 1 + 0.5 * Math.max(0, Math.sin(c.f / 2.2)) : 1;
	const eyeH = sniff ? 4 : mode === 'scream' ? 26 : 14;
	const skin = '#9aa384';
	const shade = '#6f785c';
	const glow = c.opt.glow ? 1 : 0.6;
	const hair = Array.from({length: 26}, (_, i) => {
		const a = -Math.PI + (i / 25) * Math.PI;
		const r0 = 250;
		const wv = 30 * Math.sin(c.f / 11 + i);
		const sx = Math.cos(a) * r0 * 0.9;
		const sy = -180 + Math.sin(a) * r0 * 0.6;
		const ex = Math.cos(a) * (r0 + 260) + wv;
		const ey = -60 + Math.sin(a) * 200 + 380 + (i % 3) * 60;
		return `M${sx} ${sy} Q ${Math.cos(a) * (r0 + 160) - wv} ${sy + 100} ${ex} ${ey}`;
	});
	const teethTop = Array.from({length: 9}, (_, i) => -128 + i * 32);
	return (
		<g transform={`translate(${x + sway2 + shake} ${y + shake * 0.6}) rotate(${tilt}) scale(${s})`}>
			<Boil id="boil">
				{/* wild grey hair behind */}
				{hair.map((d, i) => (
					<path key={i} d={d} stroke={i % 2 ? '#8d8b86' : '#b7b4ac'} strokeWidth={22} fill="none" strokeLinecap="round" />
				))}
				{/* tattered kerchief */}
				<path d="M-300 -150 Q -260 -470 0 -480 Q 260 -470 300 -150 L 250 -120 Q 0 -330 -250 -120 Z" fill="#5e1e1a" {...ink} />
				{[-200, -90, 40, 160].map((px) => (
					<circle key={px} cx={px} cy={-330 + Math.abs(px) * 0.35} r={14} fill="#8a3a2a" />
				))}
				{/* long face and pointed chin */}
				<path d="M-220 -230 Q -250 40 -150 250 Q -60 420 30 430 Q 120 410 170 250 Q 250 40 220 -230 Q 0 -300 -220 -230 Z" fill={skin} {...ink} />
				<path d="M150 -200 Q 210 40 150 240 Q 110 360 40 410" stroke={shade} strokeWidth={30} fill="none" opacity={0.7} />
				{/* wrinkles */}
				{[-170, -150, -130].map((wy, i) => (
					<path key={wy} d={`M-130 ${wy} Q 0 ${wy - 14} 130 ${wy}`} stroke={shade} strokeWidth={5} fill="none" opacity={0.8 - i * 0.15} />
				))}
				<path d="M-150 60 Q -175 140 -130 210 M150 60 Q 175 140 130 210" stroke={shade} strokeWidth={6} fill="none" />
				{/* sunken eyes */}
				{[-1, 1].map((k) => (
					<g key={k}>
						<ellipse cx={k * 92} cy={-70} rx={66} ry={50} fill={shade} />
						<ellipse cx={k * 92} cy={-66} rx={38} ry={eyeH} fill="#e8d84a" stroke={C.ink} strokeWidth={4} />
						<circle cx={k * 92 + (sniff ? 0 : num(c.opt, 'lx', 0) * 14)} cy={-66} r={Math.min(eyeH, 9)} fill="#b0161a" />
						<path d={`M${k * 30} -126 L${k * 160} ${mode === 'stare' || mode === 'grin' ? -104 : -120}`} stroke="#d6d2c8" strokeWidth={22} strokeLinecap="round" />
						<path d={`M${k * 30} -126 L${k * 160} ${mode === 'stare' || mode === 'grin' ? -104 : -120}`} stroke={C.ink} strokeWidth={4} opacity={0.4} />
					</g>
				))}
				{/* hooked nose with a wart */}
				<path d="M-14 -90 Q -18 20 -10 90 Q 30 170 90 140 Q 60 120 40 100 Q 30 0 18 -90 Z" fill={skin} {...ink} />
				<ellipse cx={22} cy={118} rx={10 * nostril} ry={6 * nostril} fill="#2a2018" />
				<circle cx={-6} cy={30} r={12} fill="#7f8a62" stroke={C.ink} strokeWidth={3} />
				{/* mouth with iron teeth */}
				<g transform="translate(0 230)">
					<path d={`M-150 0 Q 0 ${-20} 150 0 Q 0 ${40 + 200 * open} -150 0 Z`} fill="#1c0b0a" {...ink} />
					<clipPath id="yagaMouth">
						<path d={`M-150 0 Q 0 ${-20} 150 0 Q 0 ${40 + 200 * open} -150 0 Z`} />
					</clipPath>
					<g clipPath="url(#yagaMouth)">
						{teethTop.map((tx, i) => (
							<path key={i} d={`M${tx} -20 L${tx + 28} -20 L${tx + 22} ${22 + (i % 2) * 14} L${tx + 6} ${26 + (i % 3) * 8} Z`} fill="#7c858e" stroke="#2a2f34" strokeWidth={3} />
						))}
						{teethTop.map((tx, i) => (
							<path key={'b' + i} d={`M${tx + 4} ${50 + 200 * open} L${tx + 28} ${50 + 200 * open} L${tx + 22} ${20 + 200 * open - (i % 2) * 14} L${tx + 8} ${16 + 200 * open} Z`} fill="#6a727a" stroke="#2a2f34" strokeWidth={3} />
						))}
						{teethTop.map((tx, i) => (
							<path key={'h' + i} d={`M${tx + 6} -14 L${tx + 10} 14`} stroke="#c8d0d8" strokeWidth={3} opacity={0.7} />
						))}
					</g>
					<path d={`M-150 0 Q 0 ${-20} 150 0`} stroke={C.ink} strokeWidth={6} fill="none" />
				</g>
				{/* chin hairs */}
				<path d="M20 400 l -6 30 M40 396 l 6 28" stroke="#3a3a30" strokeWidth={4} />
			</Boil>
			<Light x={-92} y={-66} r={70} color="#ffe25a" a={0.25 * glow} />
			<Light x={92} y={-66} r={70} color="#ffe25a" a={0.25 * glow} />
		</g>
	);
};

// ---------- the little wooden doll -----------------------------------------------------------------
const Doll: React.FC<{x: number; y: number; s: number; eyes: number; talk?: number; f: number}> = ({x, y, s, eyes, talk = 0, f}) => (
	<g transform={`translate(${x} ${y}) scale(${s})`}>
		<Boil id="boil">
			<path d="M-90 40 Q -110 -120 0 -130 Q 110 -120 90 40 Q 110 200 60 250 L -60 250 Q -110 200 -90 40 Z" fill="#b5332c" {...ink} />
			<path d="M-70 120 Q 0 150 70 120" stroke="#e9c35a" strokeWidth={10} fill="none" />
			{[-40, 0, 40].map((fx) => (
				<circle key={fx} cx={fx} cy={190} r={14} fill="#e9c35a" stroke={C.ink} strokeWidth={3} />
			))}
			<circle cx={0} cy={-40} r={78} fill="#f1dcc0" {...ink} />
			<path d="M-80 -60 Q -70 -140 0 -140 Q 70 -140 80 -60 Q 40 -100 0 -96 Q -40 -100 -80 -60 Z" fill="#3a2418" {...ink} strokeWidth={4} />
			<circle cx={-40} cy={-6} r={14} fill="#e48b80" opacity={0.7} />
			<circle cx={40} cy={-6} r={14} fill="#e48b80" opacity={0.7} />
			{[-1, 1].map((k) => (
				<g key={k}>
					{eyes > 0.05 ? (
						<>
							<ellipse cx={k * 26} cy={-36} rx={13} ry={13 * eyes} fill="#f8f4ea" stroke={C.ink} strokeWidth={3} />
							<circle cx={k * 26} cy={-36} r={7 * eyes} fill="#1a1a1a" />
							<circle cx={k * 26 + 3} cy={-39} r={2.5 * eyes} fill="#fff" />
						</>
					) : (
						<path d={`M${k * 26 - 12} -36 Q ${k * 26} -28 ${k * 26 + 12} -36`} stroke={C.ink} strokeWidth={4} fill="none" />
					)}
				</g>
			))}
			<ellipse cx={0} cy={4} rx={9} ry={3 + 9 * talk} fill="#8a2a24" stroke={C.ink} strokeWidth={2} />
		</Boil>
		{eyes > 0.3 ? <Light x={0} y={-36} r={180} color="#9fd0ff" a={0.25 * eyes * (0.8 + 0.2 * Math.sin(f / 5))} /> : null}
	</g>
);
// Two hands holding something in front of the camera: forearms rise from the bottom corners,
// the palms cup it from below and the fingers curl up over its front.
const Hands: React.FC<{y: number; skin: string; shade: string; children?: React.ReactNode}> = ({y, skin, shade, children}) => (
	<g>
		<Boil id="boil">
			{[-1, 1].map((k) => (
				<g key={k}>
					<path d={`M${540 + k * 470} ${H + 200} L${540 + k * 175} ${y + 190}`} stroke={C.ink} strokeWidth={190} strokeLinecap="round" />
					<path d={`M${540 + k * 470} ${H + 200} L${540 + k * 175} ${y + 190}`} stroke={shade} strokeWidth={176} strokeLinecap="round" />
					<path d={`M${540 + k * 480} ${H + 200} L${540 + k * 200} ${y + 230}`} stroke={skin} strokeWidth={90} strokeLinecap="round" opacity={0.6} />
					<ellipse cx={540 + k * 120} cy={y + 180} rx={140} ry={80} fill={shade} {...ink} />
				</g>
			))}
		</Boil>
		{children}
		<Boil id="boil">
			{[-1, 1].map((k) => (
				<g key={k}>
					{[0, 1, 2, 3].map((i) => {
						const fx = 540 + k * (40 + i * 44);
						return (
							<g key={i}>
								<path d={`M${fx} ${y + 200} L${fx - k * 6} ${y + 110 + i * 10}`} stroke={C.ink} strokeWidth={50} strokeLinecap="round" />
								<path d={`M${fx} ${y + 200} L${fx - k * 6} ${y + 110 + i * 10}`} stroke={skin} strokeWidth={38} strokeLinecap="round" />
								<path d={`M${fx - 12} ${y + 150 + i * 6} q 12 6 24 0`} stroke={shade} strokeWidth={4} fill="none" />
							</g>
						);
					})}
				</g>
			))}
		</Boil>
	</g>
);

// ---------- inside a cottage -------------------------------------------------------------------
// on: 1 lit, 0 just blown out (smoking), -1 cold.
const CANDLE_X = [260, 360, 460, 560];
// The stepmother's walk in the 'candles' scene, and when (fraction of the line) each candle goes out, right to left.
// Her reaching hand is about HAND px left of her feet, so a candle goes out when sx - HAND passes it.
const HAND = 330;
const candleWalk = (u: number) => lerp(960, 540, u);
const CANDLE_OUT = [3, 2, 1, 0].map((i) => (960 - HAND - CANDLE_X[i]) / 420);
const Candle: React.FC<{x: number; y: number; on: number; f: number; salt: number}> = ({x, y, on, f, salt}) => (
	<g>
		<rect x={x - 14} y={y - 90} width={28} height={90} fill="#ece3cc" {...ink} strokeWidth={4} />
		<rect x={x - 30} y={y - 6} width={60} height={14} rx={6} fill="#8a6a3a" {...ink} strokeWidth={4} />
		{on > 0 ? (
			<>
				<path d={`M${x} ${y - 140 - 6 * Math.sin(f / 3 + salt)} Q ${x + 16} ${y - 110} ${x} ${y - 92} Q ${x - 16} ${y - 110} ${x} ${y - 140 - 6 * Math.sin(f / 3 + salt)} Z`} fill={EMBER} opacity={on} />
				<Light x={x} y={y - 115} r={380} color={FIRE} a={0.4 * on * flick(f, salt)} />
			</>
		) : on === 0 ? (
			// Just blown out: a thin curl of smoke drifting up.
			<path d={`M${x} ${y - 95} q ${12 + 6 * Math.sin(f / 9 + salt)} -40 -6 -80 q -14 -30 ${8 + 8 * Math.sin(f / 7 + salt)} -70`} stroke="#9a9a9a" strokeWidth={5} fill="none" opacity={0.5} />
		) : null}
	</g>
);
const Interior: React.FC<{c: Ctx; dawn?: number; door?: number; candles?: number[]; bed?: boolean; light?: number}> = ({c, dawn = 0, door = 0, candles = [], bed = false, light = 1}) => (
	<g>
		<rect x={-400} y={-400} width={W + 800} height={H + 800} fill={dawn ? '#5a4632' : '#2a1d14'} />
		<Boil id="boilBack">
			{Array.from({length: 14}, (_, i) => (
				<path key={i} d={`M${-300 + i * 120} -300 L${-300 + i * 120} 1420`} stroke="#22170f" strokeWidth={10} />
			))}
			<rect x={-400} y={1400} width={W + 800} height={900} fill={dawn ? '#6a5236' : '#3a2818'} {...ink} />
			{Array.from({length: 8}, (_, i) => (
				<path key={i} d={`M${-400 + i * 260} 1400 L${-700 + i * 330} 2300`} stroke="#24180e" strokeWidth={6} />
			))}
			{/* window */}
			<rect x={120} y={430} width={300} height={360} fill={dawn ? '#f3c27a' : '#0e1a24'} {...ink} />
			<path d="M270 430 L270 790 M120 610 L420 610" stroke="#22170f" strokeWidth={14} />
			{/* doorway to the night (right) */}
			<rect x={700} y={480} width={300} height={930} fill="#22170f" {...ink} />
			<rect x={720} y={500} width={260 * door} height={900} fill="#0a121a" />
			{door ? <path d={`M${720 + 260 * door} 500 L${720 + 260 * door + 40} 470 L${720 + 260 * door + 40} 1430 L${720 + 260 * door} 1400 Z`} fill="#4a3322" {...ink} /> : null}
			{/* table */}
			<rect x={200} y={1180} width={420} height={30} fill="#5a3e26" {...ink} />
			<path d="M230 1210 L230 1420 M590 1210 L590 1420" stroke="#5a3e26" strokeWidth={26} />
			{bed ? (
				<g>
					<rect x={-120} y={1240} width={640} height={200} rx={20} fill="#5a3e26" {...ink} />
					<rect x={-140} y={1080} width={60} height={360} fill="#4a3322" {...ink} />
				</g>
			) : null}
		</Boil>
		{dawn ? <Light x={270} y={610} r={900} color="#ffcf8a" a={0.45 * dawn} /> : null}
		{candles.map((on, i) => (
			<Candle key={i} x={CANDLE_X[i]} y={1180} on={on > 0 ? on * light : on} f={c.f} salt={i} />
		))}
	</g>
);

// ---------- shots ----------------------------------------------------------------------------
const girlOver = (c: Ctx, o: Opt): Partial<CharacterProps> => ({
	eyeState: (str(o, 'eyes', '') || undefined) as CharacterProps['eyeState'],
	brows: str(o, 'brows', 'worried') as CharacterProps['brows'],
	mouth: str(o, 'mouth', 'frown') as CharacterProps['mouth'],
	pupils: [num(o, 'lx', 0), num(o, 'ly', 0)],
	headTilt: num(o, 'tilt', 0) + 1.5 * Math.sin(c.f / 21),
});

export const FOLK_SHOTS: Record<string, Shot> = {
	// The dark forest. opt: hut (walk|stand|rise|none), girl (walk|skull), shake, light (a far window).
	forest: (c) => {
		const hut = str(c.opt, 'hut', 'none');
		const girl = str(c.opt, 'girl', '');
		const shake = c.opt.shake ? clamp(c.u * 3) : 0;
		const hx = num(c.opt, 'hx', 540) + (hut === 'walk' ? num(c.opt, 'hdx', -120) * c.u : 0);
		const rise = hut === 'rise' ? ease(clamp((c.u - 0.15) * 1.6)) : hut === 'walk' ? 1 : hut === 'stand' ? 1 : 0;
		const z0 = num(c.opt, 'zoom', 1.05);
		const gx = lerp(num(c.opt, 'gx0', 380), num(c.opt, 'gx1', 640), c.u);
		return {
			frame: {zoom: pushIn(c.lf, c.len, z0, z0 * 1.08), focus: [540, 1150], ...sway(c.f, 0.5), dx: shake ? (rand(c.f, 2) - 0.5) * 14 : 0},
			body: (
				<>
					<ForestBg c={c} shake={shake} />
					{c.opt.light ? (
						<g>
							<rect x={210} y={1200} width={26} height={22} fill={EMBER} opacity={flick(c.f, 2)} />
							<Light x={223} y={1210} r={90} color={FIRE} a={0.6} />
						</g>
					) : null}
					{hut !== 'none' ? <Hut x={hx} y={1400} s={num(c.opt, 'hs', 0.95)} f={c.f} walk={hut === 'walk' ? 1 : 0} rise={rise} glow={1} /> : null}
					{girl ? (
						<g>
							{P(c, 'vasilisa', gx, 1560, 0.95, {
								step: c.f / 4.5,
								brows: 'worried',
								armAngles: girl === 'skull' ? [8, -62, 8, -62] : [10, 6, 10, 6],
								headTilt: 2 * Math.sin(c.f / 15),
							})}
							{girl === 'skull' ? <Skull x={gx} y={1560 - 250} s={0.4} lit={1} f={c.f} flame /> : null}
						</g>
					) : null}
					<ForestFront c={c} shake={shake} />
					<Dark x={540} y={1150} r={1100} d={0.7} />
				</>
			),
		};
	},
	// Closer on the hut in its clearing. opt: witch (shape in the window), shake.
	hut: (c) => ({
		frame: {zoom: pushIn(c.lf, c.len, num(c.opt, 'zoom', 1.2), num(c.opt, 'zoom', 1.2) * 1.1), focus: [540, 1000], ...sway(c.f, 0.6)},
		body: (
			<>
				<ForestBg c={c} />
				<Hut x={540} y={1450} s={1.35} f={c.f} rise={1} glow={1} witch={!!c.opt.witch} shake={c.opt.shake ? 1 : 0} />
				<ForestFront c={c} />
				<Dark x={540} y={900} r={1000} d={0.75} />
			</>
		),
	}),
	// The witch's face. opt: mode (stare|grin|sniff|speak|scream), zoom, push, glow.
	yaga: (c) => {
		const z0 = num(c.opt, 'zoom', 1.0);
		const lunge = c.opt.lunge ? snap(c.lf, 2, 300, 14) : 0;
		return {
			frame: {zoom: pushIn(c.lf, c.len, z0 + lunge * 0.25, (z0 + lunge * 0.25) * num(c.opt, 'push', 1.08)), focus: [540, 960], ...sway(c.f, 0.6)},
			body: (
				<>
					<rect x={-400} y={-400} width={W + 800} height={H + 800} fill="#160d09" />
					<Light x={540} y={1500} r={1100} color={FIRE} a={0.45 * flick(c.f, 1)} />
					<YagaFace c={c} mode={str(c.opt, 'mode', 'stare')} />
					<Dark x={540} y={900} r={950} d={0.8} />
				</>
			),
		};
	},
	// The jumpscare: a white flash, then her screaming face slams into the lens, shaking, and cuts to black.
	yaga_jump: (c) => {
		const k = snap(c.lf, 0, 520, 18);
		const fade = clamp((c.u - 0.88) * 12);
		const hit = Math.max(0, 1 - c.lf / 18);
		const shake = (rand(c.f, 9) - 0.5) * 90 * (0.35 + 0.65 * hit);
		const flashA = c.lf < 3 ? 1 - c.lf / 3 : 0;
		const pulse = 0.5 + 0.5 * Math.sin(c.f / 1.6);
		// Slams in, then keeps creeping closer while she screams.
		const sz = lerp(0.5, 1.3, k) + 0.25 * c.u;
		return {
			frame: {zoom: 1, focus: [540, 960], dx: shake, dy: shake * 0.7},
			body: (
				<>
					<rect x={-400} y={-400} width={W + 800} height={H + 800} fill="#1a0404" />
					<Light x={540} y={1100} r={1300} color="#ff2a10" a={0.5 + 0.3 * pulse} />
					<YagaFace c={{...c, opt: {...c.opt, glow: true, open: 1.5}}} mode="scream" y={lerp(1060, 900, k)} s={sz} />
					{[-1, 1].map((e) => (
						<Light key={e} x={540 + e * 92 * sz} y={lerp(1060, 900, k) - 66 * sz} r={160 * sz} color="#ff1a0a" a={0.55 + 0.3 * pulse} />
					))}
					<Dark x={540} y={960} r={1150} d={0.55} />
					<rect x={-400} y={-400} width={W + 800} height={H + 800} fill="#ffffff" opacity={flashA} />
					<rect x={-400} y={-400} width={W + 800} height={H + 800} fill="#000000" opacity={fade} />
				</>
			),
		};
	},
	// The girl's cottage at the edge of the forest. opt: dark.
	cottage: (c) => {
		const lit = c.opt.dark ? 0 : 1;
		return {
			frame: {zoom: pushIn(c.lf, c.len, 1.05, 1.13), focus: [540, 1150], ...sway(c.f, 0.4)},
			body: (
				<>
					<ForestBg c={c} />
					<Boil id="boil">
						<rect x={260} y={1000} width={560} height={420} fill="#5a4030" {...ink} />
						<path d="M200 1020 L540 760 L880 1020 Z" fill="#3e3a44" {...ink} />
						<rect x={340} y={1110} width={130} height={120} fill={lit ? EMBER : '#120c08'} opacity={lit ? 0.85 * flick(c.f, 1) : 1} {...ink} />
						<rect x={610} y={1110} width={130} height={120} fill={lit ? EMBER : '#120c08'} opacity={lit ? 0.85 * flick(c.f, 2) : 1} {...ink} />
						<rect x={500} y={1240} width={90} height={180} fill="#3a2418" {...ink} />
						<rect x={700} y={800} width={60} height={150} fill="#3a3030" {...ink} />
					</Boil>
					{lit ? <Light x={540} y={1170} r={420} color={FIRE} a={0.35} /> : null}
					<path d={`M730 790 q ${20 * Math.sin(c.f / 12)} -80 -10 -160 q -20 -60 10 -120`} stroke="#6a6a72" strokeWidth={14} fill="none" opacity={0.4} />
					{c.opt.girl ? (
						<>
							<Light x={420} y={1380} r={260} color={FIRE} a={0.3} />
							{P(c, 'vasilisa', 420, 1560, 0.62, {...girlOver(c, c.opt), mouth: 'line', brows: 'flat', pupils: [0.4, 0.2], armAngles: [10, 6, 10, 6]})}
						</>
					) : null}
					<ForestFront c={c} />
					<Dark x={540} y={1150} r={1050} d={0.7} />
				</>
			),
		};
	},
	// Inside the cottage. opt.scene: deathbed | family | candles | door | reach | run | hide | ash.
	room: (c) => {
		const scene = str(c.opt, 'scene', 'family');
		const o = c.opt;
		const z0 = num(o, 'zoom', 1.0);
		if (scene === 'deathbed') {
			const close = !!o.close;
			const mo = {...(c.cast.mother ?? {}), eyeState: 'tiny' as const, brows: 'worried' as const};
			return {
				frame: {zoom: close ? pushIn(c.lf, c.len, 1.9, 2.05) : pushIn(c.lf, c.len, z0, z0 * 1.06), focus: close ? [140, 1190] : [400, 1150], target: close ? [540, 1000] : undefined, ...sway(c.f, 0.4)},
				body: (
					<>
						<Interior c={c} bed />
						<Light x={700} y={1000} r={900} color={FIRE} a={0.3 * flick(c.f, 2)} />
						{/* the mother lying in bed, head on the pillow (left) */}
						<Boil id="boil">
							<ellipse cx={20} cy={1230} rx={110} ry={50} fill="#e8e2d2" {...ink} />
						</Boil>
						<g transform="translate(560 1215)">{P(c, 'mother', 0, 0, 0.82, {...mo, lean: -90, armAngles: [4, 4, 4, 4], jawOpen: c.speaking === 'mother' ? mutter(c.f) * 0.6 : 0})}</g>
						<Boil id="boil">
							<path d="M-20 1290 Q 200 1240 520 1260 L 540 1420 L -40 1420 Z" fill="#7a6a8a" {...ink} />
							<path d="M40 1300 Q 260 1270 480 1290" stroke="#5c4e6c" strokeWidth={8} fill="none" />
						</Boil>
						{close ? null : P(c, 'vasilisa', 560, 1500, 0.9, {...girlOver(c, o), headTilt: -12, pupils: [-0.7, 0.4], armAngles: [20, 50, 8, 4], holdL: o.doll ? <Doll x={0} y={30} s={0.22} eyes={0} f={c.f} /> : undefined})}
						<Dark x={close ? 140 : 380} y={1150} r={close ? 700 : 1000} d={0.8} />
					</>
				),
			};
		}
		if (scene === 'ash') {
			return {
				frame: {zoom: pushIn(c.lf, c.len, 1.1, 1.22), focus: [460, 1300], ...sway(c.f, 0.3)},
				body: (
					<>
						<Interior c={c} dawn={clamp(c.u * 2 + 0.3)} />
						<Boil id="boil">
							<path d="M300 1480 Q 330 1420 420 1410 Q 520 1400 600 1440 Q 660 1470 640 1490 Z" fill="#5a5650" {...ink} />
							<path d="M340 1470 Q 420 1440 520 1450" stroke="#8a857c" strokeWidth={8} fill="none" />
						</Boil>
						{Array.from({length: 5}, (_, i) => (
							<path key={i} d={`M${380 + i * 50} ${1430} q ${16 * Math.sin(c.f / 10 + i)} -120 -6 -240`} stroke="#bdb6aa" strokeWidth={6} fill="none" opacity={0.35 * (1 - ((c.f / 40 + i * 0.2) % 1))} />
						))}
						<Skull x={410} y={1130} s={0.5} lit={0.15} f={c.f} />
						<Dark x={460} y={1200} r={1100} d={0.55} />
					</>
				),
			};
		}
		// The skull on the table, lighting the room orange.
		const skullOn = scene === 'reach' || scene === 'run' || scene === 'hide';
		const sk = [410, 1100] as const;
		const turn = num(o, 'turn', 0);
		const step = c.cast.stepmother ?? {};
		let people: React.ReactNode = null;
		let beam: [number, number] | null = null;
		if (scene === 'family') {
			const glare = !!o.glare;
			people = (
				<>
					{P(c, 'father', 300, 1600, 1.0, {brows: 'worried', pupils: [0.3, 0.3], headTilt: -4})}
					{P(c, 'stepmother', 520, 1610, 1.0, {brows: glare ? 'angry' : 'flat', pupils: glare ? [1, 0.5] : [0.2, 0], mouth: glare ? 'frown' : 'line', headTilt: glare ? 8 : 0})}
					{P(c, 'vasilisa', 850, 1640, 0.82, {...girlOver(c, o), pupils: [-0.8, 0], holdL: <Doll x={0} y={30} s={0.2} eyes={0} f={c.f} />, armAngles: [16, 40, 8, 4]})}
				</>
			);
		} else if (scene === 'candles') {
			// She walks left along the table and pinches out each candle as her hand reaches it.
			const sx = candleWalk(c.u);
			const bob = Math.abs(Math.sin(c.f / 3.2));
			people = P(c, 'stepmother', sx, 1620, 1.05, {brows: 'angry', step: c.f / 3.2, armAngles: [78 - 6 * bob, 18, 8, 4], pupils: [-1, 0.2], headTilt: -6, mouth: 'line'});
		} else if (scene === 'door') {
			const k = ease(clamp(c.u * 2.2));
			const speak = !!o.speak;
			people = (
				<>
					{P(c, 'stepmother', speak ? 620 : lerp(540, 640, k), 1620, 1.05, {brows: 'angry', mouth: 'frown', armAngles: speak ? [8, 4, 90, 0] : [8, 4, lerp(40, 85, k), lerp(50, 0, k)], pupils: [1, 0]})}
					{P(c, 'vasilisa', speak ? 960 : lerp(760, 940, k), 1600, 0.85, {...girlOver(c, o), eyeState: 'wide', pupils: [-1, 0], lean: speak ? 0 : lerp(0, 14, k), armAngles: [50, 30, 50, 30]})}
				</>
			);
		} else if (scene === 'reach') {
			const k = ease(clamp(c.u * 1.4));
			people = P(c, 'stepmother', 640, 1640, 1.1, {brows: 'flat', mouth: 'line', armAngles: [lerp(20, 72, k), lerp(30, 8, k), 8, 4], pupils: [-1, 0.5], headTilt: -6, eyeState: turn > 0.5 ? 'wide' : undefined});
		} else if (scene === 'run') {
			const x = lerp(200, 980, c.u);
			people = P(c, 'stepmother', x, 1660, 1.05, {step: c.f / 2.2, lean: 8, brows: 'worried', eyeState: 'wide', mouth: 'frown', armAngles: [50, 70, 50, 70], pupils: [-1, 0], headTilt: -10});
			beam = [x, headPoint({...step}, x, 1660, 1.05)[1]];
		} else if (scene === 'hide') {
			const found = !!o.found;
			people = (
				<g>
					{P(c, 'stepmother', 860, 1880, 0.95, {brows: 'worried', eyeState: 'wide', armAngles: [6, 4, 6, 4], pupils: [-0.8, 0], headTilt: 6, sweat: 0.6})}
					<Boil id="boil">
						<rect x={640} y={1330} width={480} height={700} fill="#4a3322" {...ink} />
						<path d="M660 1400 L1080 1400" stroke="#2e1f14" strokeWidth={10} />
						<rect x={840} y={1430} width={60} height={40} fill="#c9a54a" {...ink} strokeWidth={4} />
					</Boil>
				</g>
			);
			const sweep = found ? ease(clamp(c.u * 3)) : 0.5 + 0.5 * Math.sin(c.f / 14);
			beam = found ? [lerp(700, 860, sweep), 1290] : [lerp(-100, 640, sweep), 1500];
		}
		// Candles: lit before that night; she puts them out one by one; after that the house stays dark.
		const out = scene === 'candles' ? CANDLE_OUT.filter((t) => c.u >= t).length : 0;
		const afterDark = scene === 'door' || skullOn;
		const dark = skullOn ? 1 : scene === 'door' ? 1.6 : scene === 'candles' ? out / 4 : 0;
		const candles = scene === 'candles' ? CANDLE_X.map((_, i) => (c.u >= CANDLE_OUT[3 - i] ? 0 : 1)) : scene === 'door' ? [0, 0, 0, 0] : afterDark ? [-1, -1, -1, -1] : [1, 1, 1, 1];
		return {
			frame: {zoom: pushIn(c.lf, c.len, z0, z0 * num(o, 'push', 1.07)), focus: [540, num(o, 'fy', 1250)], ...sway(c.f, 0.5), dx: o.shake ? (rand(c.f, 3) - 0.5) * 12 : 0},
			body: (
				<>
					<Interior c={c} candles={candles} door={scene === 'door' ? (o.speak ? 1 : ease(clamp(c.u * 3))) : 0} />
					{people}
					{dark ? <rect x={-400} y={-400} width={W + 800} height={H + 800} fill="#04060a" opacity={0.35 * dark} /> : null}
					{scene === 'door' ? <Light x={850} y={950} r={650} color={MOON} a={0.3 * ease(clamp(c.u * 3 + (o.speak ? 1 : 0)))} /> : null}
					{skullOn ? (
						<>
							<Skull x={sk[0]} y={sk[1]} s={0.6} lit={1} turn={turn} f={c.f} flame />
							<Light x={sk[0]} y={sk[1]} r={700} color={FIRE} a={0.35} />
						</>
					) : null}
					{beam ? (
						<g style={{mixBlendMode: 'screen'}} opacity={0.5 + 0.2 * flick(c.f, 4)}>
							{[-1, 1].map((k) => (
								<path key={k} d={`M${sk[0] + k * 15} ${sk[1] - 10} L${beam![0] - 70} ${beam![1] + 60} L${beam![0] + 70} ${beam![1] - 60} Z`} fill={EMBER} opacity={0.18} />
							))}
							<Light x={beam[0]} y={beam[1]} r={200} color={FIRE} a={0.5} />
						</g>
					) : null}
					<Dark x={540} y={1250} r={1100} d={skullOn ? 0.7 : 0.6} />
				</>
			),
		};
	},
	// Close on the wooden doll in someone's hands. opt: hands (mother|girl), feed, open (eyes from..to), whisper.
	doll: (c) => {
		const o = c.opt;
		const mother = str(o, 'hands', 'girl') === 'mother';
		const eyes = lerp(num(o, 'eyes0', 0), num(o, 'eyes1', 0), ease(clamp((c.u - 0.2) * 2)));
		const talk = c.speaking === 'doll' ? clamp(c.v * 2.5) : 0;
		const feed = !!o.feed;
		const bread = feed ? lerp(-260, 0, ease(clamp(c.u * 2))) : 0;
		return {
			frame: {zoom: pushIn(c.lf, c.len, num(o, 'zoom', 1.15), num(o, 'zoom', 1.15) * num(o, 'push', 1.1)), focus: [540, 980], ...sway(c.f, 0.5)},
			body: (
				<>
					<rect x={-400} y={-400} width={W + 800} height={H + 800} fill="#1c130d" />
					<Light x={300} y={500} r={900} color={FIRE} a={0.4 * flick(c.f, 2)} />
					<Hands y={1060} skin={mother ? '#d9c8b8' : '#e7c4a2'} shade={mother ? '#b3a090' : '#c29d7c'}>
						<Doll x={540} y={1000} s={1.25} eyes={eyes} talk={talk} f={c.f} />
					</Hands>
					{feed ? (
						<Boil id="boil">
							<g transform={`translate(${760 + bread * 0.4} ${930 - bread * 0.2})`}>
								<path d="M-60 -20 Q -50 -50 0 -46 Q 50 -50 60 -20 L 50 30 L -50 30 Z" fill="#c7914e" {...ink} />
							</g>
							{Array.from({length: 6}, (_, i) => {
								const t = ((c.f / 20 + i / 6) % 1) * clamp(c.u * 3 - 1);
								return <circle key={i} cx={640 + i * 14} cy={980 + t * 300} r={6} fill="#c7914e" opacity={1 - t} />;
							})}
						</Boil>
					) : null}
					<Dark x={540} y={980} r={900} d={0.78} />
				</>
			),
		};
	},
	// The fence of bones. opt: lit0/lit1 (fraction of skulls lit, moving through the line), girl, close, tear.
	fence: (c) => {
		const o = c.opt;
		const lit = lerp(num(o, 'lit0', 0), num(o, 'lit1', 0), ease(clamp((c.u - 0.1) * 1.4)));
		const close = !!o.close;
		const tear = !!o.tear;
		const tk = tear ? ease(clamp((c.u - 0.15) * 2.2)) : 0;
		const p0 = fencePosts[0];
		// Where the torn skull ends up: in the girl's hands when she is there.
		const dest = o.girl ? {x: 800, y: 1470, s: 0.6} : {x: 560, y: 1350, s: 1.1};
		const held = tear && o.girl ? ease(clamp((tk - 0.75) * 4)) : 0;
		return {
			frame: {
				zoom: close ? pushIn(c.lf, c.len, 1.7, 1.85) : pushIn(c.lf, c.len, num(o, 'zoom', 1.0), num(o, 'zoom', 1.0) * 1.08),
				focus: close ? [p0.x + 160, p0.y - 420 * p0.s + 120] : [540, 1150],
				target: close ? [540, 900] : undefined,
				...sway(c.f, 0.5),
			},
			body: (
				<>
					<ForestBg c={c} />
					<Fence c={c} lit={lit} torn={tear ? 0 : -1} />
					{o.girl && tear ? P(c, 'vasilisa', 800, 1740, 0.95, {...girlOver(c, o), eyeState: 'wide', pupils: [-0.8, -0.6], armAngles: [lerp(14, 8, held), lerp(10, -62, held), lerp(14, 8, held), lerp(10, -62, held)]}) : null}
					{tear ? (
						<g>
							<Skull x={lerp(p0.x, dest.x, tk)} y={lerp(p0.y - 420 * p0.s, dest.y, tk)} s={lerp(p0.s, dest.s, tk)} lit={1} f={c.f} flame />
							{(() => {
								const sx = lerp(p0.x, dest.x, tk);
								const sy = lerp(p0.y - 420 * p0.s, dest.y, tk);
								const ss = lerp(p0.s, dest.s, tk);
								const hx = sx - 20 * ss;
								const hy = sy - 100 * ss;
								return (
									<Boil id="boil">
										<path d={`M-200 -300 L${hx - 120} ${hy - 160}`} stroke={C.ink} strokeWidth={84} strokeLinecap="round" />
										<path d={`M-200 -300 L${hx - 120} ${hy - 160}`} stroke="#3a2a22" strokeWidth={70} strokeLinecap="round" />
										<path d={`M${hx - 120} ${hy - 160} L${hx} ${hy}`} stroke={C.ink} strokeWidth={44} strokeLinecap="round" />
										<path d={`M${hx - 120} ${hy - 160} L${hx} ${hy}`} stroke="#9aa384" strokeWidth={32} strokeLinecap="round" />
										{[-2, -1, 0, 1].map((k) => (
											<path key={k} d={`M${hx + k * 14} ${hy} q ${40 + k * 18} ${10} ${46 + k * 24} ${70 + Math.abs(k) * 6}`} stroke={C.ink} strokeWidth={20} fill="none" strokeLinecap="round" />
										))}
										{[-2, -1, 0, 1].map((k) => (
											<path key={'f' + k} d={`M${hx + k * 14} ${hy} q ${40 + k * 18} ${10} ${46 + k * 24} ${70 + Math.abs(k) * 6}`} stroke="#9aa384" strokeWidth={10} fill="none" strokeLinecap="round" />
										))}
									</Boil>
								);
							})()}
						</g>
					) : null}
					{o.girl && !tear ? P(c, 'vasilisa', 540, 1900, 1.25, {back: true, armAngles: [12, 6, 12, 6]}) : null}
					<ForestFront c={c} />
					<Dark x={close ? p0.x : 540} y={close ? p0.y - 400 : 1150} r={1100} d={0.7} />
				</>
			),
		};
	},
	// Inside the witch's hut: the pile of poppy seeds and dirt. opt: pour, sorted, girl.
	seeds: (c) => {
		const o = c.opt;
		const sorted = !!o.sorted;
		const pour = !!o.pour;
		const g = pour ? ease(clamp(c.u * 1.3)) : 1;
		return {
			frame: {zoom: pushIn(c.lf, c.len, num(o, 'zoom', 1.05), num(o, 'zoom', 1.05) * 1.08), focus: [540, 1250], ...sway(c.f, 0.4)},
			body: (
				<>
					<rect x={-400} y={-400} width={W + 800} height={H + 800} fill={sorted ? '#4a3626' : '#22160e'} />
					<Boil id="boilBack">
						{Array.from({length: 9}, (_, i) => (
							<path key={i} d={`M-400 ${200 + i * 140} Q 540 ${190 + i * 140} 1500 ${200 + i * 140}`} stroke="#1a110a" strokeWidth={14} fill="none" />
						))}
						<rect x={-400} y={1420} width={W + 800} height={800} fill={sorted ? '#5a4430' : '#2e1f14'} {...ink} />
						{/* the oven, glowing */}
						<path d="M760 1420 L760 900 Q 900 820 1100 900 L1100 1420 Z" fill="#6a625a" {...ink} />
						<path d="M840 1420 L840 1220 Q 920 1170 1000 1220 L1000 1420 Z" fill={FIRE} opacity={0.8 * flick(c.f, 5)} />
						{/* skulls on a shelf */}
						<rect x={60} y={620} width={460} height={20} fill="#3a2818" {...ink} />
						{/* window */}
						<rect x={140} y={300} width={200} height={240} fill={sorted ? '#f3c27a' : '#0e1a24'} {...ink} />
					</Boil>
					{[120, 260, 400].map((x, i) => (
						<Skull key={x} x={x + 40} y={575} s={0.4} lit={sorted ? 0 : 0.7} f={c.f} salt={i} />
					))}
					<Light x={920} y={1300} r={700} color={FIRE} a={0.4 * flick(c.f, 5)} />
					{sorted ? <Light x={240} y={420} r={800} color="#ffcf8a" a={0.4} /> : null}
					<Boil id="boil">
						{sorted ? (
							<>
								<path d="M180 1560 Q 300 1380 420 1560 Z" fill="#1a1414" {...ink} />
								<path d="M520 1560 Q 660 1360 800 1560 Z" fill="#6a4a2a" {...ink} />
							</>
						) : (
							<path d={`M${540 - 380 * g} 1580 Q 540 ${1580 - 520 * g} ${540 + 380 * g} 1580 Z`} fill="#3a2a22" {...ink} />
						)}
					</Boil>
					{!sorted
						? Array.from({length: 80}, (_, i) => {
								const a = rand(i, 1) * Math.PI;
								const r = rand(i, 2) * 360 * g;
								return <circle key={i} cx={540 + Math.cos(a) * r} cy={1575 - Math.sin(a) * r * 1.2 * (0.3 + 0.7 * (1 - r / 380))} r={4} fill={i % 3 ? '#0e0a0a' : '#6a4a2a'} />;
							})
						: null}
					{pour && c.u < 0.85 ? (
						<g>
							<Boil id="boil">
								<path d="M440 260 Q 540 200 660 280 L 620 420 Q 540 450 470 410 Z" fill="#7a6040" {...ink} />
							</Boil>
							{Array.from({length: 40}, (_, i) => {
								const t = (c.f / 12 + i / 40) % 1;
								return <circle key={i} cx={545 + (rand(i, 4) - 0.5) * 40} cy={430 + t * (1580 - 520 * g - 430)} r={5} fill={i % 2 ? '#0e0a0a' : '#6a4a2a'} />;
							})}
						</g>
					) : null}
					{o.girl ? P(c, 'vasilisa', 860, 1720, 0.9, {...girlOver(c, o), pupils: [-0.8, 0.6], headTilt: -8}) : null}
					{sorted && o.doll ? <Doll x={460} y={1610} s={0.28} eyes={0} f={c.f} /> : null}
					<Dark x={540} y={1250} r={1100} d={sorted ? 0.4 : 0.7} />
				</>
			),
		};
	},
	// Vasilisa's face. opt: light (fire|skull|moon), eyes, lx, brows.
	girl: (c) => {
		const o = c.opt;
		const s = 2.3;
		const over = girlOver(c, o);
		const hp = headPoint({...(c.cast.vasilisa ?? {}), ...over}, 540, 2600, s);
		const light = str(o, 'light', 'fire');
		const col = light === 'moon' ? MOON : FIRE;
		return {
			frame: {zoom: pushIn(c.lf, c.len, num(o, 'zoom', 1.0), num(o, 'zoom', 1.0) * 1.08), focus: [hp[0], hp[1] + 150], target: [540, 960], ...sway(c.f, 0.5)},
			body: (
				<>
					<rect x={-400} y={-400} width={W + 800} height={H + 800} fill="#1a110c" />
					<Light x={hp[0] - 300} y={hp[1]} r={900} color={col} a={0.45 * flick(c.f, 2)} />
					{P(c, 'vasilisa', 540, 2600, s, over)}
					<Dark x={hp[0]} y={hp[1] + 100} r={900} d={0.75} />
				</>
			),
		};
	},
	// The burning skull held in the girl's hands. opt: turn (0..1 through the line), walk, room.
	skull: (c) => {
		const o = c.opt;
		const turn = o.turn ? ease(clamp((c.u - 0.25) * 2.5)) : 0;
		const walk = !!o.walk;
		const bob = walk ? 12 * Math.sin(c.f / 4) : 0;
		return {
			frame: {zoom: pushIn(c.lf, c.len, num(o, 'zoom', 1.1), num(o, 'zoom', 1.1) * num(o, 'push', 1.1)), focus: [540, 960], ...sway(c.f, 0.6), dy: bob},
			body: (
				<>
					{o.room ? <Interior c={c} /> : <ForestBg c={c} />}
					<rect x={-400} y={-400} width={W + 800} height={H + 800} fill="#04060a" opacity={0.55} />
					<Hands y={1120} skin="#e7c4a2" shade="#c29d7c">
						<g transform={`rotate(${turn * -28} 540 1100)`}>
							<Skull x={540} y={1060} s={2.3} lit={1} turn={-turn} f={c.f} flame />
						</g>
					</Hands>
					<Light x={540} y={1000} r={1000} color={FIRE} a={0.35 * flick(c.f, 1)} />
					<Dark x={540} y={1000} r={1000} d={0.65} />
				</>
			),
		};
	},
};
