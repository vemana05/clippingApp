import React from 'react';
import {C, H, LINE, W} from '../style/palette';
import {Boil} from '../fx/Fx';
import {Character, DEFAULT_COLORS, Head} from '../rig/Character';
import type {CharacterProps} from '../rig/Character';

// Shot building blocks. Each story line picks the shot type that matches what it says:
// wide (whole set), face close-up (Frame zoom on headPoint), peek (Closet / door gap),
// held object (Note), upside down (UpsideDown), doorway (Bedroom/Hallway inDoor).

const ink = {stroke: C.ink, strokeWidth: LINE.front, strokeLinejoin: 'round' as const, strokeLinecap: 'round' as const};

const headProps = (p: CharacterProps, jaw: number) => ({
	head: p.head ?? 'oval',
	headSize: p.headSize ?? 1,
	jawOpen: jaw,
	eyeState: p.eyeState ?? 'open',
	pupils: p.pupils ?? ([0, 0] as [number, number]),
	hair: p.hair ?? 'none',
	teeth: p.teeth ?? false,
	mouth: p.mouth ?? 'line',
	eyeColor: p.eyeColor,
	colors: {...DEFAULT_COLORS, ...p.colors},
});

// A creature's head hanging upside down into frame on a long neck from above.
export const UpsideDown: React.FC<{p: CharacterProps; drop: number; jaw?: number; x?: number; scale?: number; sway?: number}> = ({
	p,
	drop,
	jaw = 0,
	x = 540,
	scale = 2.6,
	sway = 0,
}) => {
	const colors = {...DEFAULT_COLORS, ...p.colors};
	const chinY = -200 + drop * 900; // the chin (now at the top) comes down to y=700
	const neck = `M${x + sway * 0.4} -80 Q${x + sway} ${chinY * 0.5} ${x} ${chinY}`;
	return (
		<Boil id="boil">
			<path d={neck} fill="none" stroke={C.ink} strokeWidth={120} strokeLinecap="round" />
			<path d={neck} fill="none" stroke={colors.skin} strokeWidth={96} strokeLinecap="round" />
			<g transform={`translate(${x} ${chinY}) rotate(${180 + sway * 0.05}) scale(${scale})`}>
				<Head p={headProps(p, jaw)} />
			</g>
		</Boil>
	);
};

// A big head filling the frame (e.g. the creature's face pressed to the window).
export const BigHead: React.FC<{p: CharacterProps; x: number; y: number; scale: number; tilt?: number; jaw?: number}> = ({p, x, y, scale, tilt = 0, jaw = 0}) => (
	<Boil id="boil">
		<g transform={`translate(${x} ${y}) rotate(${tilt}) scale(${scale})`}>
			<Head p={headProps(p, jaw)} />
		</g>
	</Boil>
);

// The protector's hand clamping over the viewer's mouth, coming in from the lower right.
export const HushHand: React.FC<{p: CharacterProps; cover: number}> = ({p, cover}) => {
	const colors = {...DEFAULT_COLORS, ...p.colors};
	const y = H + 420 - cover * 860;
	// A hand from the lower right, fingers pointing left across the viewer's mouth.
	const fingers = [
		{y: -150, len: 330, w: 78},
		{y: -62, len: 370, w: 82},
		{y: 28, len: 350, w: 80},
		{y: 112, len: 290, w: 72},
	];
	return (
		<Boil id="boilFront">
			<g transform={`translate(${640 - cover * 60} ${y}) rotate(${-10 + cover * 6})`}>
				<path d="M120 40 L760 420 L640 760 L-20 320Z" fill={colors.cloth} {...ink} />
				{fingers.map((f, i) => (
					<g key={i}>
						<rect x={-f.len} y={f.y - f.w / 2} width={f.len + 80} height={f.w} rx={f.w / 2} fill={colors.skin} {...ink} />
						<path d={`M${-f.len * 0.55} ${f.y - f.w * 0.3} Q${-f.len * 0.5} ${f.y} ${-f.len * 0.55} ${f.y + f.w * 0.3}`} fill="none" stroke={colors.skinShade} strokeWidth={6} />
					</g>
				))}
				<path d="M-40 -200 Q140 -230 220 -120 Q270 40 220 170 Q150 260 -20 230 Q-60 40 -40 -200Z" fill={colors.skin} {...ink} />
				<path d="M60 -190 Q-40 -300 -150 -280 Q-210 -260 -170 -220 Q-80 -200 20 -120Z" fill={colors.skin} {...ink} />
			</g>
		</Boil>
	);
};

// A note held up in the viewer's hands, with handwriting.
export const Note: React.FC<{text: string; sleeve: string; lift: number}> = ({text, sleeve, lift}) => {
	const lines: string[] = [];
	for (const w of text.split(' ')) {
		if (!lines.length || (lines[lines.length - 1] + ' ' + w).length > 14) lines.push(w);
		else lines[lines.length - 1] += ' ' + w;
	}
	return (
		<Boil id="boilFront">
			<g transform={`translate(0 ${(1 - lift) * 500})`}>
				<path d="M200 620 L880 580 L900 1420 L230 1460Z" fill={C.paper} {...ink} />
				<path d="M220 700 L880 662 M225 820 L885 782 M228 940 L888 902 M230 1060 L890 1022 M232 1180 L892 1142" stroke="#b5c3c8" strokeWidth={3} />
				{lines.slice(0, 5).map((l, i) => (
					<text
						key={i}
						x={550}
						y={770 + i * 120}
						textAnchor="middle"
						fontFamily='"Bradley Hand", "Segoe Print", "Comic Sans MS", cursive'
						fontSize={78}
						fill="#2a2a3a"
						transform={`rotate(-2.5 550 ${770 + i * 120})`}
					>
						{l}
					</text>
				))}
				<path d="M130 1500 L270 1380 L300 1460 L210 1960 L60 1960Z" fill={sleeve} {...ink} />
				<ellipse cx={250} cy={1400} rx={70} ry={50} fill={C.skin} {...ink} />
				<path d="M950 1500 L810 1350 L780 1440 L870 1960 L1020 1960Z" fill={sleeve} {...ink} />
				<ellipse cx={830} cy={1370} rx={70} ry={50} fill={C.skin} {...ink} />
			</g>
		</Boil>
	);
};

// Light under a shut door, with the shadow of two feet in it when something stands outside.
export const UnderDoor: React.FC<{x0: number; x1: number; y: number; feet: number; light?: number}> = ({x0, x1, y, feet, light = 1}) => (
	<g>
		<rect x={x0 + 6} y={y - 12} width={x1 - x0 - 12} height={12} fill={C.light} opacity={0.75 * light} />
		{feet > 0 ? (
			<g opacity={feet}>
				<rect x={(x0 + x1) / 2 - 70} y={y - 12} width={50} height={12} fill="#0a0705" />
				<rect x={(x0 + x1) / 2 + 20} y={y - 12} width={50} height={12} fill="#0a0705" />
			</g>
		) : null}
	</g>
);

// The same character as a flat black shape (seen through glass or in the dark).
export const silhouette = (p: CharacterProps): CharacterProps => ({
	...p,
	eyeState: 'tiny',
	eyeColor: '#e9e2c8',
	mouth: 'line',
	jawOpen: 0,
	colors: {skin: '#0a0806', skinShade: '#0a0806', hair: '#0a0806', cloth: '#0a0806', clothShade: '#0a0806', trim: '#0a0806', legs: '#0a0806'},
});

export const Darken: React.FC<{on: number}> = ({on}) => <rect width={W} height={H} fill="#000" opacity={on} />;

// The family cat. pose 'sit' faces away from the viewer (toward what it's watching);
// 'leap' is mid-jump, stretched out. Glowing eyes only when it looks back.
export const Cat: React.FC<{x: number; y: number; scale?: number; pose?: 'sit' | 'leap'; flip?: boolean; tail?: number; color?: string}> = ({
	x,
	y,
	scale = 1,
	pose = 'sit',
	flip = false,
	tail = 0,
	color = '#3b3632',
}) => (
	<Boil id="boil">
		<g transform={`translate(${x} ${y}) scale(${(flip ? -1 : 1) * scale} ${scale})`}>
			{pose === 'sit' ? (
				<g>
					<path d={`M40 -20 Q${110 + tail * 30} -40 ${100 + tail * 40} -120`} fill="none" stroke={C.ink} strokeWidth={30} strokeLinecap="round" />
					<path d={`M40 -20 Q${110 + tail * 30} -40 ${100 + tail * 40} -120`} fill="none" stroke={color} strokeWidth={18} strokeLinecap="round" />
					<path d="M-70 0 Q-80 -110 -40 -170 Q0 -200 40 -170 Q80 -110 70 0Z" fill={color} {...ink} />
					<path d="M-52 -200 Q-60 -250 -40 -280 Q-20 -250 -14 -232 L14 -232 Q20 -250 40 -280 Q60 -250 52 -200 Q60 -150 0 -146 Q-60 -150 -52 -200Z" fill={color} {...ink} />
					<path d="M-36 -250 L-38 -268 M36 -250 L38 -268" stroke="#6b5048" strokeWidth={6} />
				</g>
			) : (
				<g>
					<path d="M110 -30 Q170 -60 220 -40" fill="none" stroke={C.ink} strokeWidth={28} strokeLinecap="round" />
					<path d="M110 -30 Q170 -60 220 -40" fill="none" stroke={color} strokeWidth={16} strokeLinecap="round" />
					<path d="M-120 -20 Q-60 -80 60 -70 Q130 -60 120 -10 Q60 20 -100 10Z" fill={color} {...ink} />
					<path d="M-110 0 L-170 50 M-90 0 L-140 60 M90 -10 L150 40 M100 -20 L170 20" stroke={C.ink} strokeWidth={26} strokeLinecap="round" />
					<path d="M-110 0 L-170 50 M-90 0 L-140 60 M90 -10 L150 40 M100 -20 L170 20" stroke={color} strokeWidth={14} strokeLinecap="round" />
					<path d="M-200 -60 Q-210 -110 -190 -130 Q-170 -110 -164 -100 L-140 -100 Q-130 -118 -112 -132 Q-96 -100 -104 -64 Q-120 -30 -160 -30 Q-196 -34 -200 -60Z" fill={color} {...ink} />
					<circle cx={-172} cy={-72} r={7} fill="#d9e27a" />
					<circle cx={-136} cy={-72} r={7} fill="#d9e27a" />
				</g>
			)}
		</g>
	</Boil>
);

// The protector lying asleep on the pillow beside you, blanket pulled up, seen from your side of the bed.
export const AsleepBeside: React.FC<{p: CharacterProps; shake?: number; eyes?: 'closed' | 'wide'}> = ({p, shake = 0, eyes = 'closed'}) => {
	const colors = {...DEFAULT_COLORS, ...p.colors};
	return (
		<Boil id="boil">
			<g transform={`translate(${shake} 0)`}>
				<path d="M560 1450 Q600 1360 820 1370 Q1060 1380 1100 1450 L1100 1620 L560 1620Z" fill="#d8d2c2" {...ink} />
				<g transform="translate(820 1470) rotate(-78) scale(1.05)">
					<Head p={{...headProps({...p, eyeState: eyes}, 0)}} />
				</g>
				<path d="M420 1600 Q700 1520 1120 1560 L1120 1960 L380 1960Z" fill={colors.cloth} opacity={0} />
				<path d="M470 1590 Q640 1530 840 1555 Q1000 1570 1120 1540 L1120 1800 L440 1800Z" fill="#7a5c4e" {...ink} />
				<path d="M560 1620 Q760 1580 1120 1600" fill="none" stroke="#5e463b" strokeWidth={10} />
			</g>
		</Boil>
	);
};

// Thrown out through the window screen into the grass outside, then looking back up at the window.
// out: 0 = still inside rushing at the screen, 1 = lying in the grass outside.
export const WindowEscape: React.FC<{f: number; lf: number; len: number; figure: CharacterProps; children?: React.ReactNode}> = ({lf, len, figure, f}) => {
	const burst = Math.round(len * 0.35);
	if (lf < burst) {
		// Inside: the screen rushes at the camera, mesh bulging.
		const k = lf / burst;
		const z = 1 + k * k * 2.6;
		return (
			<g transform={`translate(540 960) scale(${z}) rotate(${k * 18}) translate(-540 -960)`}>
				<rect width={W} height={H} fill="#2a241c" />
				<rect x={240} y={560} width={600} height={700} fill="#16233a" {...ink} strokeWidth={22} />
				<circle cx={690} cy={700} r={46} fill="#e9e4cf" opacity={0.85} />
				<path d="M240 1080 Q420 1000 600 1060 Q760 1100 840 1040 L840 1260 L240 1260Z" fill="#1d2b24" />
				{Array.from({length: 22}, (_, i) => (
					<path key={i} d={`M${240 + i * 28} 560 L${240 + i * 28} 1260 M240 ${560 + i * 32} L840 ${560 + i * 32}`} stroke="#6b6f74" strokeWidth={2} opacity={0.6} />
				))}
				<path d="M180 1260 L900 1260 L940 1340 L140 1340Z" fill="#4e3f31" {...ink} />
			</g>
		);
	}
	// Outside in the grass at night, looking back up at the lit window. A figure stands in it.
	const t = lf - burst;
	const settle = Math.min(1, t / 8);
	const shake = (1 - settle) * 30 * Math.sin(t * 2.3);
	return (
		<g transform={`translate(${shake} ${(1 - settle) * 40})`}>
			<rect width={W} height={H} fill="#0e1422" />
			<circle cx={180} cy={300} r={60} fill="#e9e4cf" opacity={0.8} />
			<path d="M-20 420 L1100 380 L1100 1500 L-20 1500Z" fill="#3c3a40" {...ink} />
			{Array.from({length: 14}, (_, i) => (
				<path key={i} d={`M-20 ${470 + i * 74} L1100 ${440 + i * 74}`} stroke="#2b2a30" strokeWidth={6} />
			))}
			<rect x={300} y={640} width={480} height={560} fill="#c9a764" {...ink} strokeWidth={18} />
			<path d="M300 640 L500 900 L780 700" fill="none" stroke="#6b6f74" strokeWidth={4} />
			<path d="M520 1200 L560 900 L780 1150" fill="none" stroke="#6b6f74" strokeWidth={4} />
			<Boil id="boil">
				<clipPath id="escapeWindow"><rect x={309} y={649} width={462} height={542} /></clipPath>
				<g opacity={t > len * 0.15 ? 1 : 0} clipPath="url(#escapeWindow)">
					<Character {...silhouette(figure)} x={560} y={1200 + 0.3 * (figure.height ?? 560) * 0.7} scale={0.7} />
				</g>
			</Boil>
			<rect x={240} y={1200} width={600} height={40} fill="#4e3f31" {...ink} />
			<path d="M-20 1440 Q300 1380 540 1420 Q800 1460 1100 1400 L1100 1960 L-20 1960Z" fill="#1f3326" {...ink} />
			{Array.from({length: 40}, (_, i) => {
				const gx = (i * 53) % 1100;
				const gy = 1450 + ((i * 97) % 480);
				const bend = Math.sin(f / 9 + i) * 6;
				return <path key={i} d={`M${gx} ${gy} q${bend} -40 ${bend + 8} -70`} stroke="#2f4a36" strokeWidth={8} strokeLinecap="round" fill="none" />;
			})}
		</g>
	);
};
