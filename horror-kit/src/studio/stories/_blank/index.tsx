// Copy this folder to stories/<slug>, then add it to stories/index.ts. People go in cast.tsx, places in sets.tsx.
import React from "react";
import { Cam, Layer, Scene, Sky, Story } from "../../engine";
import { Look, Person, POSE } from "../../rig";

const SOMEONE: Look = { skin: "#c98f66", sh: "#a06a47", hair: "#2a1a18", hairStyle: "short", top: "#4f6f95", topSh: "#39536f", bottom: "#38405a", shoes: "#222", wear: "shirt" };

const scenes: Record<string, Scene> = {
  opening: ({ c }) => <Cam c={c} keys={[{ f: 0, z: 1 }, { f: c.len, y: 900, z: 1.3 }]}><Layer d={0.1}><Sky id="blank" stops={["#0a0f2a", "#2b3568"]} /></Layer><Layer d={1}><Person k={SOMEONE} x={540} y={1500} pose={POSE.stand} feel="worry" f={c.g} /></Layer></Cam>,
};
const card: Scene = ({ c }) => <Cam c={c} keys={[{ f: 0 }]}><Layer d={0.1}><Sky id="blankcard" stops={["#07060c", "#1a1430"]} /></Layer></Cam>;

const story: Story = { scenes, card, theme: { accent: "#ff7a4d", ink: "#1a141c" } };
export default story;
