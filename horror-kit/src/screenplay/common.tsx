import React from 'react';
import type {CharacterProps} from '../rig/Character';
import {Frame} from '../fx/Frame';
import {rand} from '../fx/Fx';
import {jawFromVolume} from '../motion/motion';

// What every screenplay shot gets, and the small helpers they share (Screenplay.tsx, DeadNet.tsx).

export type Opt = Record<string, unknown>;

export type Ctx = {
	f: number;
	lf: number;
	len: number;
	u: number; // 0..1 through this shot
	opt: Opt;
	cast: Record<string, CharacterProps>;
	speaking: string;
	v: number; // speech loudness now
};
export type Shot = (c: Ctx) => {frame: Omit<React.ComponentProps<typeof Frame>, 'children' | 'overlay'>; body: React.ReactNode; over?: React.ReactNode};

export const num = (o: Opt, k: string, d: number) => (typeof o[k] === 'number' ? (o[k] as number) : d);
export const str = (o: Opt, k: string, d: string) => (typeof o[k] === 'string' ? (o[k] as string) : d);
export const clamp = (x: number) => Math.max(0, Math.min(1, x));
export const ease = (x: number) => {
	const t = clamp(x);
	return t * t * (3 - 2 * t);
};

// A person with blinks, breathing, and a jaw that follows their own voice only.
export const look = (c: Ctx, id: string, over: Partial<CharacterProps> = {}): CharacterProps => {
	const base = c.cast[id] ?? {};
	const salt = id.length * 37 + id.charCodeAt(0);
	const blink = (c.f + salt) % 103 < 3;
	const talking = c.speaking === id ? jawFromVolume(c.v) : 0;
	return {...base, jawOpen: talking, ...over, eyeState: blink && (over.eyeState ?? base.eyeState ?? 'open') === 'open' ? 'closed' : over.eyeState ?? base.eyeState};
};
// Lips moving for someone talking off the soundtrack (inside a remembered scene).
export const mutter = (f: number, salt = 1) => clamp(0.04 + 0.16 * Math.abs(Math.sin(f / 2.3 + salt)) * (0.6 + 0.4 * Math.sin(f / 7.1 + salt * 2)) + 0.06 * rand(Math.floor(f / 3), salt));
