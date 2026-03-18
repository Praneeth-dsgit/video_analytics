import type { AnalyticsPayload } from '../types/analytics'

interface PlayerMetricsProps {
  analytics: AnalyticsPayload
}

export function PlayerMetrics({ analytics }: PlayerMetricsProps) {
  const players = analytics.players ?? {}
  const teamA = Object.entries(players).filter(
    ([, m]) => m.team === 'white' || m.team === 'team_a'
  )
  const teamB = Object.entries(players).filter(
    ([, m]) => m.team === 'black' || m.team === 'team_b'
  )
  const labelA = analytics.team_a_display_name ?? (teamA.some(([, m]) => m.team === 'white') ? 'White' : 'Team A')
  const labelB = analytics.team_b_display_name ?? (teamB.some(([, m]) => m.team === 'black') ? 'Black' : 'Team B')

  const Table = ({ rows, teamLabel }: { rows: [string, { display_id?: string; speed_m_s: number; distance_m: number }][]; teamLabel: string }) => (
    <div className="rounded-lg bg-slate-800/60 p-4">
      <h3 className="mb-2 text-sm font-semibold text-slate-300">{teamLabel}</h3>
      <div className="max-h-64 overflow-y-auto">
        <table className="w-full text-left text-sm">
          <thead>
            <tr className="border-b border-slate-600 text-slate-400">
              <th className="py-2 pr-4">ID</th>
              <th className="py-2 pr-4">Speed (m/s)</th>
              <th className="py-2">Distance (m)</th>
            </tr>
          </thead>
          <tbody>
            {rows.length === 0 ? (
              <tr><td colSpan={3} className="py-4 text-slate-500">No players</td></tr>
            ) : (
              rows.map(([id, m]) => (
                <tr key={id} className="border-b border-slate-700/50">
                  <td className="py-1.5 font-mono">{m.display_id ?? id}</td>
                  <td className="py-1.5">{m.speed_m_s.toFixed(2)}</td>
                  <td className="py-1.5">{m.distance_m.toFixed(1)}</td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  )

  return (
    <section className="rounded-xl bg-slate-800/80 p-6 shadow-lg">
      <h2 className="mb-4 text-lg font-semibold text-slate-200">Player Metrics</h2>
      <div className="grid grid-cols-2 gap-6">
        <Table rows={teamA} teamLabel={labelA} />
        <Table rows={teamB} teamLabel={labelB} />
      </div>
    </section>
  )
}
