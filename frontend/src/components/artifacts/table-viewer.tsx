"use client";

import { useMemo, useCallback } from "react";
import { cn } from "@/lib/utils";
import { Skeleton } from "@/components/ui/skeleton";
import { AlertCircle } from "lucide-react";
import { useHtmlBlobUrl } from "@/hooks/use-html-blob-url";
import { useRemoteText } from "@/hooks/use-remote-text";

interface TableViewerProps {
  type: string;
  contentUrl: string;
  title: string;
  className?: string;
  maxHeight?: string;
}

function parseCSV(text: string): { headers: string[]; rows: string[][] } {
  const lines = text.split("\n").filter((l) => l.trim());
  if (lines.length === 0) return { headers: [], rows: [] };

  const parseLine = (line: string): string[] => {
    const result: string[] = [];
    let current = "";
    let inQuotes = false;

    for (let i = 0; i < line.length; i++) {
      const char = line[i];
      if (char === '"') {
        if (inQuotes && line[i + 1] === '"') {
          current += '"';
          i++;
        } else {
          inQuotes = !inQuotes;
        }
      } else if ((char === "," || char === "\t") && !inQuotes) {
        result.push(current.trim());
        current = "";
      } else {
        current += char;
      }
    }
    result.push(current.trim());
    return result;
  };

  const headers = parseLine(lines[0]);
  const rows = lines.slice(1).map(parseLine);
  return { headers, rows };
}

function CSVTable({ content, maxHeight }: { content: string; maxHeight?: string }) {
  const { headers, rows } = useMemo(() => parseCSV(content), [content]);

  if (headers.length === 0) {
    return (
      <div className="flex items-center justify-center py-8 text-muted-foreground text-sm">
        No data to display
      </div>
    );
  }

  return (
    <div className="overflow-auto rounded-lg border" style={{ maxHeight }}>
      <table className="w-full text-sm">
        <thead className="sticky top-0 z-10">
          <tr className="bg-muted border-b">
            <th className="px-3 py-2 text-left font-medium text-muted-foreground text-xs w-10">
              #
            </th>
            {headers.map((header, i) => (
              <th
                key={i}
                className="px-3 py-2 text-left font-medium text-muted-foreground text-xs whitespace-nowrap"
              >
                {header}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, i) => (
            <tr key={i} className="border-b last:border-b-0 hover:bg-muted/50 transition-colors">
              <td className="px-3 py-1.5 text-muted-foreground text-xs tabular-nums">{i + 1}</td>
              {row.map((cell, j) => (
                <td key={j} className="px-3 py-1.5 whitespace-nowrap max-w-[300px] truncate">
                  {cell}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

const TABLE_HTML_WRAPPER = (body: string) => `<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
  *, *::before, *::after { box-sizing: border-box; }
  body {
    margin: 0; padding: 8px;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    font-size: 13px; color: #e4e4e7; background: #18181b;
  }
  table {
    border-collapse: collapse; width: 100%;
  }
  th, td {
    padding: 6px 10px; text-align: left; border: 1px solid #27272a;
    white-space: nowrap;
  }
  th {
    background: #27272a; color: #a1a1aa; font-weight: 600;
    position: sticky; top: 0; z-index: 1;
  }
  tr:hover td { background: #27272a80; }
</style>
</head>
<body>${body}</body>
</html>`;

function wrapTableFragment(html: string): string {
  const isFragment =
    !html.trimStart().toLowerCase().startsWith("<!doctype") &&
    !html.trimStart().toLowerCase().startsWith("<html");
  return isFragment ? TABLE_HTML_WRAPPER(html) : html;
}

export function TableViewer({
  type,
  contentUrl,
  title,
  className,
  maxHeight = "400px",
}: TableViewerProps) {
  const isHtml = type === "table_html";
  const isCsv = type === "table_csv";

  const transformHtml = useCallback((html: string) => wrapTableFragment(html), []);
  const {
    blobUrl,
    isLoading: htmlLoading,
    hasError: htmlError,
  } = useHtmlBlobUrl(contentUrl, isHtml, transformHtml);
  const {
    content: csvContent,
    isLoading: csvLoading,
    hasError: csvError,
  } = useRemoteText(contentUrl, isCsv);

  if (isHtml) {
    return (
      <div className={cn("relative rounded-lg overflow-hidden border", className)}>
        {htmlLoading && <Skeleton className="absolute inset-0 z-10 rounded-lg" />}
        {htmlError ? (
          <div className="flex flex-col items-center justify-center gap-2 py-12 text-muted-foreground">
            <AlertCircle className="h-8 w-8" />
            <p className="text-sm">Failed to load table</p>
          </div>
        ) : blobUrl ? (
          <iframe
            src={blobUrl}
            title={title}
            className="w-full border-0"
            style={{ height: maxHeight }}
            sandbox="allow-same-origin"
          />
        ) : null}
      </div>
    );
  }

  return (
    <div className={cn("rounded-lg", className)}>
      {csvLoading && <Skeleton className="h-48 w-full rounded-lg" />}
      {csvError && (
        <div className="flex flex-col items-center justify-center gap-2 py-12 text-muted-foreground border rounded-lg">
          <AlertCircle className="h-8 w-8" />
          <p className="text-sm">Failed to load CSV data</p>
        </div>
      )}
      {csvContent && <CSVTable content={csvContent} maxHeight={maxHeight} />}
    </div>
  );
}
