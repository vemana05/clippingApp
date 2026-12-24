import React from 'react';
import {AbsoluteFill} from 'remotion';
import {snap} from '../motion/motion';

// "WHAT DO YOU DO?" with two numbered choices. Pops in with a snap, then holds.
export const EndCard: React.FC<{f: number; a: string; b: string}> = ({f, a, b}) => {
	const k = snap(f, 0, 360, 12);
	const k2 = snap(f, 8, 360, 12);
	const font = '"Arial Rounded MT Bold", "Arial Black", Arial, sans-serif';
	const box = (n: number, text: string, kk: number) => (
		<div style={{display: 'flex', alignItems: 'center', gap: 28, width: 820, padding: '28px 36px', border: '6px solid #e9e2cc', borderRadius: 22, background: 'rgba(30,22,16,0.92)', transform: `scale(${0.6 + 0.4 * kk})`, opacity: Math.min(1, kk * 1.5), boxShadow: '0 8px 0 #0a0705'}}>
			<div style={{width: 92, height: 92, borderRadius: 46, background: '#b3262c', color: '#fff', fontSize: 60, fontFamily: font, fontWeight: 900, display: 'flex', alignItems: 'center', justifyContent: 'center', border: '5px solid #120d09'}}>{n}</div>
			<div style={{color: '#f4f1e8', fontSize: 62, fontFamily: font, fontWeight: 900, lineHeight: 1.1, WebkitTextStroke: '2px #120d09'}}>{text}</div>
		</div>
	);
	return (
		<AbsoluteFill style={{background: 'radial-gradient(circle at 50% 40%, #2a2016 0%, #0e0a07 75%)', alignItems: 'center', justifyContent: 'center', gap: 46}}>
			<div style={{fontFamily: font, fontWeight: 900, fontSize: 132, lineHeight: 1, textAlign: 'center', color: '#f4f1e8', WebkitTextStroke: '5px #120d09', textShadow: '0 8px 0 #120d09', transform: `scale(${0.5 + 0.5 * k})`, marginBottom: 40}}>
				WHAT DO
				<br />
				<span style={{color: '#e0353b'}}>YOU DO?</span>
			</div>
			{box(1, a, k2)}
			{box(2, b, snap(f, 12, 360, 12))}
		</AbsoluteFill>
	);
};
