import { Composition } from "remotion";
import { Pitch } from "./Pitch";
import { DURATION_S, FPS } from "./script";

export function Root() {
  return (
    <Composition id="Pitch" component={Pitch} durationInFrames={DURATION_S * FPS} fps={FPS} width={1920} height={1080} />
  );
}
