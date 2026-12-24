import React from 'react';
import {useCurrentFrame} from 'remotion';
import {Character} from '../rig/Character';
import {Frame} from '../fx/Frame';
import {Boil, Falloff, Glow} from '../fx/Fx';
import {Hallway} from '../sets/Hallway';
import {Hands} from '../ui/Hands';
import {Caption} from '../ui/Caption';
import {TEST_WOMAN} from '../characters';
import {blinking, jawFromVolume, lerp, pushIn, snap, sway} from '../motion/motion';

// 4-second motion test. Shot A (0-59): wide hallway, she holds still, slow push-in, viewer's hands tremble.
// Hard cut on the line. Shot B (60-119): face close-up; she holds, then her head snaps sideways with
// overshoot, and her jaw moves with the (stand-in) voice volume.
const CUT = 60;

const ShotA: React.FC<{f: number}> = ({f}) => {
	const s = sway(f, 0.8);
	return (
		<Frame zoom={pushIn(f, CUT, 1.02, 1.07)} focus={[520, 900]} {...s} overlay={<Caption text="Mom never knocks." speaker="narrator" />}>
			<Hallway lighting="night" doorOpen={0.85} />
			<Boil id="boil">
				<Character {...TEST_WOMAN} x={440} y={1530} scale={1.25} eyeState={blinking(f, [38]) ? 'closed' : 'hollow'} />
			</Boil>
			<Falloff x={760} y={900} r={1150} dark={0.72} />
			<Glow x={880} y={720} r={420} strength={0.5} />
			<Hands pose="raised" shake={Math.sin(f * 1.7) * 2.5} />
		</Frame>
	);
};

const ShotB: React.FC<{f: number}> = ({f}) => {
	// Head: hold at 24 deg for 12 frames, then snap to -14 deg.
	const k = snap(f, 12);
	const tilt = lerp(24, -14, k);
	// Stand-in speech envelope for "Open the door, sweetie." starting at frame 20.
	const t = f - 20;
	const vol = t < 0 || t > 34 ? 0 : 0.5 + 0.5 * Math.sin(t * 0.85) * Math.sin(t * 0.23 + 0.6);
	const s = sway(f + CUT, 0.6);
	return (
		<Frame zoom={pushIn(f, 60, 2.7, 2.82)} focus={[455 + 40 * Math.sin((tilt * Math.PI) / 180), 520]} target={[540, 760]} {...s} overlay={<Caption text="Open the door, sweetie." speaker="monster" />}>
			<Hallway lighting="night" doorOpen={0.85} />
			<Boil id="boil">
				<Character {...TEST_WOMAN} x={440} y={1530} scale={1.25} headTilt={tilt} jawOpen={jawFromVolume(vol)} />
			</Boil>
			<Falloff x={760} y={900} r={1150} dark={0.72} />
			<Glow x={880} y={720} r={420} strength={0.5} />
		</Frame>
	);
};

export const MotionTest: React.FC = () => {
	const f = useCurrentFrame();
	return f < CUT ? <ShotA f={f} /> : <ShotB f={f - CUT} />;
};
