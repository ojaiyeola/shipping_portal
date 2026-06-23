import { confidenceBadgeClass } from "@/lib/utils";

export default function ConfidenceBadge({ score }: { score: number }) {
  return (
    <span
      className={`inline-flex rounded-full px-3 py-1 text-sm font-semibold ${confidenceBadgeClass(score)}`}
    >
      Confidence: {score.toFixed(1)}%
    </span>
  );
}
