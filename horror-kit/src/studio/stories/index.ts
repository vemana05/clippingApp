// Every story folder is registered here by its slug.
import type { Story } from "../engine";
import nineBoats from "./nine-boats";
import sevenKnots from "./seven-knots";

export const STORIES: Record<string, Story> = {
  "nine-boats": nineBoats,
  "seven-knots": sevenKnots,
};
