import React from "react";
import {
	AbsoluteFill,
	Easing,
	Img,
	Sequence,
	interpolate,
	spring,
	staticFile,
	useCurrentFrame,
} from "remotion";

const colors = {
	ink: "#101828",
	mist: "#f5efe6",
	shell: "#fffaf5",
	panel: "#fffdf9",
	line: "#ddd3c4",
	sage: "#dff2e6",
	forest: "#22543d",
	teal: "#0f766e",
	sky: "#d8eef7",
	navy: "#16324f",
	gold: "#f4c95d",
	coral: "#ff825a",
	rose: "#f5d6d3",
	shadow: "rgba(16, 24, 40, 0.14)",
};

const titleFont =
	'"Avenir Next", "Helvetica Neue", "Segoe UI", sans-serif';
const monoFont = '"SFMono-Regular", Menlo, Consolas, monospace';

const liveCaptures = {
	dashboard: staticFile("captures/dashboard-live.png"),
	session: staticFile("captures/session-live.png"),
	approvals: staticFile("captures/approvals-live.png"),
	summary: staticFile("captures/summary-live.png"),
};

type SceneProps = {
	frame: number;
	durationInFrames: number;
};

type PanelProps = {
	children: React.ReactNode;
	title?: string;
	subtitle?: string;
	width?: number | string;
	height?: number | string;
	style?: React.CSSProperties;
};

type LiveCaptureViewportProps = {
	src: string;
	label: string;
	objectPosition?: React.CSSProperties["objectPosition"];
	scale?: number;
};

type NoteCardProps = {
	title: string;
	body: string;
	tone?: string;
	textColor?: string;
	frame?: number;
	index?: number;
};

const ease = Easing.bezier(0.16, 1, 0.3, 1);

const clampSceneOpacity = (frame: number, durationInFrames: number) => {
	const intro = interpolate(frame, [0, 16], [0, 1], {
		easing: ease,
		extrapolateLeft: "clamp",
		extrapolateRight: "clamp",
	});
	const outro = interpolate(
		frame,
		[Math.max(0, durationInFrames - 16), durationInFrames],
		[1, 0],
		{
			easing: Easing.out(Easing.cubic),
			extrapolateLeft: "clamp",
			extrapolateRight: "clamp",
		},
	);
	return intro * outro;
};

const sceneLift = (frame: number) =>
	interpolate(frame, [0, 18], [34, 0], {
		easing: ease,
		extrapolateLeft: "clamp",
		extrapolateRight: "clamp",
	});

const Panel: React.FC<PanelProps> = ({
	children,
	title,
	subtitle,
	width = "100%",
	height = "100%",
	style,
}) => {
	return (
		<div
			style={{
				width,
				height,
				borderRadius: 28,
				backgroundColor: colors.panel,
				border: `1px solid ${colors.line}`,
				boxShadow: `0 28px 80px ${colors.shadow}`,
				overflow: "hidden",
				display: "flex",
				flexDirection: "column",
				...style,
			}}
		>
			{title ? (
				<div
					style={{
						padding: "18px 22px 14px 22px",
						borderBottom: `1px solid ${colors.line}`,
						background:
							"linear-gradient(180deg, rgba(255,253,249,0.98) 0%, rgba(248,242,232,0.92) 100%)",
					}}
				>
					<div
						style={{
							fontFamily: titleFont,
							fontSize: 22,
							fontWeight: 700,
							color: colors.ink,
						}}
					>
						{title}
					</div>
					{subtitle ? (
						<div
							style={{
								fontFamily: titleFont,
								fontSize: 13,
								color: "#6b7280",
								marginTop: 4,
							}}
						>
							{subtitle}
						</div>
					) : null}
				</div>
			) : null}
			<div style={{ flex: 1, position: "relative" }}>{children}</div>
		</div>
	);
};

const LiveBadge: React.FC<{label: string}> = ({label}) => (
	<div
		style={{
			position: "absolute",
			top: 16,
			right: 16,
			padding: "9px 14px",
			borderRadius: 999,
			background: "rgba(16, 24, 40, 0.78)",
			color: "white",
			fontFamily: monoFont,
			fontSize: 12,
			letterSpacing: 0.6,
			textTransform: "uppercase",
			backdropFilter: "blur(16px)",
		}}
	>
		{label}
	</div>
);

const LiveCaptureViewport: React.FC<LiveCaptureViewportProps> = ({
	src,
	label,
	objectPosition = "top center",
	scale = 1,
}) => {
	return (
		<div
			style={{
				padding: 18,
				height: "100%",
				background:
					"linear-gradient(180deg, rgba(250,250,249,0.9) 0%, rgba(237,242,247,0.95) 100%)",
			}}
		>
			<div
				style={{
					position: "relative",
					height: "100%",
					borderRadius: 24,
					border: `1px solid rgba(22,50,79,0.08)`,
					backgroundColor: "#eef3f8",
					boxShadow: "0 24px 70px rgba(16, 24, 40, 0.12)",
					overflow: "hidden",
				}}
			>
				<div
					style={{
						height: 52,
						borderBottom: `1px solid rgba(22,50,79,0.08)`,
						display: "flex",
						alignItems: "center",
						padding: "0 18px",
						background:
							"linear-gradient(180deg, rgba(255,255,255,0.98) 0%, rgba(245,247,250,0.96) 100%)",
					}}
				>
					<div style={{display: "flex", gap: 8}}>
						{["#fb7185", "#f59e0b", "#34d399"].map((dot) => (
							<div
								key={dot}
								style={{
									width: 10,
									height: 10,
									borderRadius: "50%",
									backgroundColor: dot,
								}}
							/>
						))}
					</div>
					<div
						style={{
							marginLeft: 14,
							padding: "8px 14px",
							borderRadius: 999,
							backgroundColor: "rgba(22,50,79,0.05)",
							fontFamily: monoFont,
							fontSize: 12,
							color: "#52606d",
						}}
					>
						running parent-web capture
					</div>
				</div>
				<div
					style={{
						position: "absolute",
						left: 0,
						right: 0,
						top: 52,
						bottom: 0,
						overflow: "hidden",
					}}
				>
					<Img
						src={src}
						style={{
							width: "100%",
							height: "100%",
							objectFit: "cover",
							objectPosition,
							transform: `scale(${scale})`,
							transformOrigin: "top center",
						}}
					/>
				</div>
				<LiveBadge label={label} />
			</div>
		</div>
	);
};

const NoteCard: React.FC<NoteCardProps> = ({
	title,
	body,
	tone = "rgba(22,50,79,0.05)",
	textColor = colors.ink,
	frame = 0,
	index = 0,
}) => {
	const start = index * 5;
	const reveal = interpolate(frame, [start, start + 16], [18, 0], {
		easing: ease,
		extrapolateLeft: "clamp",
		extrapolateRight: "clamp",
	});
	const opacity = interpolate(frame, [start, start + 14], [0, 1], {
		easing: ease,
		extrapolateLeft: "clamp",
		extrapolateRight: "clamp",
	});

	return (
		<div
			style={{
				borderRadius: 20,
				padding: 14,
				backgroundColor: tone,
				transform: `translateY(${reveal}px)`,
				opacity,
			}}
		>
			<div
				style={{
					fontFamily: titleFont,
					fontSize: 14,
					fontWeight: 700,
					color: textColor,
				}}
			>
				{title}
			</div>
			<div
				style={{
					marginTop: 8,
					fontFamily: titleFont,
					fontSize: 14,
					lineHeight: 1.4,
					color: textColor,
					opacity: 0.88,
				}}
			>
				{body}
			</div>
		</div>
	);
};

const MentorBadge: React.FC<{compact?: boolean}> = ({compact = false}) => (
	<div
		style={{
			display: "inline-flex",
			alignItems: "center",
			gap: compact ? 10 : 14,
			padding: compact ? "8px 12px" : "10px 16px",
			borderRadius: 999,
			backgroundColor: "rgba(255,255,255,0.7)",
			border: `1px solid rgba(255,255,255,0.65)`,
			backdropFilter: "blur(16px)",
		}}
	>
		<div
			style={{
				width: compact ? 28 : 34,
				height: compact ? 28 : 34,
				borderRadius: 12,
				background:
					"linear-gradient(135deg, #0f766e 0%, #16324f 100%)",
				color: "white",
				display: "flex",
				alignItems: "center",
				justifyContent: "center",
				fontFamily: titleFont,
				fontWeight: 800,
				fontSize: compact ? 16 : 18,
			}}
		>
			M
		</div>
		<div
			style={{
				fontFamily: titleFont,
				fontSize: compact ? 18 : 22,
				fontWeight: 700,
				color: colors.ink,
				letterSpacing: -0.4,
			}}
		>
			MentorOS Alpha
		</div>
	</div>
);

const ChapterRail: React.FC<{frame: number}> = ({frame}) => {
	const labels = [
		"Dashboard",
		"Session view",
		"Intervention",
		"Approval",
		"Summary",
	];
	const activeIndex = Math.min(labels.length - 1, Math.floor(frame / 120));
	return (
		<div
			style={{
				position: "absolute",
				left: 72,
				right: 72,
				bottom: 44,
				display: "flex",
				gap: 12,
			}}
		>
			{labels.map((label, index) => (
				<div
					key={label}
					style={{
						flex: 1,
						height: 48,
						borderRadius: 18,
						background:
							index <= activeIndex
								? "linear-gradient(135deg, rgba(15,118,110,0.9) 0%, rgba(22,50,79,0.92) 100%)"
								: "rgba(255,255,255,0.55)",
						border: `1px solid ${
							index <= activeIndex
								? "rgba(255,255,255,0.15)"
								: "rgba(22,50,79,0.08)"
						}`,
						color: index <= activeIndex ? "#fff" : "#52606d",
						fontFamily: titleFont,
						fontWeight: 600,
						fontSize: 15,
						display: "flex",
						alignItems: "center",
						justifyContent: "center",
						boxShadow:
							index === activeIndex
								? "0 14px 26px rgba(15, 118, 110, 0.22)"
								: "none",
					}}
				>
					{label}
				</div>
			))}
		</div>
	);
};

const IntroScene: React.FC<SceneProps> = ({frame, durationInFrames}) => {
	const opacity = clampSceneOpacity(frame, durationInFrames);
	const titleReveal = spring({
		frame,
		fps: 30,
		config: {damping: 16, stiffness: 110},
	});
	const tagCount = Math.floor(
		interpolate(frame, [10, 44], [0, "Coach not camera".length], {
			extrapolateLeft: "clamp",
			extrapolateRight: "clamp",
		}),
	);

	return (
		<AbsoluteFill
			style={{
				padding: "74px 72px 112px 72px",
				opacity,
				transform: `translateY(${sceneLift(frame)}px)`,
			}}
		>
			<div
				style={{
					position: "absolute",
					inset: -120,
					background:
						"radial-gradient(circle at 14% 12%, rgba(244,201,93,0.38), transparent 28%), radial-gradient(circle at 88% 16%, rgba(15,118,110,0.26), transparent 24%), radial-gradient(circle at 74% 80%, rgba(255,130,90,0.22), transparent 22%)",
				}}
			/>
			<MentorBadge />
			<div
				style={{
					marginTop: 74,
					display: "flex",
					justifyContent: "space-between",
					alignItems: "flex-start",
				}}
			>
				<div style={{maxWidth: 700}}>
					<div
						style={{
							fontFamily: titleFont,
							fontSize: 68,
							lineHeight: 1.02,
							fontWeight: 800,
							letterSpacing: -2.6,
							color: colors.ink,
							transform: `scale(${0.92 + titleReveal * 0.08})`,
							transformOrigin: "left top",
						}}
					>
						Assignment aware study sessions for families.
					</div>
					<div
						style={{
							marginTop: 22,
							fontFamily: titleFont,
							fontSize: 28,
							lineHeight: 1.35,
							color: "#4b5563",
							maxWidth: 620,
						}}
					>
						Parent dashboard, live desktop monitoring, interventions,
						approvals, and wrap-up summaries in one loop.
					</div>
					<div
						style={{
							marginTop: 28,
							display: "inline-flex",
							alignItems: "center",
							gap: 12,
							padding: "14px 18px",
							borderRadius: 18,
							background: "rgba(255,255,255,0.72)",
							border: `1px solid rgba(22,50,79,0.08)`,
							fontFamily: monoFont,
							fontSize: 18,
							color: colors.navy,
						}}
					>
						<span style={{opacity: 0.72}}>$</span>
						<span>
							{"Coach not camera".slice(0, tagCount)}
							{frame % 18 < 9 ? "|" : ""}
						</span>
					</div>
				</div>
				<Panel width={420} height={360}>
					<div
						style={{
							padding: 30,
							height: "100%",
							display: "grid",
							gridTemplateColumns: "1fr 1fr",
							gap: 16,
							background:
								"linear-gradient(180deg, rgba(255,252,247,0.95) 0%, rgba(245,239,230,0.9) 100%)",
						}}
					>
						{[
							["On task", "34 min", colors.sage, colors.forest],
							["Shortcuts", "1 blocked", colors.rose, "#a53a2d"],
							["Approvals", "1 pending", colors.sky, colors.navy],
							["Parent view", "Live feed", "#f9edd0", "#8a5a00"],
						].map(([label, value, bg, fg]) => (
							<div
								key={label}
								style={{
									borderRadius: 22,
									padding: 18,
									backgroundColor: bg,
									display: "flex",
									flexDirection: "column",
									justifyContent: "space-between",
								}}
							>
								<div
									style={{
										fontFamily: titleFont,
										fontSize: 15,
										color: fg,
										opacity: 0.9,
									}}
								>
									{label}
								</div>
								<div
									style={{
										fontFamily: titleFont,
										fontSize: 24,
										fontWeight: 800,
										color: fg,
										letterSpacing: -0.8,
									}}
								>
									{value}
								</div>
							</div>
						))}
					</div>
				</Panel>
			</div>
		</AbsoluteFill>
	);
};

const DashboardScene: React.FC<SceneProps> = ({frame, durationInFrames}) => {
	const opacity = clampSceneOpacity(frame, durationInFrames);
	const captureScale = interpolate(frame, [12, 30], [0.96, 1], {
		easing: ease,
		extrapolateLeft: "clamp",
		extrapolateRight: "clamp",
	});
	return (
		<AbsoluteFill
			style={{
				padding: "68px 72px 112px 72px",
				opacity,
				transform: `translateY(${sceneLift(frame)}px)`,
			}}
		>
			<div style={{display: "flex", gap: 22, height: 520}}>
				<Panel
					width={896}
					title="Parent dashboard"
					subtitle="Live capture from the running Next.js app"
					style={{
						transform: `scale(${captureScale})`,
						transformOrigin: "center center",
					}}
				>
					<LiveCaptureViewport
						src={liveCaptures.dashboard}
						label="live dashboard"
						scale={1.02}
					/>
				</Panel>
				<Panel
					width={290}
					title="What Changed"
					subtitle="This scene now reflects the real app state"
				>
					<div style={{padding: 16, display: "grid", gap: 10}}>
						<NoteCard
							title="Real data"
							body="Stats and rows come from a seeded backend session, not hand-drawn UI."
							tone={colors.sage}
							textColor={colors.forest}
							frame={frame}
							index={0}
						/>
						<NoteCard
							title="Known rough edge"
							body="Session cards still fall back to generic labels because the current API shape omits nested child and assignment objects."
							tone={colors.sky}
							textColor={colors.navy}
							frame={frame}
							index={1}
						/>
						<NoteCard
							title="Capture path"
							body="A Playwright script seeds the API, opens the site, and snapshots it into Remotion assets."
							tone="#f8ecd0"
							textColor="#7c4a03"
							frame={frame}
							index={2}
						/>
					</div>
				</Panel>
			</div>
		</AbsoluteFill>
	);
};

const DesktopScene: React.FC<SceneProps> = ({frame, durationInFrames}) => {
	const opacity = clampSceneOpacity(frame, durationInFrames);
	const monitorScale = interpolate(frame, [0, 22], [0.95, 1], {
		easing: ease,
		extrapolateLeft: "clamp",
		extrapolateRight: "clamp",
	});
	return (
		<AbsoluteFill
			style={{
				padding: "72px 72px 112px 72px",
				opacity,
				transform: `translateY(${sceneLift(frame)}px)`,
			}}
		>
			<div style={{display: "flex", gap: 22, height: 520}}>
				<Panel
					width={896}
					title="Live session detail"
					subtitle="Real capture from the parent session page"
					style={{
						transform: `scale(${monitorScale})`,
						transformOrigin: "center center",
					}}
				>
					<LiveCaptureViewport
						src={liveCaptures.session}
						label="live session page"
						scale={1.02}
					/>
				</Panel>
				<Panel
					width={290}
					title="Readout"
					subtitle="Hybrid truth instead of a fake desktop screen"
				>
					<div style={{padding: 16, display: "grid", gap: 10}}>
						<NoteCard
							title="Real page"
							body="This is the actual `/sessions/:id` view captured from the running app after creating a live session."
							tone={colors.sky}
							textColor={colors.navy}
							frame={frame}
							index={0}
						/>
						<NoteCard
							title="Current limitation"
							body="It still shows `Unknown` and placeholder labels because the backend does not hydrate child and assignment objects yet."
							tone="#f8ecd0"
							textColor="#7c4a03"
							frame={frame}
							index={1}
						/>
						<NoteCard
							title="Next scene"
							body="The native intervention overlay stays mocked until we add desktop-window or screen capture."
							tone={colors.rose}
							textColor="#8b3a37"
							frame={frame}
							index={2}
						/>
					</div>
				</Panel>
			</div>
		</AbsoluteFill>
	);
};

const InterventionScene: React.FC<SceneProps> = ({
	frame,
	durationInFrames,
}) => {
	const opacity = clampSceneOpacity(frame, durationInFrames);
	const overlaySpring = spring({
		frame: Math.max(0, frame - 12),
		fps: 30,
		config: {damping: 13, stiffness: 120},
	});
	return (
		<AbsoluteFill
			style={{
				padding: "72px 72px 112px 72px",
				opacity,
				transform: `translateY(${sceneLift(frame)}px)`,
			}}
		>
			<Panel
				title="Intervention moment"
				subtitle="Still mocked: native desktop overlay until OS-level capture is wired"
				height={520}
			>
				<div
					style={{
						position: "absolute",
						inset: 0,
						background:
							"linear-gradient(180deg, rgba(20,27,37,0.98) 0%, rgba(33,18,18,0.95) 100%)",
					}}
				/>
				<div
					style={{
						position: "absolute",
						top: 30,
						left: 30,
						right: 30,
						height: 42,
						borderRadius: 16,
						backgroundColor: "rgba(255,255,255,0.08)",
						display: "flex",
						alignItems: "center",
						padding: "0 16px",
						color: "rgba(255,255,255,0.75)",
						fontFamily: monoFont,
						fontSize: 13,
					}}
				>
					https://youtube.com/watch?v=fortnite
				</div>
				<div
					style={{
						position: "absolute",
						top: 96,
						left: 30,
						right: 30,
						bottom: 26,
						display: "grid",
						gridTemplateColumns: "1.15fr 0.85fr",
						gap: 18,
					}}
				>
					<div
						style={{
							borderRadius: 24,
							background:
								"linear-gradient(180deg, rgba(137,35,35,0.65) 0%, rgba(24,28,34,0.82) 100%)",
							border: "1px solid rgba(255,255,255,0.08)",
							padding: 24,
						}}
					>
						<div
							style={{
								fontFamily: titleFont,
								fontSize: 28,
								fontWeight: 800,
								color: "white",
								letterSpacing: -0.8,
							}}
						>
							Fortnite Chapter 5 highlights
						</div>
						<div
							style={{
								marginTop: 16,
								height: 224,
								borderRadius: 18,
								background:
									"linear-gradient(135deg, rgba(255,130,90,0.65) 0%, rgba(244,201,93,0.38) 100%)",
								border: "1px solid rgba(255,255,255,0.08)",
							}}
						/>
					</div>
					<div
						style={{
							display: "grid",
							gap: 14,
						}}
					>
						<div
							style={{
								borderRadius: 22,
								padding: 18,
								backgroundColor: "rgba(255,255,255,0.07)",
								color: "white",
							}}
						>
							<div
								style={{
									fontFamily: titleFont,
									fontSize: 14,
									opacity: 0.7,
								}}
							>
								Classifier
							</div>
							<div
								style={{
									marginTop: 10,
									fontFamily: titleFont,
									fontSize: 20,
									fontWeight: 800,
								}}
							>
								state = off_task
							</div>
							<div
								style={{
									marginTop: 6,
									fontFamily: monoFont,
									fontSize: 13,
									opacity: 0.78,
								}}
							>
								confidence = 0.90
							</div>
						</div>
						<div
							style={{
								borderRadius: 22,
								padding: 18,
								backgroundColor: "rgba(255,255,255,0.07)",
								color: "white",
								fontFamily: titleFont,
								fontSize: 16,
								lineHeight: 1.4,
							}}
						>
							The system does not block the screen by default. It
							surfaces a direct redirect and logs the event back to the
							session.
						</div>
					</div>
				</div>
				<div
					style={{
						position: "absolute",
						left: "50%",
						top: "50%",
						width: 470,
						transform: `translate(-50%, -50%) scale(${0.8 + overlaySpring * 0.2})`,
						opacity: overlaySpring,
					}}
				>
					<div
						style={{
							borderRadius: 28,
							background:
								"linear-gradient(180deg, rgba(255,252,247,0.98) 0%, rgba(255,244,238,0.98) 100%)",
							boxShadow: "0 34px 90px rgba(0,0,0,0.34)",
							border: `1px solid rgba(255,130,90,0.28)`,
							padding: 28,
						}}
					>
						<div
							style={{
								fontFamily: titleFont,
								fontSize: 28,
								fontWeight: 800,
								color: "#9a3412",
								letterSpacing: -0.8,
							}}
						>
							This looks unrelated to your assignment.
						</div>
						<div
							style={{
								marginTop: 12,
								fontFamily: titleFont,
								fontSize: 18,
								lineHeight: 1.4,
								color: "#7c2d12",
							}}
						>
							Return to your worksheet or open an approved explainer.
						</div>
						<div style={{display: "flex", gap: 12, marginTop: 22}}>
							<div
								style={{
									flex: 1,
									height: 50,
									borderRadius: 16,
									backgroundColor: colors.coral,
									color: "white",
									display: "flex",
									alignItems: "center",
									justifyContent: "center",
									fontFamily: titleFont,
									fontSize: 17,
									fontWeight: 700,
								}}
							>
								Return to work
							</div>
							<div
								style={{
									flex: 1,
									height: 50,
									borderRadius: 16,
									backgroundColor: "rgba(22,50,79,0.08)",
									color: colors.navy,
									display: "flex",
									alignItems: "center",
									justifyContent: "center",
									fontFamily: titleFont,
									fontSize: 17,
									fontWeight: 700,
								}}
							>
								Request approval
							</div>
						</div>
					</div>
				</div>
			</Panel>
		</AbsoluteFill>
	);
};

const ApprovalScene: React.FC<SceneProps> = ({frame, durationInFrames}) => {
	const opacity = clampSceneOpacity(frame, durationInFrames);
	const pulse = interpolate(frame % 36, [0, 18, 35], [1, 1.04, 1], {
		easing: ease,
		extrapolateLeft: "clamp",
		extrapolateRight: "clamp",
	});
	return (
		<AbsoluteFill
			style={{
				padding: "72px 72px 112px 72px",
				opacity,
				transform: `translateY(${sceneLift(frame)}px)`,
			}}
		>
			<div style={{display: "flex", gap: 22, height: 520}}>
				<Panel
					width={896}
					height={520}
					title="Parent approval inbox"
					subtitle="Live capture of a pending request"
				>
					<div
						style={{
							transform: `scale(${interpolate(pulse, [1, 1.04], [0.992, 1])})`,
							transformOrigin: "center center",
							height: "100%",
						}}
					>
						<LiveCaptureViewport
							src={liveCaptures.approvals}
							label="live approvals"
							scale={1.02}
						/>
					</div>
				</Panel>
				<Panel width={290} height={520} title="Review Notes">
					<div style={{padding: 16, display: "grid", gap: 10}}>
						<NoteCard
							title="Real request rows"
							body="These cards come from the actual approvals API after the capture script posts a live request."
							tone={colors.sage}
							textColor={colors.forest}
							frame={frame}
							index={0}
						/>
						<NoteCard
							title="Why two cards appear"
							body="Multiple pending approvals appear if previous capture runs left requests unresolved. That is the real current behavior."
							tone={colors.sky}
							textColor={colors.navy}
							frame={frame}
							index={1}
						/>
						<NoteCard
							title="Delivery path"
							body="Approval resolution still rides the existing websocket path back to the desktop client."
							tone="#f8ecd0"
							textColor="#7c4a03"
							frame={frame}
							index={2}
						/>
					</div>
				</Panel>
			</div>
		</AbsoluteFill>
	);
};

const SummaryScene: React.FC<SceneProps> = ({frame, durationInFrames}) => {
	const opacity = clampSceneOpacity(frame, durationInFrames);
	const progress = spring({
		frame,
		fps: 30,
		config: {damping: 17, stiffness: 90},
	});
	return (
		<AbsoluteFill
			style={{
				padding: "72px 72px 112px 72px",
				opacity,
				transform: `translateY(${sceneLift(frame)}px)`,
			}}
		>
			<div style={{display: "flex", gap: 22, height: 520}}>
				<Panel
					width={896}
					title="Session summary"
					subtitle="Live capture generated through the running backend"
					style={{
						transform: `translateY(${(1 - progress) * 10}px)`,
						opacity: interpolate(progress, [0, 1], [0.45, 1]),
					}}
				>
					<LiveCaptureViewport
						src={liveCaptures.summary}
						label="live summary"
						scale={1.02}
					/>
				</Panel>
				<Panel
					width={290}
					title="Wrap-up"
					subtitle="This stage is live too"
					style={{
						transform: `translateY(${(1 - progress) * 18}px)`,
						opacity: interpolate(progress, [0, 1], [0.35, 1]),
					}}
				>
					<div style={{padding: 16, display: "grid", gap: 10}}>
						<NoteCard
							title="Generated path"
							body="The capture script ends the session, then calls the summary endpoint before taking this screenshot."
							tone={colors.sage}
							textColor={colors.forest}
							frame={frame}
							index={0}
						/>
						<NoteCard
							title="Real narrative"
							body="The metrics and narrative shown here are what the app renders after summary generation."
							tone={colors.sky}
							textColor={colors.navy}
							frame={frame}
							index={1}
						/>
						<NoteCard
							title="Next upgrade"
							body="Once desktop capture is wired, this Remotion cut can become almost entirely live."
							tone={colors.rose}
							textColor="#8b3a37"
							frame={frame}
							index={2}
						/>
					</div>
				</Panel>
			</div>
		</AbsoluteFill>
	);
};

export const MentorOSWalkthrough: React.FC = () => {
	const frame = useCurrentFrame();
	return (
		<AbsoluteFill
			style={{
				background:
					"linear-gradient(180deg, #f7efe4 0%, #f3ede6 52%, #edeef3 100%)",
			}}
		>
			<div
				style={{
					position: "absolute",
					inset: 0,
					background:
						"radial-gradient(circle at 10% 8%, rgba(244,201,93,0.3), transparent 24%), radial-gradient(circle at 88% 14%, rgba(15,118,110,0.22), transparent 24%), radial-gradient(circle at 78% 82%, rgba(255,130,90,0.18), transparent 20%)",
				}}
			/>
			<Sequence durationInFrames={90}>
				<IntroScene frame={frame} durationInFrames={90} />
			</Sequence>
			<Sequence from={90} durationInFrames={120}>
				<DashboardScene frame={frame - 90} durationInFrames={120} />
			</Sequence>
			<Sequence from={210} durationInFrames={120}>
				<DesktopScene frame={frame - 210} durationInFrames={120} />
			</Sequence>
			<Sequence from={330} durationInFrames={120}>
				<InterventionScene frame={frame - 330} durationInFrames={120} />
			</Sequence>
			<Sequence from={450} durationInFrames={90}>
				<ApprovalScene frame={frame - 450} durationInFrames={90} />
			</Sequence>
			<Sequence from={540} durationInFrames={120}>
				<SummaryScene frame={frame - 540} durationInFrames={120} />
			</Sequence>
			<ChapterRail frame={frame} />
		</AbsoluteFill>
	);
};
