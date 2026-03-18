import type { AnalyticsPayload, LLMInsights } from '../types/analytics'

function Block({
  label,
  value,
  className = '',
}: {
  label: string
  value: string | null | undefined
  className?: string
}) {
  if (value == null || value === '') return null
  return (
    <div className={className}>
      <span className="text-xs font-medium uppercase tracking-wide text-slate-500">{label}</span>
      <p className="mt-0.5 text-sm text-slate-200">{value}</p>
    </div>
  )
}

interface MatchInsightsProps {
  analytics: AnalyticsPayload
}

export function MatchInsights({ analytics }: MatchInsightsProps) {
  const insights: LLMInsights | undefined = analytics.llm_insights
  const coach = insights?.coach
  const organizer = insights?.organizer
  const fan = insights?.fan
  const club = insights?.club

  const hasCoach = coach && Object.values(coach).some((v) => v != null && v !== '')
  const hasOrganizer = organizer && Object.values(organizer).some((v) => v != null && v !== '')
  const hasFan = fan && Object.values(fan).some((v) => v != null && v !== '')
  const hasClub = club && Object.values(club).some((v) => v != null && v !== '')

  const hasAnyCard = hasCoach || hasOrganizer || hasFan || hasClub
  const hasCommentOnly = !hasAnyCard && analytics.llm_comment

  return (
    <section className="rounded-xl bg-slate-800/80 p-6 shadow-lg">
      <h2 className="mb-4 text-lg font-semibold text-slate-200">Live insights</h2>
      {!hasAnyCard && !hasCommentOnly && (
        <div className="rounded-lg border border-slate-600 bg-slate-900/50 p-4 text-slate-400">
          {analytics.llm_enabled ? (
            <>
              <p className="text-sm font-medium text-slate-300">LLM is enabled; waiting for insights.</p>
              <p className="mt-2 text-xs">
                If nothing appears, check: <code className="rounded bg-slate-700 px-1">OPENAI_API_KEY</code> in .env, or Ollama running and <code className="rounded bg-slate-700 px-1">OPENAI_BASE_URL</code> (e.g. http://localhost:11434/v1). Model: <code className="rounded bg-slate-700 px-1">LLM_ANALYTICS_MODEL</code> or gpt-4o-mini.
              </p>
            </>
          ) : (
            <>
              <p className="text-sm font-medium text-slate-300">No live insights yet</p>
              <p className="mt-2 text-xs">
                Run the pipeline with <code className="rounded bg-slate-700 px-1">--use-llm</code> to see coach, organizer, fan and club insights.
                Set <code className="rounded bg-slate-700 px-1">OPENAI_API_KEY</code> or use Ollama with <code className="rounded bg-slate-700 px-1">OPENAI_BASE_URL</code>.
              </p>
              <p className="mt-2 text-xs">
                Example: <code className="rounded bg-slate-700 px-1">python main.py --source your_video.mp4 --use-llm</code>
              </p>
            </>
          )}
        </div>
      )}
      {hasCommentOnly && (
        <div className="rounded-lg border border-indigo-500/30 bg-indigo-950/20 p-4">
          <span className="text-xs font-medium uppercase tracking-wide text-slate-500">Analyst</span>
          <p className="mt-1 text-sm text-slate-200">{analytics.llm_comment}</p>
        </div>
      )}
      {hasAnyCard && (
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {hasCoach && (
          <div className="rounded-lg border border-amber-500/30 bg-amber-950/20 p-4">
            <h3 className="mb-3 flex items-center gap-2 text-sm font-semibold text-amber-200">
              <span aria-hidden>📋</span> Coach
            </h3>
            <div className="space-y-3">
              <Block label="Phase" value={coach.phase_of_play} />
              <Block label="Tactical note" value={coach.tactical_note} />
              <Block label="Pressing" value={coach.pressing_team ? `${coach.pressing_team} pressing` : undefined} />
              <Block label="Shape" value={coach.shape_note} />
              <Block label="Key area" value={coach.key_area} />
            </div>
          </div>
        )}
        {hasOrganizer && (
          <div className="rounded-lg border border-sky-500/30 bg-sky-950/20 p-4">
            <h3 className="mb-3 flex items-center gap-2 text-sm font-semibold text-sky-200">
              <span aria-hidden>📅</span> Organizer
            </h3>
            <div className="space-y-3">
              <Block label="Match phase" value={organizer.match_phase} />
              <Block label="Intensity" value={organizer.intensity} />
              <Block label="Notable moment" value={organizer.notable_moment} />
            </div>
          </div>
        )}
        {hasFan && (
          <div className="rounded-lg border border-orange-500/30 bg-orange-950/20 p-4">
            <h3 className="mb-3 flex items-center gap-2 text-sm font-semibold text-orange-200">
              <span aria-hidden>🔥</span> Fan
            </h3>
            <div className="space-y-3">
              <Block label="Headline" value={fan.headline} />
              <Block label="Momentum" value={fan.momentum ? `${fan.momentum} on top` : undefined} />
              <Block label="Drama" value={fan.drama_note} />
            </div>
          </div>
        )}
        {hasClub && (
          <div className="rounded-lg border border-violet-500/30 bg-violet-950/20 p-4">
            <h3 className="mb-3 flex items-center gap-2 text-sm font-semibold text-violet-200">
              <span aria-hidden>🏟️</span> Club
            </h3>
            <div className="space-y-3">
              <Block label="Performance" value={club.performance_note} />
              <Block label="Standout" value={club.standout_area} />
            </div>
          </div>
        )}
      </div>
      )}
    </section>
  )
}
