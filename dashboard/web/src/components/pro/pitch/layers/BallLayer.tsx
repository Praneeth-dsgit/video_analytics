import React from "react";

export const BallLayer: React.FC<{ ball: { x: number; y: number } | null }> = ({ ball }) => {
  if (!ball) return null;
  const cx = ball.x * 100;
  const cy = ball.y * 60;
  return (
    <g>
      <circle cx={cx} cy={cy} r={1.2} fill="rgba(255,255,255,0.95)" stroke="rgba(0,0,0,0.45)" strokeWidth={0.35} />
      <circle cx={cx} cy={cy} r={2.3} fill="rgba(255,255,255,0.08)" />
    </g>
  );
};

