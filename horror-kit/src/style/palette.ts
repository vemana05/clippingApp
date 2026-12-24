// House palette (see STYLE.md). Muted, dirty, dark; one warm light, one red accent.
export const C = {
	ink: '#1b140e',
	shadow: '#2a2219',
	wall: '#5d5a3c',
	wallDark: '#4a4830',
	wood: '#6b4a2b',
	woodDark: '#4d3420',
	rug: '#7a2c27',
	rugDark: '#5a1f1c',
	paper: '#d9cfb2',
	skin: '#e2b48c',
	skinShade: '#b98663',
	night: '#1d2a3c',
	nightDeep: '#121a26',
	light: '#f3d58a',
} as const;

// Outline widths at 1080 wide.
export const LINE = {front: 8, mid: 6, back: 4.5} as const;

export const W = 1080;
export const H = 1920;
export const FPS = 30;

// Caption colors, one per speaker.
export const SPEAKER_COLORS: Record<string, string> = {
	narrator: '#f4f1e8',
	kid: '#f5d547',
	monster: '#bfe9c4',
};
export const EXTRA_SPEAKER_COLORS = ['#f2b8a2', '#b9d3f2', '#e6c3f0', '#f0dca0'];
