import type { AnalyticsPayload } from '../types/analytics'

interface MatchOverviewProps {
  analytics: AnalyticsPayload
}

export function MatchOverview({ analytics }: MatchOverviewProps) {
  const { team_possession, current_possession_player_id, current_possession_display_id } = analytics
  const useWhiteBlack =
    team_possession && ('white' in team_possession || 'black' in team_possession)
  const a = team_possession?.white ?? team_possession?.team_a ?? 0
  const b = team_possession?.black ?? team_possession?.team_b ?? 0
  const goalsA = analytics.goals_white ?? analytics.goals_team_a ?? 0
  const goalsB = analytics.goals_black ?? analytics.goals_team_b ?? 0
  const labelA = analytics.team_a_display_name ?? (useWhiteBlack ? 'White' : 'Team A')
  const labelB = analytics.team_b_display_name ?? (useWhiteBlack ? 'Black' : 'Team B')
  const teamLabel = (team: string) =>
    team === 'white' ? labelA : team === 'black' ? labelB : team

  return (
    <section className="rounded-xl bg-slate-800/80 p-6 shadow-lg">
      <h2 className="mb-4 text-lg font-semibold text-slate-200">Match Overview</h2>
      <div className="grid grid-cols-2 gap-4">
        <div className="rounded-lg bg-slate-100/10 p-4 text-center border border-slate-500/40">
          <p className="text-sm font-medium text-slate-200">{labelA}</p>
          <p className="text-3xl font-bold text-white">{goalsA}</p>
          <p className="text-xs text-slate-400">Goals</p>
          <p className="mt-2 text-xl font-semibold text-slate-300">{a.toFixed(1)}%</p>
          <p className="text-xs text-slate-400">Possession</p>
        </div>
        <div className="rounded-lg bg-slate-800/80 p-4 text-center border border-slate-600">
          <p className="text-sm font-medium text-slate-300">{labelB}</p>
          <p className="text-3xl font-bold text-slate-100">{goalsB}</p>
          <p className="text-xs text-slate-400">Goals</p>
          <p className="mt-2 text-xl font-semibold text-slate-400">{b.toFixed(1)}%</p>
          <p className="text-xs text-slate-400">Possession</p>
        </div>
      </div>
      {(current_possession_player_id != null || current_possession_display_id) && (
        <p className="mt-4 rounded bg-slate-700/60 px-3 py-2 text-sm text-slate-200">
          Ball possession: <span className="font-semibold">{current_possession_display_id ?? `Player ${current_possession_player_id}`}</span>
        </p>
      )}
      {analytics.llm_comment && (
        <p className="mt-2 rounded bg-indigo-900/40 px-3 py-2 text-xs text-indigo-200">
          LLM: {analytics.llm_comment}
        </p>
      )}

      {(analytics.goal_events?.length ?? 0) > 0 && (
        <div className="mt-6">
          <h3 className="mb-2 text-sm font-semibold text-slate-300">Goals (time & scorer)</h3>
          <div className="max-h-48 overflow-y-auto rounded-lg border border-slate-600 bg-slate-900/60">
            <table className="w-full text-left text-sm">
              <thead>
                <tr className="border-b border-slate-600 text-slate-400">
                  <th className="py-2 pl-3 pr-2">#</th>
                  <th className="py-2 pr-2">Time</th>
                  <th className="py-2 pr-2">Team</th>
                  <th className="py-2 pr-3">Scorer</th>
                </tr>
              </thead>
              <tbody>
                {analytics.goal_events!.map((g, i) => (
                  <tr key={i} className="border-b border-slate-700/50 last:border-0">
                    <td className="py-1.5 pl-3 font-mono text-slate-400">{i + 1}</td>
                    <td className="py-1.5 font-mono text-slate-200">{g.time_sec}s</td>
                    <td className="py-1.5 capitalize text-slate-200">{teamLabel(g.team)}</td>
                    <td className="py-1.5 font-mono text-slate-200">{g.scorer_display_id ?? `Player ${g.player_id}`}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </section>
  )
}
