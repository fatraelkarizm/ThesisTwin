import { AbsoluteFill, Audio, Sequence, staticFile } from "remotion";
import { Subtitles } from "./parts";
import {
  BriefDemo,
  Closing,
  Compare,
  FeedbackDemo,
  FindingsDemo,
  Hook,
  Problem,
  ProposalDemo,
  SimulateDemo,
  Solution,
} from "./scenes";
import { FPS, SCENES, VOICE_FILE } from "./script";

const PARTS: [keyof typeof SCENES, () => React.JSX.Element][] = [
  ["hook", Hook],
  ["problem", Problem],
  ["solution", Solution],
  ["proposal", ProposalDemo],
  ["findings", FindingsDemo],
  ["simulate", SimulateDemo],
  ["feedback", FeedbackDemo],
  ["brief", BriefDemo],
  ["compare", Compare],
  ["closing", Closing],
];

export function Pitch() {
  return (
    <AbsoluteFill>
      {PARTS.map(([key, Scene]) => {
        const [from, to] = SCENES[key];
        return (
          <Sequence key={key} from={from * FPS} durationInFrames={(to - from) * FPS} name={key}>
            <Scene />
          </Sequence>
        );
      })}
      <Subtitles />
      {VOICE_FILE ? <Audio src={staticFile(VOICE_FILE)} /> : null}
    </AbsoluteFill>
  );
}
