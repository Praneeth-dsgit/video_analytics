import json
from typing import Dict, Any

import numpy as np
import streamlit as st
import websockets


st.set_page_config(page_title="Football Coach Dashboard", layout="wide")


def fetch_latest_analytics(ws_uri: str) -> Dict[str, Any] | None:
    """
    Fetch a single analytics message from the WebSocket server.
    Uses a short-lived connection so the Streamlit app stays responsive.
    """
    try:
        with websockets.sync.client.connect(ws_uri) as websocket:  # type: ignore[attr-defined]
            msg = websocket.recv()
            return json.loads(msg)
    except Exception:
        return None


def render_team_panels(team_possession: Dict[str, float]):
    col_a, col_b = st.columns(2)
    with col_a:
        st.subheader("Team A")
        st.metric("Possession", f"{team_possession.get('team_a', 0):.1f}%")
    with col_b:
        st.subheader("Team B")
        st.metric("Possession", f"{team_possession.get('team_b', 0):.1f}%")


def render_player_tables(players: Dict[str, Any]):
    team_a_rows, team_b_rows = [], []
    for pid, m in players.items():
        row = {
            "Player ID": pid,
            "Speed (m/s)": f"{m.get('speed_m_s', 0):.2f}",
            "Distance (m)": f"{m.get('distance_m', 0):.1f}",
        }
        if m.get("team") == "team_a":
            team_a_rows.append(row)
        else:
            team_b_rows.append(row)

    col_a, col_b = st.columns(2)
    with col_a:
        st.markdown("#### Team A players")
        if team_a_rows:
            st.table(team_a_rows)
        else:
            st.write("No players tracked yet.")
    with col_b:
        st.markdown("#### Team B players")
        if team_b_rows:
            st.table(team_b_rows)
        else:
            st.write("No players tracked yet.")


def render_heatmap(heatmap):
    st.markdown("#### Player Movement Heatmap")
    if heatmap:
        arr = np.array(heatmap, dtype=float)
        norm = arr / (arr.max() + 1e-6)
        st.image(norm, caption="Higher intensity = more time spent", clamp=True)
    else:
        st.write("No heatmap data yet.")


def main():
    st.title("Real-time Football Coach Dashboard")

    with st.sidebar:
        st.header("Connection")
        ws_host = st.text_input("WebSocket URL", "ws://localhost:8765")
        refresh_rate = st.slider("Refresh every (seconds)", 0.2, 2.0, 0.5, 0.1)

    if not ws_host:
        st.warning("Enter WebSocket URL to start.")
        return

    analytics = fetch_latest_analytics(ws_host)
    if not analytics:
        st.warning("Waiting for analytics data from server...")
        # Immediately trigger a rerun to poll again
        if hasattr(st, "rerun"):
            st.rerun()
        return

    players = analytics.get("players", {})
    team_possession = analytics.get("team_possession", {})
    heatmap = analytics.get("heatmap", [])
    possession_player_id = analytics.get("current_possession_player_id")

    st.markdown("### Match Overview")
    render_team_panels(team_possession)

    if possession_player_id is not None:
        st.info(f"Current ball possession: Player {possession_player_id}")

    st.markdown("### Player Metrics")
    render_player_tables(players)

    st.markdown("### Tactical View")
    render_heatmap(heatmap)

    # Trigger periodic refresh if supported by this Streamlit version
    if hasattr(st, "rerun"):
        st.rerun()


if __name__ == "__main__":
    main()


