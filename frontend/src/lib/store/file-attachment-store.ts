/**
 * Zustand store for managing file attachments in chat
 */
import { create } from "zustand";

export interface FileAttachment {
  id: string;
  original_filename: string;
  file_size: number;
}

interface FileAttachmentStore {
  // Map of session_id -> attached files
  attachments: Map<string, FileAttachment[]>;

  // Get attachments for a session
  getAttachments: (sessionId: string) => FileAttachment[];

  // Add a file attachment to a session
  addAttachment: (sessionId: string, file: FileAttachment) => void;

  // Remove a file attachment from a session
  removeAttachment: (sessionId: string, fileId: string) => void;

  // Clear all attachments for a session
  clearAttachments: (sessionId: string) => void;

  // Check if a file is attached
  isAttached: (sessionId: string, fileId: string) => boolean;
}

export const useFileAttachmentStore = create<FileAttachmentStore>((set, get) => ({
  attachments: new Map(),

  getAttachments: (sessionId: string) => {
    return get().attachments.get(sessionId) || [];
  },

  addAttachment: (sessionId: string, file: FileAttachment) => {
    set((state) => {
      const newAttachments = new Map(state.attachments);
      const currentFiles = newAttachments.get(sessionId) || [];

      // Don't add if already attached
      if (currentFiles.some((f) => f.id === file.id)) {
        return state;
      }

      newAttachments.set(sessionId, [...currentFiles, file]);
      return { attachments: newAttachments };
    });
  },

  removeAttachment: (sessionId: string, fileId: string) => {
    set((state) => {
      const newAttachments = new Map(state.attachments);
      const currentFiles = newAttachments.get(sessionId) || [];
      const filteredFiles = currentFiles.filter((f) => f.id !== fileId);

      if (filteredFiles.length > 0) {
        newAttachments.set(sessionId, filteredFiles);
      } else {
        newAttachments.delete(sessionId);
      }

      return { attachments: newAttachments };
    });
  },

  clearAttachments: (sessionId: string) => {
    set((state) => {
      const newAttachments = new Map(state.attachments);
      newAttachments.delete(sessionId);
      return { attachments: newAttachments };
    });
  },

  isAttached: (sessionId: string, fileId: string) => {
    const files = get().attachments.get(sessionId) || [];
    return files.some((f) => f.id === fileId);
  },
}));
