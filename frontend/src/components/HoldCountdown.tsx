import { useEffect, useState } from "react";

interface HoldCountdownProps {
  remainingSeconds: number;
  onExpire?: () => void;
}

export function formatMmSs(totalSeconds: number): string {
  const safe = Math.max(0, totalSeconds);
  const mins = Math.floor(safe / 60);
  const secs = safe % 60;
  return `${String(mins).padStart(2, "0")}:${String(secs).padStart(2, "0")}`;
}

export function HoldCountdown({ remainingSeconds, onExpire }: HoldCountdownProps) {
  const [secondsLeft, setSecondsLeft] = useState(Math.max(0, remainingSeconds));

  useEffect(() => {
    const initial = Math.max(0, remainingSeconds);
    setSecondsLeft(initial);
    if (initial <= 0) {
      onExpire?.();
      return;
    }

    const deadlineMs = Date.now() + initial * 1000;
    const timer = window.setInterval(() => {
      const next = Math.max(0, Math.ceil((deadlineMs - Date.now()) / 1000));
      setSecondsLeft(next);
      if (next <= 0) {
        window.clearInterval(timer);
        onExpire?.();
      }
    }, 1000);

    return () => window.clearInterval(timer);
  }, [remainingSeconds, onExpire]);

  const urgent = secondsLeft > 0 && secondsLeft <= 120;
  const expired = secondsLeft <= 0;

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1 font-mono text-sm font-semibold ${
        expired
          ? "border-rose-200 bg-rose-50 text-rose-700"
          : urgent
            ? "border-amber-300 bg-amber-100 text-amber-900"
            : "border-emerald-200 bg-emerald-50 text-emerald-800"
      }`}
    >
      <span>{expired ? "Час вичерпано" : `Залишилось: ${formatMmSs(secondsLeft)}`}</span>
    </span>
  );
}
