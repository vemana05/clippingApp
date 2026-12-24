import type {CharacterProps} from '../rig/Character';

// Builds the story's characters. The style stays fixed; the people change every video:
// each story's seed picks head, hair, clothes and colors, so no two stories share a design.

export type StoryInfo = {
	title: string;
	who: string; // the protector: mom, dad, grandpa, grandma, ...
	creature: string; // library key: hollow, llorona, rougarou, ... (unknown keys get an original design)
	entry: 'stairs' | 'window' | 'door';
	twist: string;
	time?: string;
	twist_note?: string;
	card_a?: string;
	card_b?: string;
	pet?: 'cat'; // a pet that notices it first
	sleeps?: 'chair' | 'bed'; // where the protector sleeps: the chair by your bed, or beside you in it
	close_shot?: 'upside_down' | 'window_escape';
};

export const seeded = (seedText: string) => {
	let h = 2166136261;
	for (const ch of seedText) h = Math.imul(h ^ ch.charCodeAt(0), 16777619);
	return () => {
		h = Math.imul(h ^ (h >>> 15), 2246822507);
		h = Math.imul(h ^ (h >>> 13), 3266489909);
		h ^= h >>> 16;
		return (h >>> 0) / 4294967296;
	};
};
const pick = <T,>(r: () => number, xs: readonly T[]) => xs[Math.floor(r() * xs.length) % xs.length];

const SKINS = [
	['#e2b48c', '#b98663'],
	['#c99572', '#9e6f50'],
	['#a8734f', '#7f5238'],
	['#7d5236', '#5c3a25'],
	['#efc9a4', '#c69c78'],
] as const;
const CLOTH = [
	['#3f6f73', '#2f5558'],
	['#9c3b32', '#7a2b25'],
	['#6b6a3a', '#52512b'],
	['#4b5a7a', '#394660'],
	['#7a5a3a', '#5e452c'],
	['#6e4a6a', '#553852'],
] as const;

type Base = Partial<CharacterProps> & {name: string};
const PROTECTORS: Record<string, (r: () => number) => Base> = {
	mom: (r) => ({name: 'Mom', head: pick(r, ['oval', 'round'] as const), hair: pick(r, ['bob', 'bun', 'stringy'] as const), clothes: pick(r, ['sweater', 'dress'] as const), height: 520, build: 66, colors: {hair: pick(r, ['#5a2e22', '#2b2118', '#7a5a2a'])}}),
	dad: (r) => ({name: 'Dad', head: pick(r, ['square', 'oval'] as const), hair: pick(r, ['slick', 'shaggy', 'none'] as const), clothes: pick(r, ['shirt', 'sweater'] as const), height: 580, build: 80, colors: {hair: pick(r, ['#3a2a20', '#1f1a14', '#5a4430'])}}),
	grandpa: (r) => ({name: 'Grandpa', head: pick(r, ['long', 'oval'] as const), hair: pick(r, ['none', 'slick'] as const), clothes: pick(r, ['sweater', 'shirt'] as const), height: 540, build: 72, colors: {hair: '#e4e1d8'}}),
	grandma: (r) => ({name: 'Grandma', head: pick(r, ['round', 'oval'] as const), hair: 'bun', clothes: pick(r, ['nightgown', 'sweater', 'dress'] as const), height: 490, build: 64, colors: {hair: '#d9d6cf'}}),
};

export const protectorOf = (story: StoryInfo): CharacterProps & {name: string} => {
	const r = seeded(story.title + '|p');
	const base = (PROTECTORS[story.who] ?? PROTECTORS.mom)(r);
	const [skin, skinShade] = pick(r, SKINS);
	const [cloth, clothShade] = pick(r, CLOTH);
	return {
		neckLength: 52,
		headSize: 0.95,
		eyeState: 'open',
		armLength: 300,
		fingers: 26,
		...base,
		name: (PROTECTORS[story.who] ? base.name : story.who.replace(/^\w/, (c) => c.toUpperCase())),
		colors: {skin, skinShade, cloth, clothShade, trim: '#c9b48a', legs: '#2e2a26', ...base.colors},
	};
};

// Creatures hold still, have long necks and break the frame. Library legends keep their traits;
// the seed varies proportions and colors so each story's version is new.
export const creatureOf = (story: StoryInfo): CharacterProps => {
	const r = seeded(story.title + '|c');
	const neck = 170 + r() * 90;
	const kinds: Record<string, CharacterProps> = {
		hollow: {head: 'long', hair: 'none', clothes: 'coat', eyeState: 'hollow', mouth: 'grin', teeth: true, colors: {skin: '#cfcab8', skinShade: '#9e9988', cloth: '#16110d', clothShade: '#0c0907', trim: '#16110d', legs: '#16110d', hair: '#0c0907'}},
		llorona: {head: 'long', hair: 'stringy', clothes: 'nightgown', eyeState: 'hollow', mouth: 'line', colors: {skin: '#c9cbc4', skinShade: '#9da09a', cloth: '#d8d6cc', clothShade: '#b0aea4', trim: '#c4c2b8', legs: '#b9bcb6', hair: '#0f0d0c'}},
		rougarou: {head: 'round', hair: 'shaggy', clothes: 'coat', eyeState: 'tiny', eyeColor: '#e8c341', mouth: 'grin', teeth: true, lean: 6, colors: {skin: '#4a3a2e', skinShade: '#35291f', cloth: '#2b2522', clothShade: '#1d1917', trim: '#2b2522', legs: '#2b2522', hair: '#241c16'}},
	};
	const base = kinds[story.creature] ?? {
		head: pick(r, ['long', 'oval', 'square'] as const),
		hair: pick(r, ['none', 'stringy', 'slick'] as const),
		clothes: pick(r, ['coat', 'nightgown', 'dress'] as const),
		eyeState: 'hollow' as const,
		mouth: 'grin' as const,
		teeth: true,
		colors: {skin: pick(r, ['#bdb9a6', '#a9b0a2', '#c4b8a8']), skinShade: '#8a8676', cloth: pick(r, ['#2a2420', '#3a3a32', '#4a3f35']), clothShade: '#1a1612', trim: '#3a3a32', legs: '#1a1612', hair: '#0f0d0c'},
	};
	return {
		height: 600 + r() * 60,
		build: 58 + r() * 14,
		neckLength: neck,
		headSize: 0.95 + r() * 0.15,
		armLength: 390 + r() * 50,
		fingers: 48 + r() * 16,
		armAngles: [12, -6, 12, -6],
		...base,
	};
};

// World position of a character's head center (for face close-ups).
export const headPoint = (p: CharacterProps, x: number, y: number, scale: number): [number, number] => {
	const height = p.height ?? 620;
	const neck = p.neckLength ?? 60;
	const tilt = p.headTilt ?? 0;
	const nx = Math.sin((tilt * 0.6 * Math.PI) / 180) * neck;
	return [x + scale * nx, y + scale * (-height - neck + 14 - 95 * (p.headSize ?? 1))];
};
