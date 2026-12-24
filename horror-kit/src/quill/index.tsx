import React from "react";
import { AbsoluteFill, Audio, Composition, staticFile, useCurrentFrame, interpolate } from "remotion";
import { Caption, Finish } from "./kit";
import { Shot1, Shot2, Shot3, Shot4 } from "./Shots";
import timing from "./timing.json";

// Shot start frames. The last number is the end.
export const CUTS = [0, 90, 198, 291, 408];

const fonts = `@font-face{font-family:Archivo;src:url(${staticFile("quill/ArchivoBlack-Regular.ttf")})}@font-face{font-family:Hand;src:url(${staticFile("quill/Handwriting.ttf")})}`;

export const MissQuill: React.FC = () => {
  const f = useCurrentFrame();
  const Shot = [Shot1, Shot2, Shot3, Shot4][CUTS.findIndex((c, i) => f >= c && f < CUTS[i + 1])] ?? Shot4;
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      <style>{fonts}</style>
      <Shot />
      <Finish />
      <Caption lines={timing.lines} breaks={{
        "Your tutor's here! She works for free!": "Your tutor's here!\nShe works for free!",
        "One rule. Never leave a blank.": f < 128 ? "One rule." : "Never leave\na blank.",
        "Wait... who's behind me?": "Wait... who's\nbehind me?",
      }} />
      <AbsoluteFill style={{ background: "#000", opacity: interpolate(f, [401, 407], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }) }} />
      <Audio src={staticFile("quill/mix.wav")} />
    </AbsoluteFill>
  );
};

export const QuillComposition = () => (
  <Composition id="MissQuill" component={MissQuill} durationInFrames={408} fps={30} width={1080} height={1920} />
);
