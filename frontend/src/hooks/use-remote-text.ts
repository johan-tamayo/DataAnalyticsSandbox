"use client";

import { useState, useEffect } from "react";

/**
 * Fetches text content from a remote URL.
 * Returns loading / error state and the fetched content.
 */
export function useRemoteText(contentUrl: string, enabled = true) {
  const [content, setContent] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [hasError, setHasError] = useState(false);

  const [prevKey, setPrevKey] = useState({ contentUrl, enabled });
  if (contentUrl !== prevKey.contentUrl || enabled !== prevKey.enabled) {
    setPrevKey({ contentUrl, enabled });
    setIsLoading(true);
    setHasError(false);
    setContent(null);
  }

  useEffect(() => {
    if (!enabled) return;

    let cancelled = false;

    fetch(contentUrl)
      .then((res) => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        return res.text();
      })
      .then((text) => {
        if (!cancelled) {
          setContent(text);
          setIsLoading(false);
        }
      })
      .catch(() => {
        if (!cancelled) {
          setHasError(true);
          setIsLoading(false);
        }
      });

    return () => {
      cancelled = true;
    };
  }, [contentUrl, enabled]);

  return { content, isLoading, hasError };
}
