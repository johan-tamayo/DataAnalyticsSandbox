"use client";

import { useState, type KeyboardEvent } from "react";
import { Send } from "lucide-react";
import { Button } from "@/components/ui/button";
import { MentionInput } from "./mention-input";
import { useFileAttachmentStore } from "@/lib/store/file-attachment-store";
import type { UploadedFile } from "@/types/file";

interface ChatInputProps {
  sessionId: string;
  availableFiles: UploadedFile[];
  onSend: (message: string, fileIds: string[]) => void;
  disabled?: boolean;
  placeholder?: string;
}

export function ChatInput({
  sessionId,
  availableFiles,
  onSend,
  disabled = false,
  placeholder = "Type your message... Use @ to mention files",
}: ChatInputProps) {
  const [message, setMessage] = useState("");

  const { getAttachments, addAttachment, clearAttachments } = useFileAttachmentStore();
  const attachedFiles = getAttachments(sessionId);

  const handleSend = () => {
    if (!message.trim() || disabled) return;

    const fileIds = attachedFiles.map((f) => f.id);
    onSend(message.trim(), fileIds);
    setMessage("");
    clearAttachments(sessionId);
  };

  const handleMentionAdd = (id: string, display: string) => {
    const file = availableFiles.find((f) => f.id === id);
    if (file) {
      addAttachment(sessionId, {
        id: file.id,
        original_filename: file.original_filename,
        file_size: file.file_size,
      });
    }
  };

  const handleKeyDown = (e: KeyboardEvent) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <div className="flex gap-2 items-end">
      <div className="flex-1">
        <MentionInput
          value={message}
          onChange={setMessage}
          onKeyDown={handleKeyDown}
          placeholder={placeholder}
          disabled={disabled}
          availableFiles={availableFiles}
          onMentionAdd={handleMentionAdd}
        />
      </div>

      <Button
        onClick={handleSend}
        disabled={disabled || !message.trim()}
        size="icon"
        className="h-[60px] w-[60px] shrink-0"
      >
        <Send className="h-5 w-5" />
      </Button>
    </div>
  );
}
