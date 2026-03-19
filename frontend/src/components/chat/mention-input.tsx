"use client";

// @ts-expect-error -- fork has no type declarations
import { MentionsInput, Mention } from "react-mentions";
import type { UploadedFile } from "@/types/file";
import { formatFileSize } from "@/lib/utils";
import "./mention-input.css";

interface SuggestionDataItem {
  id: string | number;
  display?: string;
}

interface MentionInputProps {
  value: string;
  onChange: (value: string) => void;
  onKeyDown: (e: React.KeyboardEvent) => void;
  placeholder?: string;
  disabled?: boolean;
  availableFiles: UploadedFile[];
  onMentionAdd?: (id: string, display: string) => void;
}

export function MentionInput({
  value,
  onChange,
  onKeyDown,
  placeholder,
  disabled = false,
  availableFiles,
  onMentionAdd,
}: MentionInputProps) {
  const mentionData: SuggestionDataItem[] = availableFiles.map((file) => ({
    id: file.id,
    display: file.original_filename,
  }));

  return (
    <MentionsInput
      value={value}
      onChange={(e: { target: { value: string } }) => onChange(e.target.value)}
      onKeyDown={onKeyDown}
      placeholder={placeholder}
      disabled={disabled}
      className="mention-input"
      singleLine={false}
      allowSuggestionsAboveCursor
      style={{
        control: {
          minHeight: 60,
          maxHeight: 200,
        },
        input: {
          padding: "0.75rem",
          outline: "none",
          border: "none",
          overflow: "auto",
        },
        highlighter: {
          padding: "0.75rem",
          border: "none",
          overflow: "hidden",
        },
      }}
    >
      <Mention
        trigger="@"
        data={mentionData}
        onAdd={(id: string | number, display: string) => {
          onMentionAdd?.(String(id), String(display));
        }}
        displayTransform={(_id: string, display: string) => `@${display}`}
        renderSuggestion={(suggestion: SuggestionDataItem) => {
          const file = availableFiles.find((f) => f.id === suggestion.id);
          return (
            <div className="flex items-center justify-between gap-2 w-full">
              <span className="flex-1 overflow-hidden text-ellipsis whitespace-nowrap text-sm">
                {suggestion.display}
              </span>
              {file && (
                <span className="text-xs opacity-60 shrink-0">
                  {formatFileSize(file.file_size)}
                </span>
              )}
            </div>
          );
        }}
      />
    </MentionsInput>
  );
}
