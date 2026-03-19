"use client";

import { useState, useEffect, useRef } from "react";

/**
 * Fetches HTML content from a URL, optionally transforms it,
 * then creates a blob URL suitable for rendering in an iframe.
 */
export function useHtmlBlobUrl(
  contentUrl: string,
  enabled: boolean,
  transform?: (html: string) => string
) {
  const [blobUrl, setBlobUrl] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [hasError, setHasError] = useState(false);
  const prevBlobRef = useRef<string | null>(null);

  const [prevKey, setPrevKey] = useState({ contentUrl, enabled });
  if (contentUrl !== prevKey.contentUrl || enabled !== prevKey.enabled) {
    setPrevKey({ contentUrl, enabled });
    setIsLoading(true);
    setHasError(false);
    setBlobUrl(null);
  }

  useEffect(() => {
    if (!enabled) return;

    let cancelled = false;

    fetch(contentUrl)
      .then((res) => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        return res.text();
      })
      .then((html) => {
        if (cancelled) return;
        const doc = transform ? transform(html) : html;
        const blob = new Blob([doc], { type: "text/html" });
        const url = URL.createObjectURL(blob);

        if (prevBlobRef.current) URL.revokeObjectURL(prevBlobRef.current);
        prevBlobRef.current = url;

        setBlobUrl(url);
        setIsLoading(false);
      })
      .catch(() => {
        if (!cancelled) {
          setHasError(true);
          setIsLoading(false);
        }
      });

    return () => {
      cancelled = true;
      if (prevBlobRef.current) {
        URL.revokeObjectURL(prevBlobRef.current);
        prevBlobRef.current = null;
      }
    };
  }, [contentUrl, enabled, transform]);

  return { blobUrl, isLoading, hasError };
}
