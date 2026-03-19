/**
 * WebSocket message types for real-time chat communication
 */

// Client -> Server messages
export type ClientMessage =
  | {
      type: "user_message";
      content: string;
      file_ids?: string[];
    }
  | {
      type: "stop_generation";
      execution_id: string;
    }
  | {
      type: "ping";
    };

// Server -> Client messages
export type ServerMessage =
  | {
      type: "connected";
      session_id: string;
    }
  | {
      type: "assistant_message_start";
    }
  | {
      type: "assistant_message_delta";
      delta: string;
    }
  | {
      type: "assistant_message_complete";
      content: string;
      message_id: string;
    }
  | {
      type: "code_generated";
      code: string;
      execution_id: string;
    }
  | {
      type: "execution_status";
      status: "pending" | "running" | "success" | "failed";
      execution_id: string;
      stdout?: string;
      stderr?: string;
      error?: string;
      execution_time_ms?: number;
    }
  | {
      type: "artifact_created";
      artifact: {
        id: string;
        type: string;
        title: string;
        content_url: string;
      };
    }
  | {
      type: "done";
    }
  | {
      type: "pong";
    }
  | {
      type: "error";
      message: string;
    };

export interface WebSocketState {
  isConnected: boolean;
  isConnecting: boolean;
  error: string | null;
}
