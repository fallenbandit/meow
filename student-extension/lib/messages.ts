export type PopupMessage =
  | { type: "popup:init" }
  | { type: "sessions:refresh" }
  | { type: "session:select"; sessionId: string }
  | { type: "monitoring:start" }
  | { type: "monitoring:stop" }
  | { type: "sampling:run"; force?: boolean };

export type ContentMessage =
  | {
      type: "approval:create";
      requestedTarget: string;
      childReason: string;
    }
  | { type: "sampling:run"; force?: boolean };

export type ExtensionMessage = PopupMessage | ContentMessage;
