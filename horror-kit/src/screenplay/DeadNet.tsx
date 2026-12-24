import React from 'react';
import {Character} from '../rig/Character';
import type {CharacterProps} from '../rig/Character';
import {Boil, rand} from '../fx/Fx';
import {lerp, pushIn, snap, sway} from '../motion/motion';
import {headPoint} from '../story/cast';
import {C, H, W} from '../style/palette';
import {clamp, ease, look, num, str} from './common';
import type {Ctx, Opt, Shot} from './common';

// Sets for "the dead internet" story: screens (message board, decoder, comment feeds), the narrator's
// dark room with two computers, the reflection in the dead monitor, nightmares, the drive, the void.

const MONO = '"Menlo", "Courier New", monospace';
const SANS = '"Arial Rounded MT Bold", "Arial Black", Arial, sans-serif';
const ink = {stroke: C.ink, strokeWidth: 6, strokeLinejoin: 'round' as const, strokeLinecap: 'round' as const};

// ---------- codes -------------------------------------------------------------------------
export const hexOf = (t: string) => Array.from(t).map((ch) => ch.charCodeAt(0).toString(16).toUpperCase().padStart(2, '0')).join(' ');
export const binOf = (t: string) => Array.from(t).map((ch) => ch.charCodeAt(0).toString(2).padStart(8, '0')).join(' ');
const plain = (t: string) => t.replace(/[’‘]/g, "'").replace(/[“”]/g, '"').replace(/…/g, '...');
const codeOf = (who: string, text: string) => (/^bin/i.test(who) ? binOf(plain(text)) : hexOf(plain(text)));
const decode = (code: string) => {
	const parts = code.trim().split(/\s+/);
	const bin = parts.every((p) => /^[01]{8}$/.test(p));
	return parts.map((p) => String.fromCharCode(parseInt(p, bin ? 2 : 16))).join('');
};
// Break text into lines of at most n characters (on spaces).
const wrap = (t: string, n: number) => {
	const out: string[] = [];
	let line = '';
	for (const w of t.split(' ')) {
		if ((line + ' ' + w).trim().length > n && line) {
			out.push(line);
			line = w;
		} else line = (line + ' ' + w).trim();
	}
	if (line) out.push(line);
	return out;
};
const typed = (t: string, k: number) => t.slice(0, Math.round(t.length * clamp(k)));

// ---------- light -------------------------------------------------------------------------
let gid = 0;
const Light: React.FC<{x: number; y: number; r: number; color: string; a?: number}> = ({x, y, r, color, a = 0.5}) => {
	const id = `lt${gid++ % 1000}`;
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
	const id = `dk${gid++ % 1000}`;
	return (
		<>
			<defs>
				<radialGradient id={id} cx={x} cy={y} r={r} gradientUnits="userSpaceOnUse">
					<stop offset="0" stopColor="#05060a" stopOpacity={0} />
					<stop offset="0.55" stopColor="#05060a" stopOpacity={d * 0.55} />
					<stop offset="1" stopColor="#05060a" stopOpacity={d} />
				</radialGradient>
			</defs>
			<rect x={-400} y={-400} width={W + 800} height={H + 800} fill={`url(#${id})`} />
		</>
	);
};
const GLOW = {deep: '#59e3b4', normal: '#a9cdfa', off: '#000000'} as const;

// ---------- people -------------------------------------------------------------------------
const P = (c: Ctx, id: string, x: number, y: number, s: number, over: Partial<CharacterProps> = {}) => (
	<Boil id="boil">
		<Character {...look(c, id, over)} x={x} y={y} scale={s} />
	</Boil>
);
const faceOver = (c: Ctx, o: Opt = c.opt): Partial<CharacterProps> => ({
	brows: str(o, 'brows', 'flat') as CharacterProps['brows'],
	eyeState: (str(o, 'eyes', '') || undefined) as CharacterProps['eyeState'],
	pupils: [num(o, 'lx', 0) + (o.dart ? 0.5 * Math.sin(c.f / 5) : 0), num(o, 'ly', 0)],
	headTilt: num(o, 'tilt', 0) + 1.4 * Math.sin(c.f / 19),
	sweat: o.sweat ? clamp(num(o, 'sweat', 0) + 0.3 * c.u) : 0,
});
// The woman he keeps seeing: bloodied and broken. Drawn around her head and dress.
const Blood: React.FC<{c: Ctx; x: number; y: number; s: number}> = ({c, x, y, s}) => {
	const p = c.cast.girl ?? {};
	const [hx, hy] = headPoint(p, x, y, s);
	return (
		<g opacity={0.9}>
			<path d={`M${hx - 30 * s} ${hy - 70 * s} q ${-6 * s} ${50 * s} ${-14 * s} ${120 * s} q ${-2 * s} ${14 * s} ${8 * s} ${10 * s} q ${8 * s} ${-40 * s} ${16 * s} ${-128 * s} Z`} fill="#6e0f12" />
			<path d={`M${hx + 26 * s} ${hy + 40 * s} q ${4 * s} ${30 * s} ${-2 * s} ${60 * s}`} stroke="#6e0f12" strokeWidth={7 * s} fill="none" strokeLinecap="round" />
			<ellipse cx={x - 20 * s} cy={y - (p.height ?? 560) * 0.45 * s} rx={60 * s} ry={90 * s} fill="#5a0c10" opacity={0.75} />
			<ellipse cx={x + 40 * s} cy={y - (p.height ?? 560) * 0.2 * s} rx={40 * s} ry={50 * s} fill="#5a0c10" opacity={0.6} />
		</g>
	);
};
const girl = (c: Ctx, x: number, y: number, s: number, over: Partial<CharacterProps> = {}) => (
	<g>
		{P(c, 'girl', x, y, s, {headTilt: 17 + 2 * Math.sin(c.f / 23), armAngles: [6, 28, 3, -24], eyeState: 'hollow', ...over})}
		<Blood c={c} x={x} y={y} s={s} />
	</g>
);

// ---------- the narrator's room ------------------------------------------------------------
const Room: React.FC<{glow: string; a?: number}> = ({glow, a = 1}) => (
	<g>
		<rect x={-300} y={-300} width={W + 600} height={H + 600} fill="#141821" />
		<Boil id="boilBack">
			<rect x={-300} y={1380} width={W + 600} height={900} fill="#0f1117" {...ink} />
			{/* poster, shelf, door */}
			<rect x={110} y={420} width={250} height={340} fill="#232a36" {...ink} />
			<path d="M150 700 L230 520 L300 640 L330 600 L340 700 Z" fill="#2f3848" />
			<rect x={420} y={560} width={260} height={18} fill="#2a2420" {...ink} />
			{[0, 1, 2, 3, 4, 5].map((i) => (
				<rect key={i} x={430 + i * 38} y={480 + (i % 2) * 14} width={30} height={80 - (i % 2) * 14} fill={['#3b2e2a', '#28323d', '#3a3a2a'][i % 3]} {...ink} strokeWidth={4} />
			))}
			<rect x={760} y={380} width={300} height={1010} fill="#191d26" {...ink} />
			<circle cx={800} cy={900} r={12} fill="#2b2f38" {...ink} strokeWidth={4} />
		</Boil>
		<Light x={540} y={900} r={900} color={glow} a={0.28 * a} />
	</g>
);
// Sitting at the desk, seen from the screen: face lit by the monitor.
const seated = (c: Ctx, o: Opt, glow: string, s = 1.55, x = 540) => {
	const y = 1880;
	const lean = num(o, 'lean', 0);
	const breathe = o.breath ? 6 * Math.sin(c.f / 3) : 2 * Math.sin(c.f / 20);
	const over = faceOver(c, o);
	const hp = headPoint({...c.cast.me, ...over}, x, y, s);
	return {
		hp,
		body: (
			<g transform={`translate(0 ${breathe}) rotate(${lean} ${x} ${y})`}>
				{P(c, 'me', x, y, s, {...over, armAngles: [10, -38, 10, -38]})}
				<Light x={hp[0]} y={hp[1] + 30} r={420} color={glow} a={0.5} />
			</g>
		),
	};
};
const DeskEdge: React.FC<{glow: string; hands?: number}> = ({glow, hands = 0}) => (
	<g>
		<rect x={-300} y={1500} width={W + 600} height={700} fill="#1c1712" {...ink} />
		<rect x={-300} y={1500} width={W + 600} height={26} fill="#2c241b" />
		{/* back of the monitor */}
		<path d="M180 1940 L250 1440 L830 1440 L900 1940 Z" fill="#0c0d10" {...ink} />
		<path d="M250 1440 L830 1440" stroke={glow} strokeWidth={10} opacity={0.5} />
		{hands ? null : null}
	</g>
);

// ---------- screens ------------------------------------------------------------------------
type Post = {who: string; text?: string; code?: string; at?: number; dec?: number; plain?: boolean; garble?: boolean};
const HANDLE: Record<string, string> = {'HEX-1': '#7fe08c', 'HEX-2': '#ff8f7a', 'BIN-1': '#f2c38f', 'BIN-2': '#b9c8ff', YOU: '#f4f1e8', NEWBIE: '#f4f1e8', '???': '#9a9a9a'};
const SX0 = 60;
const SX1 = 1020;
const SY0 = 250;
const SY1 = 1230;

const Bezel: React.FC<{children: React.ReactNode; bg: string; on?: number}> = ({children, bg, on = 1}) => (
	<g>
		<rect x={-300} y={-300} width={W + 600} height={H + 600} fill="#07080b" />
		<rect x={SX0 - 40} y={SY0 - 40} width={SX1 - SX0 + 80} height={SY1 - SY0 + 80} rx={26} fill="#111216" {...ink} />
		<defs>
			<clipPath id="scr">
				<rect x={SX0} y={SY0} width={SX1 - SX0} height={SY1 - SY0} rx={8} />
			</clipPath>
		</defs>
		<g clipPath="url(#scr)">
			<rect x={SX0} y={SY0} width={SX1 - SX0} height={SY1 - SY0} fill={bg} />
			<g opacity={on}>{children}</g>
			{Array.from({length: 49}, (_, i) => (
				<rect key={i} x={SX0} y={SY0 + i * 20} width={SX1 - SX0} height={3} fill="#000" opacity={0.12} />
			))}
			<path d={`M${SX0} ${SY0} L${SX0 + 380} ${SY0} L${SX0} ${SY0 + 520} Z`} fill="#fff" opacity={0.035} />
		</g>
		{/* desk and keyboard below */}
		<rect x={-300} y={1330} width={W + 600} height={800} fill="#16120e" {...ink} />
		<rect x={150} y={1420} width={780} height={150} rx={14} fill="#1d1e22" {...ink} />
		{Array.from({length: 36}, (_, i) => (
			<rect key={i} x={175 + (i % 12) * 62} y={1440 + Math.floor(i / 12) * 42} width={50} height={32} rx={5} fill="#2a2b31" />
		))}
	</g>
);
// Two hands on the keys (seen from behind the monitor's light).
const TypingHands: React.FC<{f: number; on: boolean; skin: string; sleeve: string}> = ({f, on, skin, sleeve}) => (
	<g>
		{[-1, 1].map((side) => {
			const bob = on ? 10 * Math.abs(Math.sin(f / (side > 0 ? 2.1 : 2.6))) : 0;
			const x = 540 + side * 190;
			return (
				<g key={side} transform={`translate(${x} ${1500 - bob})`}>
					<path d={`M${side * 40} 60 L${side * 160} 460 L${side * -10} 460 L${side * -70} 60 Z`} fill={sleeve} {...ink} />
					<ellipse cx={0} cy={30} rx={78} ry={52} fill={skin} {...ink} />
					{[-2, -1, 0, 1].map((k) => (
						<path key={k} d={`M${k * 30 + 12} 0 q 0 -40 4 -52`} stroke={skin} strokeWidth={24} strokeLinecap="round" fill="none" />
					))}
				</g>
			);
		})}
	</g>
);

const Board: React.FC<{c: Ctx; posts: Post[]; compose?: string; k?: number; title?: string; gone?: boolean}> = ({c, posts, compose, k = 0, title, gone}) => {
	const blocks: {h: number; el: (y: number) => React.ReactNode}[] = [];
	posts.forEach((p, i) => {
		const at = p.at ?? 0;
		if (c.u < at) return;
		const appear = clamp((c.u - at) * 14);
		const code = p.garble ? Array.from({length: 46}, (_, j) => '▓░▒#¤§∆Ω¥ж'[Math.floor(rand(i, j, Math.floor(c.f / 3)) * 11)]).join('') : p.code ?? (p.text && !p.plain ? codeOf(p.who, p.text) : '');
		const codeLines = code ? wrap(code, /^[01]/.test(code) ? 54 : 56) : [];
		const shown = p.text ? (p.plain ? typed(p.text, (c.u - at) * 4) : p.dec !== undefined ? typed(plain(p.text), (c.u - p.dec) * 3.2) : '') : '';
		const engLines = shown ? wrap(shown, 44) : [];
		const h = 64 + codeLines.length * 34 + engLines.length * 44 + 28;
		blocks.push({
			h,
			el: (y) => (
				<g key={i} opacity={appear} transform={`translate(${(1 - appear) * 30} 0)`}>
					<rect x={SX0 + 24} y={y} width={SX1 - SX0 - 48} height={h - 16} rx={8} fill="#121a15" stroke="#1f3328" strokeWidth={3} />
					<text x={SX0 + 46} y={y + 42} fontFamily={MONO} fontSize={28} fontWeight={700} fill={HANDLE[p.who] ?? '#8fd6a8'}>
						{p.who === '???' ? 'anon' : p.who}
						<tspan fill="#4c6b58" fontWeight={400}>{'  ·  #' + (4100 + i * 7)}</tspan>
					</text>
					{codeLines.map((l, j) => (
						<text key={j} x={SX0 + 46} y={y + 84 + j * 34} fontFamily={MONO} fontSize={26} fill="#9de8bf">
							{l}
						</text>
					))}
					{engLines.map((l, j) => (
						<text key={'e' + j} x={SX0 + 46} y={y + 92 + codeLines.length * 34 + j * 44} fontFamily={SANS} fontSize={34} fill="#f5d547">
							{(j === 0 && !p.plain ? '» ' : '') + l}
						</text>
					))}
				</g>
			),
		});
	});
	const bottom = compose !== undefined ? SY1 - 150 : SY1 - 20;
	let y = bottom;
	const placed = blocks.reverse().map((b) => {
		y -= b.h;
		return b.el(y);
	});
	return (
		<g>
			<rect x={SX0} y={SY0} width={SX1 - SX0} height={78} fill="#0d130f" />
			<text x={SX0 + 30} y={SY0 + 50} fontFamily={MONO} fontSize={26} fill="#4f8a6a">
				{'⛬ ' + (title ?? 'qz7x4ml2b3kvo9ad.onion/board/untitled')}
			</text>
			{gone ? (
				<g>
					<text x={540} y={700} textAnchor="middle" fontFamily={MONO} fontSize={58} fill="#9de8bf">
						Onion site not found
					</text>
					<text x={540} y={780} textAnchor="middle" fontFamily={MONO} fontSize={28} fill="#4f8a6a">
						The page you were looking for does not exist.
					</text>
				</g>
			) : (
				placed
			)}
			{compose !== undefined ? (
				<g>
					<rect x={SX0 + 24} y={SY1 - 130} width={SX1 - SX0 - 48} height={110} rx={10} fill="#0a0f0c" stroke="#3f7a5a" strokeWidth={4} />
					{wrap(typed(compose, k), 46).slice(-2).map((l, j, all) => (
						<text key={j} x={SX0 + 48} y={SY1 - 86 + j * 44 - (all.length - 1) * 0} fontFamily={MONO} fontSize={32} fill="#e9f7ee">
							{l + (j === all.length - 1 && Math.floor(c.f / 15) % 2 ? '▌' : '')}
						</text>
					))}
				</g>
			) : null}
		</g>
	);
};

type Comment = {name: string; text?: string; code?: string; likes?: number; bot?: boolean; gone?: boolean; at?: number};
const Feed: React.FC<{c: Ctx; site: string; comments: Comment[]; hl?: number; flood?: boolean; title?: string}> = ({c, site, comments, hl = -1, flood, title}) => {
	const photo = site === 'photo';
	const scroll = flood ? c.u * 900 : 0;
	return (
		<g>
			<rect x={SX0} y={SY0} width={SX1 - SX0} height={SY1 - SY0} fill="#f1f1f1" />
			<rect x={SX0} y={SY0} width={SX1 - SX0} height={70} fill="#ffffff" />
			<rect x={SX0 + 200} y={SY0 + 16} width={560} height={40} rx={20} fill="#e6e6e6" />
			<text x={SX0 + 30} y={SY0 + 48} fontFamily={SANS} fontSize={30} fill="#333">
				{photo ? '◎ photos' : '▶ videos'}
			</text>
			<g transform={`translate(0 ${-scroll})`}>
				{photo ? (
					// a fantasy trading card someone posted
					<g>
						<rect x={290} y={SY0 + 100} width={500} height={500} fill="#262626" />
						<rect x={390} y={SY0 + 120} width={300} height={430} rx={18} fill="#c9b27a" stroke="#222" strokeWidth={6} />
						<rect x={410} y={SY0 + 175} width={260} height={190} fill="#5b6f88" stroke="#222" strokeWidth={4} />
						<path d={`M420 ${SY0 + 360} L500 ${SY0 + 250} L540 ${SY0 + 300} L600 ${SY0 + 220} L660 ${SY0 + 360} Z`} fill="#33402f" />
						<path d={`M520 ${SY0 + 240} q 30 -40 60 -10 q -20 0 -30 20 Z`} fill="#7a1f1f" />
						<rect x={410} y={SY0 + 380} width={260} height={150} fill="#e9dfc3" stroke="#222" strokeWidth={4} />
						{[0, 1, 2].map((i) => (
							<rect key={i} x={425} y={SY0 + 400 + i * 30} width={220 - i * 40} height={12} fill="#9b8e6e" />
						))}
						<text x={SX0 + 30} y={SY0 + 660} fontFamily={SANS} fontSize={34} fill="#222">
							{'♡  💬  ↗'}
						</text>
					</g>
				) : (
					<g>
						<rect x={SX0} y={SY0 + 70} width={SX1 - SX0} height={500} fill="#111" />
						<path d={`M500 ${SY0 + 270} L600 ${SY0 + 320} L500 ${SY0 + 370} Z`} fill="#fff" opacity={0.85} />
						<rect x={SX0} y={SY0 + 560} width={(SX1 - SX0) * 0.36} height={10} fill="#d33" />
						<text x={SX0 + 30} y={SY0 + 630} fontFamily={SANS} fontSize={36} fill="#111">
							{title ?? 'new video'}
						</text>
						<text x={SX0 + 30} y={SY0 + 674} fontFamily={SANS} fontSize={26} fill="#777">
							{`${(1.2 + c.u * (flood ? 4 : 0.01)).toFixed(1)}M views`}
						</text>
					</g>
				)}
				{comments.map((m, i) => {
					if (c.u < (m.at ?? 0)) return null;
					const y = SY0 + 720 + i * 132;
					const t = m.code ?? m.text ?? '';
					const lines = wrap(t, m.code ? 50 : 38).slice(0, 3);
					return (
						<g key={i} opacity={m.gone ? 0 : 1}>
							{i === hl ? <rect x={SX0 + 10} y={y - 46} width={SX1 - SX0 - 20} height={124} rx={10} fill="#ffe1e1" stroke="#d33" strokeWidth={4} /> : null}
							<circle cx={SX0 + 60} cy={y} r={32} fill="#b9b9b9" />
							<circle cx={SX0 + 60} cy={y - 8} r={12} fill="#e8e8e8" />
							<path d={`M${SX0 + 38} ${y + 22} q 22 -26 44 0`} fill="#e8e8e8" />
							<text x={SX0 + 112} y={y - 10} fontFamily={SANS} fontSize={24} fill="#555">
								{'@' + m.name}
							</text>
							{lines.map((l, j) => (
								<text key={j} x={SX0 + 112} y={y + 26 + j * 32} fontFamily={m.code ? MONO : SANS} fontSize={m.code ? 24 : 30} fill="#111">
									{l}
								</text>
							))}
							<text x={SX1 - 30} y={y - 10} textAnchor="end" fontFamily={SANS} fontSize={24} fill="#999">
								{'♡ ' + Math.round((m.likes ?? 0) * (flood ? 1 + c.u * 30 : 1))}
							</text>
						</g>
					);
				})}
			</g>
		</g>
	);
};

const Decoder: React.FC<{c: Ctx; code: string; mode: string}> = ({c, code, mode}) => {
	const out = decode(code);
	const press = c.u > 0.18 && c.u < 0.24;
	const k = clamp((c.u - 0.26) / 0.4);
	return (
		<g>
			<rect x={SX0} y={SY0} width={SX1 - SX0} height={SY1 - SY0} fill="#e9ecef" />
			<text x={SX0 + 40} y={SY0 + 80} fontFamily={SANS} fontSize={42} fill="#222">
				{mode.startsWith('BIN') ? 'Binary to Text Converter' : 'Hex to Text Decoder'}
			</text>
			<rect x={SX0 + 40} y={SY0 + 120} width={880} height={300} rx={10} fill="#fff" stroke="#adb5bd" strokeWidth={3} />
			{wrap(code, mode.startsWith('BIN') ? 54 : 52).slice(0, 7).map((l, j) => (
				<text key={j} x={SX0 + 62} y={SY0 + 170 + j * 38} fontFamily={MONO} fontSize={26} fill="#333">
					{l}
				</text>
			))}
			<rect x={SX0 + 40} y={SY0 + 450} width={260} height={84} rx={12} fill={press ? '#1d4ed8' : '#2563eb'} transform={press ? `translate(0 4)` : undefined} />
			<text x={SX0 + 170} y={SY0 + 505} textAnchor="middle" fontFamily={SANS} fontSize={34} fill="#fff">
				DECODE
			</text>
			<rect x={SX0 + 40} y={SY0 + 570} width={880} height={300} rx={10} fill="#fff" stroke={k > 0.98 ? '#d33' : '#adb5bd'} strokeWidth={k > 0.98 ? 6 : 3} />
			{wrap(typed(out, k), 26).map((l, j) => (
				<text key={j} x={SX0 + 70} y={SY0 + 670 + j * 76} fontFamily={SANS} fontSize={62} fill="#111">
					{l}
				</text>
			))}
		</g>
	);
};

const Terminal: React.FC<{c: Ctx; rows: string[]}> = ({c, rows}) => (
	<g>
		<rect x={SX0} y={SY0} width={SX1 - SX0} height={SY1 - SY0} fill="#050806" />
		{rows.map((r, i) => {
			const at = i / rows.length;
			if (c.u < at * 0.85) return null;
			const k = clamp((c.u - at * 0.85) * 8);
			const done = c.u > at * 0.85 + 0.12;
			return (
				<text key={i} x={SX0 + 40} y={SY0 + 90 + i * 64} fontFamily={MONO} fontSize={32} fill="#59e3b4">
					{'> ' + typed(r, k)}
					{done ? <tspan fill="#f5d547">{'   [ OK ]'}</tspan> : null}
				</text>
			);
		})}
	</g>
);

// ---------- shot helpers ---------------------------------------------------------------------
const screenShot = (c: Ctx, content: React.ReactNode, bg: string, extra: React.ReactNode = null, on = 1) => ({
	frame: {zoom: pushIn(c.lf, c.len, 1.0, num(c.opt, 'push', 1.05)), focus: [540, 760] as [number, number], ...sway(c.f, 0.35), grain: 0.12},
	body: (
		<>
			<Bezel bg={bg} on={on}>
				{content}
			</Bezel>
			{c.opt.hands ? <TypingHands f={c.f} on={c.u < num(c.opt, 'stop', 0.9)} skin={c.cast.me?.colors?.skin ?? C.skin} sleeve={c.cast.me?.colors?.cloth ?? '#2b3340'} /> : null}
			{extra}
		</>
	),
});
const posts = (o: Opt) => (Array.isArray(o.posts) ? (o.posts as Post[]) : []);

// ---------- shots ------------------------------------------------------------------------------
export const NET_SHOTS: Record<string, Shot> = {
	// An empty city where every window is a lit screen and nobody is home.
	town: (c) => {
		const blds = Array.from({length: 9}, (_, i) => ({x: -120 + i * 150, w: 130 + (i % 3) * 20, h: 700 + rand(i, 3) * 700}));
		return {
			frame: {zoom: pushIn(c.lf, c.len, 1.05, 1.16), focus: [540, 1100], ...sway(c.f, 0.5)},
			body: (
				<>
					<rect x={-300} y={-300} width={W + 600} height={H + 600} fill="#1b1d2b" />
					<Light x={540} y={700} r={900} color="#6a5a7a" a={0.35} />
					<Boil id="boilBack">
						{blds.map((b, i) => (
							<g key={i}>
								<rect x={b.x} y={1500 - b.h} width={b.w} height={b.h + 600} fill={i % 2 ? '#14151f' : '#191a26'} {...ink} />
								{Array.from({length: Math.floor(b.h / 90)}, (_, r) =>
									[0, 1].map((col) => {
										const lit = rand(i, r, col) < 0.55;
										const fl = rand(i, r, col, Math.floor(c.f / 9)) < 0.05 ? 0.4 : 1;
										return <rect key={`${r}-${col}`} x={b.x + 18 + col * (b.w / 2)} y={1500 - b.h + 40 + r * 90} width={b.w / 2 - 34} height={46} fill={lit ? '#9cc8ff' : '#0e0f16'} opacity={lit ? 0.7 * fl : 1} />;
									}),
								)}
							</g>
						))}
						<rect x={-300} y={1500} width={W + 600} height={800} fill="#262630" {...ink} />
						<path d="M540 1500 L300 1920 M540 1500 L780 1920" stroke="#3a3a46" strokeWidth={8} />
						{[0, 1, 2].map((i) => (
							<rect key={i} x={530} y={1560 + i * 120} width={20} height={60 + i * 20} fill="#55556a" />
						))}
					</Boil>
					{/* likes floating up out of empty windows */}
					{Array.from({length: 14}, (_, i) => {
						const t = ((c.f + i * 23) % 120) / 120;
						const x = 60 + rand(i, 8) * 960;
						return (
							<text key={i} x={x} y={1300 - t * 700 - rand(i) * 300} fontFamily={SANS} fontSize={40} fill="#ff4667" opacity={(1 - t) * 0.8} textAnchor="middle">
								{i % 3 ? '♥' : '+1'}
							</text>
						);
					})}
					<Dark x={540} y={1100} r={1150} d={0.75} />
				</>
			),
		};
	},
	// The internet as an ocean: the surface sites float on top; the deep web is far below.
	layers: (c) => {
		const d = lerp(num(c.opt, 'from', 0), num(c.opt, 'to', 0), ease(c.u));
		const wy = 900;
		return {
			frame: {zoom: 1.02, focus: [540, 960 + d * 1500], target: [540, 960], ...sway(c.f, 0.4)},
			body: (
				<>
					<rect x={-300} y={-600} width={W + 600} height={wy + 600} fill="#8fb0c8" />
					<defs>
						<linearGradient id="sea" x1="0" y1="0" x2="0" y2="1">
							<stop offset="0" stopColor="#2c5a78" />
							<stop offset="0.25" stopColor="#11283a" />
							<stop offset="0.6" stopColor="#060c14" />
							<stop offset="1" stopColor="#010203" />
						</linearGradient>
					</defs>
					<rect x={-300} y={wy} width={W + 600} height={3400} fill="url(#sea)" />
					<Boil id="boil">
						{['Reddit', 'YouTube', 'Instagram'].map((n, i) => {
							const x = 200 + i * 340;
							const bob = 8 * Math.sin(c.f / 14 + i);
							return (
								<g key={n} transform={`translate(${x} ${wy - 60 + bob}) rotate(${(i - 1) * 4})`}>
									<rect x={-140} y={-80} width={280} height={140} rx={16} fill="#f4f1e8" {...ink} />
									<text x={0} y={10} textAnchor="middle" fontFamily={SANS} fontSize={44} fill="#222">
										{n}
									</text>
									{[0, 1, 2].map((k) => (
										<circle key={k} cx={-60 + k * 60} cy={-120} r={18} fill="#cfcfcf" stroke={C.ink} strokeWidth={4} />
									))}
								</g>
							);
						})}
						<path d={`M-300 ${wy} ${Array.from({length: 30}, (_, i) => `Q ${-300 + i * 60 + 30} ${wy + 14 * Math.sin(c.f / 8 + i)} ${-240 + i * 60} ${wy}`).join(' ')}`} stroke="#d8e8f0" strokeWidth={8} fill="none" />
					</Boil>
					<text x={540} y={wy + 260} textAnchor="middle" fontFamily={SANS} fontSize={40} fill="#9fc3d8" opacity={0.7}>
						SURFACE WEB
					</text>
					{/* the deep web: dim lights of hidden sites */}
					{Array.from({length: 18}, (_, i) => (
						<circle key={i} cx={80 + rand(i, 1) * 920} cy={wy + 900 + rand(i, 2) * 900} r={6 + rand(i, 3) * 10} fill="#59e3b4" opacity={0.25 + 0.3 * Math.abs(Math.sin(c.f / 20 + i))} />
					))}
					<text x={540} y={wy + 1300} textAnchor="middle" fontFamily={MONO} fontSize={64} fill="#59e3b4" opacity={0.85}>
						DEEP WEB
					</text>
					<text x={540} y={wy + 1370} textAnchor="middle" fontFamily={MONO} fontSize={30} fill="#3f8a6a">
						.onion · .tor
					</text>
					{/* a security shield sinking and cracking */}
					{c.opt.shield ? (
						<g transform={`translate(540 ${wy + 1500 + c.u * 300}) rotate(${c.u * 25})`} opacity={1 - clamp((c.u - 0.75) * 4)}>
							<path d="M0 -90 L80 -60 Q 80 40 0 100 Q -80 40 -80 -60 Z" fill="#3a5f9a" {...ink} />
							<path d={`M-10 -90 L10 -30 L-20 10 L15 60 L0 100`} stroke="#05060a" strokeWidth={10} fill="none" opacity={clamp((c.u - 0.3) * 3)} />
						</g>
					) : null}
					{/* something far down that is not a light */}
					<ellipse cx={540} cy={wy + 2300} rx={700} ry={260} fill="#000" opacity={0.9} />
					<g opacity={0.5 + 0.5 * Math.sin(c.f / 30)}>
						<circle cx={470} cy={wy + 2240} r={9} fill="#c9d6c0" />
						<circle cx={610} cy={wy + 2240} r={9} fill="#c9d6c0" />
					</g>
				</>
			),
		};
	},
	// The narrator at his desk, seen from the screen, lit by it.
	face: (c) => {
		const glow = GLOW[str(c.opt, 'pc', 'deep') as keyof typeof GLOW] ?? GLOW.deep;
		const {hp, body} = seated(c, c.opt, glow);
		const z0 = num(c.opt, 'zoom', 1.25);
		const drain = c.opt.drain ? clamp((c.u - 0.1) * 2) : 0;
		return {
			frame: {zoom: pushIn(c.lf, c.len, z0, z0 * num(c.opt, 'push', 1.07)), focus: [hp[0], hp[1] + 140], target: [540, 900], ...sway(c.f, 0.5)},
			body: (
				<>
					<Room glow={glow} />
					{body}
					{drain ? <circle cx={hp[0]} cy={hp[1]} r={200} fill="#c9d3d8" opacity={0.35 * drain} style={{mixBlendMode: 'color'}} /> : null}
					<DeskEdge glow={glow} />
					<Dark x={hp[0]} y={hp[1] + 100} r={900} d={0.7} />
				</>
			),
		};
	},
	// Wide, from behind him: two computers side by side. Left is the deep web machine.
	desk: (c) => {
		const lit = str(c.opt, 'lit', 'deep');
		const deep = lit === 'deep';
		const off = lit === 'none';
		const pose = str(c.opt, 'pose', 'type');
		const x = num(c.opt, 'x', deep ? 400 : 680);
		const type = pose === 'type' ? 4 * Math.sin(c.f / 2.2) : 0;
		const glow = off ? '#000' : deep ? GLOW.deep : GLOW.normal;
		const ping = num(c.opt, 'ping', -1);
		const mon = (mx: number, on: boolean, col: string, kind: string) => (
			<g>
				<rect x={mx - 190} y={640} width={380} height={280} rx={14} fill="#0e0f12" {...ink} />
				<rect x={mx - 170} y={660} width={340} height={240} fill={on ? col : '#050608'} opacity={on ? 0.85 : 1} />
				{on && kind === 'board'
					? [0, 1, 2, 3, 4].map((i) => <rect key={i} x={mx - 150} y={680 + i * 44} width={180 + rand(i, mx) * 110} height={14} fill="#0b2a1e" />)
					: null}
				{on && kind === 'video' ? <rect x={mx - 150} y={680} width={300} height={130} fill="#16181c" /> : null}
				<rect x={mx - 30} y={920} width={60} height={70} fill="#0e0f12" {...ink} />
				<rect x={mx - 110} y={985} width={220} height={22} rx={8} fill="#0e0f12" {...ink} />
			</g>
		);
		return {
			frame: {zoom: pushIn(c.lf, c.len, num(c.opt, 'zoom', 1.05), num(c.opt, 'zoom', 1.05) * 1.08), focus: [x, 1000], target: [540, 1000], ...sway(c.f, 0.5)},
			body: (
				<>
					<rect x={-300} y={-300} width={W + 600} height={H + 600} fill="#10131a" />
					<Boil id="boilBack">
						<rect x={-300} y={1010} width={W + 600} height={60} fill="#241c15" {...ink} />
						<rect x={-300} y={1070} width={W + 600} height={1200} fill="#0c0e13" />
						{mon(400, !off && deep, GLOW.deep, str(c.opt, 'show', 'board'))}
						{/* the normal computer */}
						{mon(800, !off && !deep, GLOW.normal, str(c.opt, 'show', 'video'))}
						<rect x={130} y={880} width={110} height={130} fill="#0e0f12" {...ink} />
						<circle cx={160} cy={910} r={6} fill={off ? '#5a1010' : '#59e3b4'} />
						{ping >= 0 && c.u > ping ? <circle cx={540 - 20} cy={700} r={0} /> : null}
					</Boil>
					<Light x={deep ? 400 : 800} y={780} r={off ? 1 : 700} color={glow} a={0.45} />
					<g transform={`translate(${type * 0.3} 0)`}>{P(c, 'me', x, 1800, 1.25, {back: true, armAngles: pose === 'reach' ? [20, 10, 60, 30] : [16, -42, 16, -42]})}</g>
					{/* chair back */}
					<Boil id="boilFront">
						<path d={`M${x - 190} 1960 L${x - 170} 1460 Q ${x} 1400 ${x + 170} 1460 L${x + 190} 1960 Z`} fill="#16171c" {...ink} />
					</Boil>
					{ping >= 0 && c.u > ping ? (
						<g opacity={1 - clamp((c.u - ping - 0.4) * 3)}>
							<circle cx={(deep ? 400 : 800) + 140} cy={680} r={22 * snap(c.lf, Math.round(ping * c.len), 300, 10)} fill="#e0353b" />
						</g>
					) : null}
					<Dark x={deep ? 400 : 800} y={800} r={1100} d={0.82} />
				</>
			),
		};
	},
	// The monitor, full frame: message board, decoder, comment feeds, a terminal.
	screen: (c) => {
		const kind = str(c.opt, 'kind', 'board');
		const flick = c.opt.glitch && rand(Math.floor(c.f / 2), 4) < 0.18 ? 1 : 0;
		const shake = flick ? (rand(c.f) - 0.5) * 30 : 0;
		let content: React.ReactNode = null;
		let bg = '#0a0f0c';
		if (kind === 'board' || kind === 'compose') {
			const k = clamp((c.u - num(c.opt, 'type_from', 0.05)) / (num(c.opt, 'type_to', 0.85) - num(c.opt, 'type_from', 0.05)));
			content = <Board c={c} posts={posts(c.opt)} compose={kind === 'compose' ? str(c.opt, 'typed', '') : undefined} k={k} gone={!!c.opt.gone} />;
		} else if (kind === 'decoder') {
			bg = '#e9ecef';
			content = <Decoder c={c} code={str(c.opt, 'code', '')} mode={str(c.opt, 'mode', 'HEX')} />;
		} else if (kind === 'video' || kind === 'photo') {
			bg = '#f1f1f1';
			content = <Feed c={c} site={kind} comments={(c.opt.comments as Comment[]) ?? []} hl={num(c.opt, 'hl', -1)} flood={!!c.opt.flood} title={str(c.opt, 'title', 'new video')} />;
		} else if (kind === 'terminal') {
			bg = '#050806';
			content = <Terminal c={c} rows={(c.opt.rows as string[]) ?? []} />;
		}
		const s = screenShot(c, <g transform={`translate(${shake} 0)`}>{content}</g>, bg);
		return {
			...s,
			body: (
				<>
					{s.body}
					{flick ? <rect x={SX0} y={SY0 + rand(c.f, 2) * 900} width={SX1 - SX0} height={40 + rand(c.f, 3) * 120} fill="#59e3b4" opacity={0.25} /> : null}
					<Light x={540} y={740} r={760} color={bg === '#0a0f0c' || bg === '#050806' ? GLOW.deep : '#ffffff'} a={0.12} />
				</>
			),
		};
	},
	// Pulling the plug out of the wall: the monitor light dies.
	unplug: (c) => {
		const reach = ease(c.u / 0.45);
		const yank = snap(c.lf, Math.round(c.len * 0.5), 420, 14);
		const out = c.u > 0.5;
		const hx = lerp(1150, 610, reach) + yank * 280;
		const hy = lerp(1500, 1180, reach) - yank * 160;
		const skin = c.cast.me?.colors?.skin ?? C.skin;
		const sleeve = c.cast.me?.colors?.cloth ?? '#2b3340';
		return {
			frame: {zoom: 1.0, focus: [540, 1100], ...sway(c.f, 0.4), dx: out ? (rand(c.f) - 0.5) * 10 * (1 - clamp((c.u - 0.5) * 6)) : 0},
			body: (
				<>
					<rect x={-300} y={-300} width={W + 600} height={H + 600} fill="#12151c" />
					<rect x={-300} y={1500} width={W + 600} height={800} fill="#0d0e12" />
					<Light x={540} y={400} r={1100} color={GLOW.deep} a={out ? 0 : 0.45} />
					<Boil id="boil">
						{/* wall socket */}
						<rect x={430} y={1060} width={220} height={300} rx={18} fill="#d8d2c0" {...ink} />
						<rect x={500} y={1130} width={14} height={40} fill="#222" />
						<rect x={566} y={1130} width={14} height={40} fill="#222" />
						<rect x={500} y={1250} width={14} height={40} fill="#222" />
						<rect x={566} y={1250} width={14} height={40} fill="#222" />
						{/* the plug and its cord up to the computer */}
						<path d={`M${520 + yank * 280} ${1150 - yank * 160} C ${400} ${900}, ${300} ${600}, ${200} ${-100}`} stroke="#151515" strokeWidth={22} fill="none" />
						<rect x={478 + yank * 280} y={1110 - yank * 160} width={128} height={90} rx={14} fill="#1c1c1c" {...ink} />
						{/* his hand */}
						<g transform={`translate(${hx} ${hy})`}>
							<path d="M40 40 L620 420 L700 260 L120 -40 Z" fill={sleeve} {...ink} />
							<ellipse cx={20} cy={20} rx={90} ry={66} fill={skin} {...ink} />
							{[0, 1, 2, 3].map((k) => (
								<path key={k} d={`M${-40} ${-20 + k * 24} q -40 4 -60 30`} stroke={skin} strokeWidth={26} strokeLinecap="round" fill="none" />
							))}
						</g>
					</Boil>
					<Dark x={540} y={1200} r={900} d={out ? 0.92 : 0.6} />
				</>
			),
		};
	},
	// The monitor goes black; in the black glass, his reflection, and her behind him.
	reflection: (c) => {
		const off = num(c.opt, 'off', 0.12);
		const g0 = num(c.opt, 'ghost', 0.55);
		const collapse = clamp((c.u - off) / 0.08);
		const ghost = c.u > g0 && (c.opt.hold || c.u < g0 + 0.26) ? 1 : 0;
		const gk = ghost * clamp((c.u - g0) * 20) * (rand(Math.floor(c.f / 2), 7) < 0.15 ? 0.4 : 1);
		const hp = headPoint(c.cast.me ?? {}, 540, 1650, 1.3);
		return {
			frame: {zoom: pushIn(c.lf, c.len, 1.0, 1.12), focus: [540, 740], ...sway(c.f, 0.3), grain: 0.18},
			body: (
				<>
					<Bezel bg="#030405">
						{collapse < 1 ? (
							<g transform={`translate(540 740) scale(1 ${1 - collapse * 0.995}) translate(-540 -740)`}>
								<rect x={SX0} y={SY0} width={SX1 - SX0} height={SY1 - SY0} fill="#0a0f0c" />
								<Board c={{...c, u: 1}} posts={posts(c.opt)} />
								<rect x={SX0} y={SY0} width={SX1 - SX0} height={SY1 - SY0} fill="#fff" opacity={collapse * 0.8} />
							</g>
						) : null}
						{collapse >= 1 ? (
							// the reflection: his room, mirrored, very faint
							<g opacity={0.33} transform="translate(1080 0) scale(-1 1)">
								<rect x={0} y={0} width={W} height={H} fill="#1a2030" />
								<rect x={180} y={300} width={200} height={300} fill="#262d3c" />
								{girl(c, 760, 1500, 1.05, {})}
								<g opacity={1}>{P(c, 'me', 540, 1650, 1.3, {eyeState: c.u > g0 ? 'wide' : undefined, brows: 'flat'})}</g>
							</g>
						) : null}
						{collapse >= 1 ? <rect x={SX0} y={SY0} width={SX1 - SX0} height={SY1 - SY0} fill="#030405" opacity={1 - gk * 0.55 - 0.0} style={{mixBlendMode: 'multiply'}} /> : null}
					</Bezel>
					<Light x={hp[0]} y={hp[1]} r={10} color="#000" a={0} />
				</>
			),
		};
	},
	// He has spun around in his chair: the room behind him is empty. The monitors are dark.
	turned: (c) => {
		const whip = 1 - snap(c.lf, 0, 380, 13);
		const over = faceOver(c);
		const hp = headPoint({...c.cast.me, ...over}, 540, 1880, 1.5);
		return {
			frame: {zoom: pushIn(c.lf, c.len, 1.25, 1.4), focus: [hp[0], hp[1] + 140], target: [540, 900], dx: whip * 700, rotate: whip * 6},
			body: (
				<>
					<rect x={-300} y={-300} width={W + 600} height={H + 600} fill="#0f121a" />
					<rect x={-300} y={1080} width={W + 600} height={60} fill="#241c15" {...ink} />
					<rect x={120} y={700} width={380} height={280} rx={14} fill="#050608" {...ink} />
					<rect x={580} y={700} width={380} height={280} rx={14} fill="#050608" {...ink} />
					<g transform={`translate(0 ${6 * Math.sin(c.f / 3)})`}>{P(c, 'me', 540, 1880, 1.5, {...over, eyeState: 'wide', armAngles: [18, -46, 18, -46]})}</g>
					<Dark x={hp[0]} y={hp[1]} r={800} d={0.85} />
				</>
			),
		};
	},
	// In bed at night (lying on his back, seen from the side). The computer's light across the room.
	bed: (c) => {
		const awake = c.opt.awake;
		const toss = awake ? 0 : 5 * Math.sin(c.f / 13) + (c.opt.terror ? 6 * Math.sin(c.f / 3.1) : 0);
		const red = c.opt.terror && rand(Math.floor(c.f / 6), 3) < 0.2 ? 1 : 0;
		const over: Partial<CharacterProps> = awake
			? {eyeState: 'wide', brows: 'worried', pupils: [0.2, 0.9], sweat: 0.8}
			: {eyeState: 'closed', brows: 'worried', headTilt: toss};
		return {
			frame: {zoom: pushIn(c.lf, c.len, 1.15, 1.3), focus: awake ? [520, 1080] : [480, 1120], ...sway(c.f, 0.4)},
			body: (
				<>
					<rect x={-300} y={-300} width={W + 600} height={H + 600} fill="#0f1320" />
					<rect x={720} y={380} width={260} height={320} fill="#1b2840" {...ink} />
					<path d="M850 380 L850 700 M720 540 L980 540" stroke={C.ink} strokeWidth={6} />
					{/* the computer across the room, its standby light */}
					<rect x={860} y={860} width={200} height={150} rx={10} fill="#07080b" {...ink} />
					<circle cx={1020} cy={1000} r={7} fill={awake ? '#e0353b' : '#59e3b4'} opacity={awake ? 0.6 + 0.4 * Math.sin(c.f / 8) : 0.7} />
					{awake ? <rect x={875} y={872} width={170} height={126} fill={GLOW.deep} opacity={0.05 + 0.04 * Math.sin(c.f / 11)} /> : null}
					<Boil id="boil">
						<rect x={40} y={1180} width={760} height={260} rx={30} fill="#3a2f28" {...ink} />
						<ellipse cx={160} cy={1150} rx={140} ry={60} fill="#cfc8b8" {...ink} />
						<g transform={`rotate(-90 760 1150)`}>
							<Character {...look(c, 'me', over)} x={760} y={1150} scale={0.95} armAngles={[10, 10, 10, 10]} />
						</g>
						<path d={`M300 ${1110 + toss} Q 520 ${1040 - toss} 820 1100 L820 1300 L300 1300 Z`} fill="#4a5a7a" {...ink} />
					</Boil>
					<Dark x={500} y={1100} r={900} d={0.8} />
					{red ? <rect x={-300} y={-300} width={W + 600} height={H + 600} fill="#6e0f12" opacity={0.3} /> : null}
				</>
			),
		};
	},
	// What he died of in his dreams: a rope, a shot, water. Shown, never shown graphically.
	dream: (c) => {
		const kind = str(c.opt, 'kind', 'hang');
		if (kind === 'gun') {
			const flash = c.lf < 4 ? 1 : 0;
			const red = clamp(1 - c.lf / 25);
			return {
				frame: {zoom: 1, dx: c.lf < 10 ? (rand(c.f) - 0.5) * 60 : 0},
				body: (
					<>
						<rect x={-300} y={-300} width={W + 600} height={H + 600} fill="#000" />
						<rect x={-300} y={-300} width={W + 600} height={H + 600} fill="#7a0d10" opacity={red * 0.7} />
						{flash ? <circle cx={540} cy={900} r={700} fill="#fff7e0" /> : null}
					</>
				),
			};
		}
		if (kind === 'drown') {
			const sink = ease(c.u);
			return {
				frame: {zoom: 1.05, focus: [540, 960], ...sway(c.f, 1.2)},
				body: (
					<>
						<defs>
							<linearGradient id="deepw" x1="0" y1="0" x2="0" y2="1">
								<stop offset="0" stopColor="#3f7a96" />
								<stop offset="1" stopColor="#03080e" />
							</linearGradient>
						</defs>
						<rect x={-300} y={-300} width={W + 600} height={H + 600} fill="url(#deepw)" />
						{[0, 1, 2, 3].map((i) => (
							<path key={i} d={`M${200 + i * 220} -100 L${120 + i * 240} 1400`} stroke="#bfe3f0" strokeWidth={60} opacity={0.06} />
						))}
						<g opacity={0.85} transform={`rotate(${8 * Math.sin(c.f / 20)} 540 ${1200 + sink * 300})`}>
							<Character {...look(c, 'me', {eyeState: 'closed', brows: 'worried'})} x={540} y={1550 + sink * 320} scale={0.9} armAngles={[150, 20, 150, 20]} colors={{cloth: '#0d1a24', skin: '#5a7a88', skinShade: '#44606c', hair: '#08121a', legs: '#0a141c'}} />
						</g>
						{Array.from({length: 16}, (_, i) => {
							const t = ((c.f * 1.5 + i * 31) % 160) / 160;
							return <circle key={i} cx={500 + (rand(i) - 0.5) * 200 + 20 * Math.sin(c.f / 6 + i)} cy={900 - t * 1000} r={6 + rand(i, 2) * 14} fill="none" stroke="#d8f0f8" strokeWidth={4} opacity={1 - t} />;
						})}
						<Dark x={540} y={900} r={1000} d={0.6} />
					</>
				),
			};
		}
		// hang: a rope swinging in red dark
		const a = 9 * Math.sin(c.f / 16);
		return {
			frame: {zoom: 1.1, focus: [540, 800], ...sway(c.f, 0.8)},
			body: (
				<>
					<rect x={-300} y={-300} width={W + 600} height={H + 600} fill="#1a0607" />
					<Light x={540} y={600} r={800} color="#a3262a" a={0.3} />
					<g transform={`rotate(${a} 540 -100)`}>
						<path d="M540 -100 L540 760" stroke="#8a7350" strokeWidth={22} />
						<ellipse cx={540} cy={860} rx={70} ry={110} fill="none" stroke="#8a7350" strokeWidth={22} />
						<rect x={518} y={730} width={44} height={70} rx={10} fill="#6d5a3c" />
					</g>
					<Dark x={540} y={800} r={900} d={0.85} />
				</>
			),
		};
	},
	// Driving to work: the road through the windshield.
	car: (c) => {
		const vy = 820;
		const sp = num(c.opt, 'speed', 1);
		const g0 = num(c.opt, 'girl', -1);
		const crash = num(c.opt, 'crash', 2);
		const hit = c.u > crash;
		const dash = (z: number) => {
			const p = 1 / z;
			return {y: vy + 1100 * p * 0.35, s: p};
		};
		const gz = g0 >= 0 ? clamp((c.u - g0) / 0.4) : -1;
		const shake = hit ? (rand(c.f) - 0.5) * 80 : (rand(Math.floor(c.f / 2)) - 0.5) * 4;
		return {
			frame: {zoom: 1, focus: [540, 960], dx: shake, dy: shake * 0.5},
			body: (
				<>
					<rect x={-300} y={-300} width={W + 600} height={vy + 300} fill="#b9c3c8" />
					<Light x={700} y={600} r={800} color="#fff3d8" a={0.4} />
					<rect x={-300} y={vy} width={W + 600} height={1400} fill="#5f6b55" />
					<path d={`M540 ${vy} L-200 1920 L1280 1920 Z`} fill="#3c3d42" />
					{Array.from({length: 8}, (_, i) => {
						const z = 1 + ((i * 1.0 - (c.f * 0.12 * sp)) % 8 + 8) % 8;
						const {y, s} = dash(z);
						return <rect key={i} x={540 - 8 * s * 3} y={y} width={16 * s * 3} height={70 * s * 3} fill="#e8e2c8" />;
					})}
					{/* poles going by */}
					{Array.from({length: 5}, (_, i) => {
						const z = 0.6 + ((i * 1.6 - c.f * 0.1 * sp) % 8 + 8) % 8;
						const s = 1 / z;
						return <rect key={i} x={540 + 900 * s} y={vy - 600 * s} width={24 * s * 2} height={900 * s} fill="#2b2620" />;
					})}
					{gz >= 0 && gz < 1 ? (
						(() => {
							const z = lerp(6, 0.45, gz);
							const s = 1 / z;
							return girl(c, 540 + 640 * s, vy + 260 * s, 0.9 * s);
						})()
					) : null}
					{/* inside the car */}
					<path d="M-300 -300 L1380 -300 L1380 260 Q 540 140 -300 260 Z" fill="#141416" />
					<path d="M-300 1350 Q 540 1200 1380 1350 L1380 2300 L-300 2300 Z" fill="#18181b" {...ink} />
					<rect x={-300} y={-300} width={200} height={2600} fill="#141416" transform="rotate(8 -100 960)" />
					<rect x={1180} y={-300} width={200} height={2600} fill="#141416" transform="rotate(-8 1280 960)" />
					<g transform={`rotate(${4 * Math.sin(c.f / 25)} 540 1720)`}>
						<circle cx={540} cy={1720} r={340} fill="none" stroke="#0b0b0d" strokeWidth={60} />
						<path d="M220 1720 L860 1720" stroke="#0b0b0d" strokeWidth={50} />
						<ellipse cx={250} cy={1600} rx={70} ry={55} fill={c.cast.me?.colors?.skin ?? C.skin} {...ink} />
						<ellipse cx={830} cy={1600} rx={70} ry={55} fill={c.cast.me?.colors?.skin ?? C.skin} {...ink} />
					</g>
					{hit ? (
						<>
							<path d="M540 700 L300 300 M540 700 L860 360 M540 700 L180 900 M540 700 L960 980 M540 700 L620 1180" stroke="#f4f4f4" strokeWidth={6} />
							<rect x={-300} y={-300} width={W + 600} height={H + 600} fill="#fff" opacity={clamp(1 - (c.u - crash) * 30)} />
							<rect x={-300} y={-300} width={W + 600} height={H + 600} fill="#000" opacity={clamp((c.u - crash) * 25 - 0.3)} />
						</>
					) : null}
				</>
			),
		};
	},
	// Him behind the wheel, through the windshield, hurrying.
	car_face: (c) => {
		const over = faceOver(c);
		const hp = headPoint({...c.cast.me, ...over}, 540, 1900, 1.4);
		return {
			frame: {zoom: 1.15, focus: [hp[0], hp[1] + 200], target: [540, 880], dx: (rand(Math.floor(c.f / 2)) - 0.5) * 5},
			body: (
				<>
					<rect x={-300} y={-300} width={W + 600} height={H + 600} fill="#2b2e33" />
					<rect x={-300} y={200} width={W + 600} height={1400} fill="#3a3f46" />
					{P(c, 'me', 540, 1900, 1.4, {...over, armAngles: [40, 70, 40, 70]})}
					<circle cx={540} cy={1500} r={300} fill="none" stroke="#0b0b0d" strokeWidth={50} />
					{/* glass and the sky sliding across it */}
					<path d={`M${-200 + ((c.f * 9) % 1600)} 200 l 260 0 l -500 1400 l -260 0 Z`} fill="#fff" opacity={0.08} />
					<path d="M-300 -300 L1380 -300 L1380 230 L-300 230 Z" fill="#9aa3a8" />
					<path d="M-300 1580 L1380 1580 L1380 2300 L-300 2300 Z" fill="#6d1f22" {...ink} />
					<Light x={540} y={300} r={900} color="#fff3d8" a={0.22} />
				</>
			),
		};
	},
	// Nothing at all.
	void: (c) => ({
		frame: {zoom: 1, grain: 0.3},
		body: (
			<>
				<rect x={-300} y={-300} width={W + 600} height={H + 600} fill="#000" />
				{Array.from({length: 30}, (_, i) => (
					<circle key={i} cx={rand(i, 1) * W} cy={(rand(i, 2) * H - c.f * (0.2 + rand(i, 3) * 0.4) + H * 4) % H} r={1.5 + rand(i, 4) * 2.5} fill="#9aa" opacity={0.08 + 0.1 * rand(i, 5)} />
				))}
				{c.opt.eyes ? null : null}
			</>
		),
	}),
	// The others, faint, in the dark around him.
	company: (c) => {
		const who = (c.opt.who as string[]) ?? ['child', 'grandma', 'oldman', 'girl'];
		const spots: Record<string, [number, number, number]> = {child: [300, 1500, 0.75], grandma: [780, 1460, 0.9], oldman: [180, 1320, 0.82], girl: [900, 1330, 0.85], me: [540, 1680, 1.05]};
		return {
			frame: {zoom: pushIn(c.lf, c.len, 1.0, 1.08), focus: [540, 1100], ...sway(c.f, 0.5), grain: 0.3},
			body: (
				<>
					<rect x={-300} y={-300} width={W + 600} height={H + 600} fill="#000" />
					{who.map((id, i) => {
						const [x, y, s] = spots[id] ?? [540, 1500, 1];
						const k = clamp((c.u - i * 0.12) * 4) * (0.55 + 0.1 * Math.sin(c.f / 14 + i));
						return (
							<g key={id} opacity={k} style={{filter: 'saturate(0.3) brightness(0.85)'}}>
								{id === 'girl' ? girl(c, x, y, s, {eyeState: 'hollow'}) : P(c, id, x, y, s, {eyeState: id === 'me' ? 'blank' : 'hollow', pupils: [x < 540 ? 0.6 : -0.6, 0]})}
							</g>
						);
					})}
					<Light x={540} y={1100} r={700} color="#6f8aa8" a={0.18} />
					<Dark x={540} y={1200} r={950} d={0.7} />
				</>
			),
		};
	},
	// Something above them in the dark that none of them can see.
	hunger: (c) => {
		const br = 1 + 0.03 * Math.sin(c.f / 22);
		const rise = ease(c.u);
		return {
			frame: {zoom: pushIn(c.lf, c.len, 1.0, 1.12), focus: [540, 900], ...sway(c.f, 0.6), grain: 0.35},
			body: (
				<>
					<rect x={-300} y={-300} width={W + 600} height={H + 600} fill="#000" />
					<g transform={`translate(540 ${700 - rise * 80}) scale(${br}) translate(-540 -700)`} opacity={0.3 + 0.35 * rise}>
						<path d="M-200 900 Q 0 200 540 160 Q 1080 200 1280 900 Q 900 760 540 800 Q 180 760 -200 900 Z" fill="#0d0708" />
						<path d={`M60 830 ${Array.from({length: 18}, (_, i) => `L ${90 + i * 54} ${i % 2 ? 830 : 790 + 18 * Math.sin(i)}`).join(' ')} L1020 830`} stroke="#2a1d1d" strokeWidth={5} fill="none" />
					</g>
					{['oldman', 'grandma', 'child', 'me'].map((id, i) => (
						<g key={id} opacity={0.35}>{P(c, id, 260 + i * 190, 1820, 0.5, {back: true})}</g>
					))}
					<Dark x={540} y={1000} r={1000} d={0.6} />
				</>
			),
		};
	},
	// The message board floating in the dark: now he types to you, in English.
	board_void: (c) => {
		const k = clamp(c.u * 1.15);
		const ps = posts(c.opt).map((p) => ({...p, plain: true}));
		const tilt = 2 * Math.sin(c.f / 40);
		return {
			frame: {zoom: 0.92, focus: [540, 760], target: [540, 820], rotate: tilt, grain: 0.3},
			body: (
				<>
					<rect x={-400} y={-400} width={W + 800} height={H + 800} fill="#000" />
					<g opacity={0.9}>
						<Bezel bg="#0a0f0c">
							<Board c={c} posts={ps} compose={str(c.opt, 'typed', '')} k={k} title="board/untitled — you have 1 new message" />
						</Bezel>
					</g>
					<rect x={-400} y={1290} width={W + 800} height={1000} fill="#000" />
					<Dark x={540} y={760} r={900} d={0.85} />
				</>
			),
		};
	},
};
