import React from "react";
import { Composition } from "remotion";
import timelinePitch from "../public/timeline_pitch.json";
import timelinePrototipo from "../public/timeline_prototipo.json";
import { OpenDeltaPitchVideo } from "./PitchVideo";
import { OpenDeltaPrototipoVideo } from "./PrototipoVideo";

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition
        id="OpenDeltaPitch"
        component={OpenDeltaPitchVideo}
        durationInFrames={timelinePitch.total_frames}
        fps={timelinePitch.fps}
        width={timelinePitch.width}
        height={timelinePitch.height}
        defaultProps={{ voiceEnabled: true }}
      />
      <Composition
        id="OpenDeltaPrototipo"
        component={OpenDeltaPrototipoVideo}
        durationInFrames={timelinePrototipo.total_frames}
        fps={timelinePrototipo.fps}
        width={timelinePrototipo.width}
        height={timelinePrototipo.height}
        defaultProps={{ voiceEnabled: true }}
      />
    </>
  );
};
