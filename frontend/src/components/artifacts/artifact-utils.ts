import { Image as ImageIcon, Table, BarChart3, FileText, Braces, File } from "lucide-react";
import { createElement, type ReactNode } from "react";

type IconSize = "sm" | "md";

const SIZE_MAP: Record<IconSize, string> = {
  sm: "h-4 w-4",
  md: "h-5 w-5",
};

export function getArtifactIcon(type: string, size: IconSize = "sm", extraClass = ""): ReactNode {
  const cls = `${SIZE_MAP[size]} ${extraClass}`.trim();
  switch (type) {
    case "plot_png":
    case "plot_svg":
      return createElement(ImageIcon, { className: cls });
    case "plot_html":
      return createElement(BarChart3, { className: cls });
    case "table_html":
    case "table_csv":
      return createElement(Table, { className: cls });
    case "text":
      return createElement(FileText, { className: cls });
    case "json":
      return createElement(Braces, { className: cls });
    default:
      return createElement(File, { className: cls });
  }
}

export function getArtifactLabel(type: string): string {
  switch (type) {
    case "plot_png":
      return "PNG Plot";
    case "plot_svg":
      return "SVG Plot";
    case "plot_html":
      return "Interactive Plot";
    case "table_html":
      return "HTML Table";
    case "table_csv":
      return "CSV Table";
    case "text":
      return "Text";
    case "json":
      return "JSON";
    default:
      return "File";
  }
}

export function getArtifactBadgeVariant(type: string): "default" | "secondary" | "outline" {
  if (type.startsWith("plot_")) return "default";
  if (type.startsWith("table_")) return "secondary";
  return "outline";
}

export function hasPreview(type: string): boolean {
  return (
    type.startsWith("plot_") || type.startsWith("table_") || type === "text" || type === "json"
  );
}
