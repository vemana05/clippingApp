import {spring} from 'remotion';
import {FPS} from '../style/palette';

// Motion rules from STYLE.md: monsters hold still, then snap (4-6 frames) with ~10% overshoot and settle.
// snap() returns 0 before `start`, then springs to 1 with a visible overshoot.
export const snap = (frame: number, start: number, stiffness = 320, damping = 11) =>
	frame < start ? 0 : spring({frame: frame - start, fps: FPS, config: {stiffness, damping, mass: 0.55}});

export const lerp = (a: number, b: number, t: number) => a + (b - a) * t;

// Slight handheld sway: slow, small, never floaty.
export const sway = (frame: number, amount = 1) => ({
	dx: amount * (5 * Math.sin(frame / 23) + 2.5 * Math.sin(frame / 9.7 + 1.3)),
	dy: amount * (3.5 * Math.sin(frame / 19 + 0.4) + 1.5 * Math.sin(frame / 7.9)),
	rotate: amount * 0.25 * Math.sin(frame / 31),
});

// Slow push-in across a shot.
export const pushIn = (frame: number, len: number, from = 1, to = 1.06) => lerp(from, to, Math.min(1, Math.max(0, frame / len)));

// Blink: true for 3 frames at each listed frame.
export const blinking = (frame: number, at: number[]) => at.some((b) => frame >= b && frame < b + 3);

// Jaw from a speech envelope (0..1). Replace with real audio volume via @remotion/media-utils in stories.
export const jawFromVolume = (vol: number) => Math.min(1, Math.max(0, (vol - 0.05) * 1.6));
