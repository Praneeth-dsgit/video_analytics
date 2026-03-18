export interface PlayerMetric {
  track_id: number;
  display_id?: string;
  team: string;
  position_m: [number, number];
  speed_m_s: number;
  distance_m: number;
}

export interface GoalEvent {
  time_sec: number;
  team: string;
  player_id: number;
  scorer_display_id?: string;
}

/** LLM insights for coach / organizer / fan / club */
export interface CoachInsight {
  phase_of_play?: string | null;
  tactical_note?: string | null;
  pressing_team?: string | null;
  shape_note?: string | null;
  key_area?: string | null;
}
export interface OrganizerInsight {
  match_phase?: string | null;
  intensity?: string | null;
  notable_moment?: string | null;
}
export interface FanInsight {
  headline?: string | null;
  momentum?: string | null;
  drama_note?: string | null;
}
export interface ClubInsight {
  performance_note?: string | null;
  standout_area?: string | null;
}
export interface LLMInsights {
  coach?: CoachInsight | null;
  organizer?: OrganizerInsight | null;
  fan?: FanInsight | null;
  club?: ClubInsight | null;
}

export interface AnalyticsPayload {
  frame_index: number;
  players: Record<string, PlayerMetric>;
  ball_position_px: [number, number] | null;
  current_possession_player_id: number | null;
  current_possession_display_id?: string | null;
  team_possession: { team_a?: number; team_b?: number; white?: number; black?: number };
  goals_team_a?: number;
  goals_team_b?: number;
  goals_white?: number;
  goals_black?: number;
  goal_events?: GoalEvent[];
  llm_comment?: string;
  llm_insights?: LLMInsights;
  /** True when pipeline was started with --use-llm */
  llm_enabled?: boolean;
  /** LLM-derived team labels (e.g. "Red", "Blue") instead of hardcoded White/Black */
  team_a_display_name?: string;
  team_b_display_name?: string;
  heatmap: number[][];
}
