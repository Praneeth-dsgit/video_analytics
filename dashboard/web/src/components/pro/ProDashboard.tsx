import React from "react";
import { RealtimeProvider } from "../../context/RealtimeContext";
import { TopBar } from "./TopBar";
import { PitchCanvas } from "./pitch/PitchCanvas";
import { InsightsFeed } from "./insights/InsightsFeed";
import { AnalystTabs } from "./right/AnalystTabs";

export const ProDashboard: React.FC = () => {
  return (
    <RealtimeProvider>
      <div className="min-h-screen bg-[#0B0F14]">
        <TopBar />
        <main className="mx-auto grid max-w-[1600px] grid-cols-1 gap-4 px-5 py-5 lg:grid-cols-[1.55fr_1fr_1fr]">
          {/* LEFT: Pitch */}
          <div className="grid gap-4">
            <PitchCanvas />
          </div>

          {/* CENTER: Insights feed */}
          <div className="grid gap-4">
            <InsightsFeed />
          </div>

          {/* RIGHT: Tabs + alerts */}
          <div className="grid gap-4">
            <AnalystTabs />
          </div>
        </main>
      </div>
    </RealtimeProvider>
  );
};

