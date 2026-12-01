import type { LucideIcon } from "lucide-react";

export function FeatureIllustration({
  symbol: Symbol,
  tone = "blue",
  size = "card",
  artwork,
  workflowIcon,
  homeIcon,
  metricIcon,
}: {
  symbol: LucideIcon;
  tone?: "blue" | "teal" | "violet" | "amber" | "rose";
  size?: "compact" | "card" | "feature";
  artwork?: string;
  workflowIcon?: number;
  homeIcon?: number;
  metricIcon?: number;
}) {
  const index = metricIcon ?? homeIcon ?? workflowIcon;
  const columns = metricIcon !== undefined || homeIcon !== undefined ? 3 : 4;
  const rows = metricIcon === undefined ? 3 : 2;
  const sheetClass = metricIcon !== undefined ? " metric-artwork" : homeIcon !== undefined ? " home-artwork" : "";
  return <span aria-hidden="true" className={`feature-illustration feature-${size}`} data-tone={tone}>
    {artwork ? <img className="feature-artwork" src={`./brand/sculpted/${artwork}.png`} alt="" loading="lazy" />
      : index !== undefined ? <span className={`feature-artwork workflow-artwork${sheetClass}`} style={{
        backgroundPosition: `${(index % columns) * 100 / (columns - 1)}% ${Math.floor(index / columns) * 100 / (rows - 1)}%`,
      }} /> : <Symbol strokeWidth={1.65} />}
  </span>;
}
