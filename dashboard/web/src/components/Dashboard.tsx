import React from "react";
import { RealtimeProvider } from "../context/RealtimeContext";
import StatusPanel from "./StatusPanel";
import PitchMap from "./PitchMap";
import InsightsPanel from "./InsightsPanel";
import AlertsPanel from "./AlertsPanel";
import Heatmap from "./Heatmap";

const Dashboard: React.FC = () => {
  return (
    <RealtimeProvider>
      <div style={{ padding: 16, maxWidth: 1400, margin: "0 auto" }}>
        <StatusPanel />
        <div style={{ display: "grid", gap: 12, gridTemplateColumns: "2fr 1fr" }}>
          <div style={{ display: "grid", gap: 12 }}>
            <PitchMap />
            <Heatmap />
          </div>
          <div style={{ display: "grid", gap: 12 }}>
            <InsightsPanel />
            <AlertsPanel />
          </div>
        </div>
      </div>
    </RealtimeProvider>
  );
};

export default Dashboard;

