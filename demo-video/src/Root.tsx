import "./index.css";
import { Composition, Still } from "remotion";
import { MentorOSWalkthrough } from "./Composition";

export const RemotionRoot: React.FC = () => {
	return (
		<>
			<Composition
				id="MentorOSWalkthrough"
				component={MentorOSWalkthrough}
				durationInFrames={660}
				fps={30}
				width={1280}
				height={720}
			/>
			<Still
				id="MentorOSPoster"
				component={MentorOSWalkthrough}
				width={1280}
				height={720}
			/>
		</>
	);
};
