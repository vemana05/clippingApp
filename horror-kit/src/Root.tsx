import React from 'react';
import {Composition, Still, registerRoot} from 'remotion';
import {Character} from './rig/Character';
import {Frame} from './fx/Frame';
import {Boil, Falloff, Glow} from './fx/Fx';
import {Hallway} from './sets/Hallway';
import {Hands} from './ui/Hands';
import {Caption} from './ui/Caption';
import {FPS, H, W} from './style/palette';

import {TEST_WOMAN} from './characters';
import {MotionTest} from './tests/MotionTest';
import {DEMO, Story} from './story/Story';
import type {StoryProps} from './story/Story';
import {QuillComposition} from './quill';
import {QuillStory} from './quill/story/Story';
import {DEMO_TALE} from './quill/story/demo';
import {DEMO_PLAY, Screenplay} from './screenplay/Screenplay';
import type {ScreenplayProps} from './screenplay/Screenplay';
import {Player} from './studio/engine';
import type {StudioProps} from './studio/engine';
import {STORIES} from './studio/stories';

const Studio: React.FC<StudioProps> = (p) => <Player {...p} stories={STORIES} />;
const EMPTY: StudioProps = {story: {title: ''}, sections: [], words: [], talk: [], vol: [], cardStart: 1, total: 90};

const StillTest: React.FC = () => {
	return (
		<Frame zoom={1.03} focus={[540, 900]} overlay={<Caption text="Mom never knocks." speaker="narrator" />}>
			<Hallway
				lighting="night"
				doorOpen={0.85}
			/>
			<Boil id="boil">
				<Character {...TEST_WOMAN} x={440} y={1530} scale={1.25} />
			</Boil>
			<Falloff x={760} y={900} r={1150} dark={0.72} />
			<Glow x={880} y={720} r={420} strength={0.5} />
			<Hands pose="raised" />
		</Frame>
	);
};

export const RemotionRoot: React.FC = () => (
	<>
		<Still id="StillTest" component={StillTest} width={W} height={H} />
		<Composition
			id="Story"
			component={Story}
			defaultProps={DEMO}
			fps={FPS}
			width={W}
			height={H}
			durationInFrames={DEMO.total}
			calculateMetadata={({props}: {props: StoryProps}) => ({durationInFrames: Math.max(1, props.total)})}
		/>
		<QuillComposition />
		{/* What the app renders: the approved look, for any story. */}
		<Composition
			id="QuillStory"
			component={QuillStory}
			defaultProps={DEMO_TALE}
			fps={FPS}
			width={W}
			height={H}
			durationInFrames={DEMO_TALE.total}
			calculateMetadata={({props}) => ({durationInFrames: Math.max(1, props.total)})}
		/>
		{/* Any story, word for word, with its own cast and shots (videotypes/reddit_story/screenplay.py). */}
		<Composition
			id="Screenplay"
			component={Screenplay}
			defaultProps={DEMO_PLAY}
			fps={FPS}
			width={W}
			height={H}
			durationInFrames={DEMO_PLAY.total}
			calculateMetadata={({props}: {props: ScreenplayProps}) => ({durationInFrames: Math.max(1, props.total)})}
		/>
		{/* Films drawn from scratch, one folder each in studio/stories (videotypes/reddit_story/films.py). */}
		<Composition
			id="Studio"
			component={Studio}
			defaultProps={EMPTY}
			fps={FPS}
			width={W}
			height={H}
			durationInFrames={EMPTY.total}
			calculateMetadata={({props}: {props: StudioProps}) => ({durationInFrames: Math.max(1, props.total)})}
		/>
		<Composition id="MotionTest" component={MotionTest} durationInFrames={120} fps={FPS} width={W} height={H} />
	</>
);

registerRoot(RemotionRoot);
