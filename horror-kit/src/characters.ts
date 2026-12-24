// Test character for the style still (original design): a tall, gaunt woman in a faded dress,
// blank white eyes, stooping to fit in the doorway.
export const TEST_WOMAN = {
	height: 560,
	build: 62,
	neckLength: 170,
	headTilt: 24,
	headSize: 0.95,
	head: 'long' as const,
	hair: 'stringy' as const,
	clothes: 'dress' as const,
	eyeState: 'hollow' as const,
	mouth: 'grin' as const,
	teeth: true,
	armAngles: [14, -6, 14, -6] as [number, number, number, number],
	armLength: 380,
	fingers: 46,
	colors: {skin: '#b7b39c', skinShade: '#8d8a73', hair: '#1f1a14', cloth: '#7d6f57', clothShade: '#5e5341', trim: '#a5946c', legs: '#a8a48d'},
};
