"""Machine Doctor: bearing health for an operator.

Run with: streamlit run machine_doctor.py
"""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import health
import validate

HELD_OUT = "Bearing1_3"
BEARING_LABELS = {
    "Bearing1_1": "Bearing 1_1 (used for tuning)",
    "Bearing1_2": "Bearing 1_2 (used for tuning)",
    "Bearing1_3": "Bearing 1_3 (held out from tuning)",
}
BLUE, GRAY, AMBER, RED = "#257de0", "#8a8a8a", "#fbb315", "#dc3c3d"

load_features = st.cache_data(health.load_features)


@st.cache_data
def validation_result(name: str) -> dict:
    """Validation figures for one bearing, calculated by the same code as validate.py."""
    lives = [health.load_features(n)["minutes"].iloc[-1] for n in health.TUNING_BEARINGS]
    return validate.evaluate(name, lives)


def show_status(result: health.Assessment) -> None:
    """The main message: status and recommendation."""
    box, icon, title = {
        "learning": (st.info, "⏳", "LEARNING"),
        "healthy": (st.success, "✅", "HEALTHY"),
        "watch": (st.warning, "⚠️", "WATCH"),
        "act": (st.error, "🛑", "ACT"),
    }[result.status]
    box(f"## {icon} {title}\n\n### {result.recommendation}")


def show_triggers(result: health.Assessment) -> None:
    """The measured values behind the recommendation."""
    st.subheader("Why this recommendation?")
    if result.baseline is None:
        st.write(
            f"The healthy baseline is measured from minute {health.RUN_IN_MIN} to "
            f"{health.BASELINE_END_MIN}. Vibration now: **{result.vibration:.2f} g**."
        )
        return

    now, base, ratio, act = st.columns(4)
    now.metric("Vibration now", f"{result.vibration:.2f} g")
    base.metric("Healthy baseline", f"{result.baseline:.2f} g")
    ratio.metric("Compared with baseline", f"{result.ratio:.2f}×")
    act.metric(
        "Time in ACT", "Not in ACT" if result.act_minutes is None else f"{result.act_minutes:.0f} min"
    )

    watch_g = health.WATCH_RATIO * result.baseline
    act_g = health.ACT_RATIO * result.baseline
    rule = {
        "healthy": f"below the WATCH limit of {health.WATCH_RATIO}× baseline ({watch_g:.2f} g)",
        "watch": f"at or above the WATCH limit of {health.WATCH_RATIO}× baseline ({watch_g:.2f} g), "
        f"but below the ACT limit of {health.ACT_RATIO}× ({act_g:.2f} g)",
        "act": f"at or above the ACT limit of {health.ACT_RATIO}× baseline ({act_g:.2f} g)",
    }[result.status]
    st.write(f"**Rule triggered:** vibration is {result.ratio:.2f}× baseline, {rule}.")


def trend_chart(history: pd.DataFrame, result: health.Assessment) -> go.Figure:
    fig = go.Figure()
    fig.add_scatter(
        x=history["minutes"], y=history["vibration"], name="Each recording",
        line=dict(color=GRAY, width=1), opacity=0.45, hoverinfo="skip",
    )
    fig.add_scatter(
        x=history["minutes"], y=history["smoothed"], name="Smoothed (2 min)",
        line=dict(color=BLUE, width=2), hovertemplate="%{y:.2f} g<extra></extra>",
    )
    top = history["smoothed"].max()
    if result.baseline is not None:
        low = result.baseline - 3 * result.baseline_spread
        high = result.baseline + 3 * result.baseline_spread
        fig.add_hrect(y0=low, y1=high, fillcolor=BLUE, opacity=0.12, line_width=0)
        for name, limit, color in (
            ("WATCH", health.WATCH_RATIO, AMBER),
            ("ACT", health.ACT_RATIO, RED),
        ):
            fig.add_hline(
                y=limit * result.baseline, line=dict(color=color, width=2),
                annotation_text=f"{name} limit", annotation_position="top left",
            )
        top = max(top, health.ACT_RATIO * result.baseline)
    fig.update_layout(
        height=380, margin=dict(l=10, r=10, t=30, b=10), hovermode="x unified",
        legend=dict(orientation="h", y=1.02, yanchor="bottom", x=1, xanchor="right"),
    )
    fig.update_xaxes(title="Minutes since start", showgrid=False)
    # Single spikes may go above the top, the smoothed line always fits.
    fig.update_yaxes(title="Vibration, RMS (g)", range=[0, top * 1.2])
    return fig


def show_margin(result: health.Assessment) -> None:
    """Remaining time, deliberately small: it failed on the held-out bearing."""
    score = validation_result(HELD_OUT)
    with st.container(border=True):
        st.markdown("**🧪 Remaining time (experimental)**")
        estimate, error = st.columns(2)
        if result.margin is None:
            estimate.write("Cannot be estimated now.")
        elif result.margin.high < 1:
            estimate.write(
                f"No useful estimate: vibration is at or near the assumed end level "
                f"({health.END_LEVEL} g)."
            )
        else:
            m = result.margin
            estimate.write(f"About {m.estimate:.0f} min (range {m.low:.0f}–{m.high:.0f} min)")
        error.write(
            f"Mean error on held-out Bearing 1_3: **{score['mean_error_min']:.0f} min**  \n"
            f"Guessing from age alone: **{score['age_only_error_min']:.0f} min**"
        )
        st.caption(
            f"Do not plan from this number. On Bearing 1_3 the real time was inside the range "
            f"{score['share_inside_range']:.0%} of the time, and the error was about the same as "
            "guessing from age. The status and recommendation above do not use it."
        )


def show_limitations() -> None:
    act = {n: validation_result(n)["lasting_act_min_before_end"] for n in BEARING_LABELS}
    st.subheader("Limitations")
    st.markdown(
        "- **Lab data:** real measurements from accelerated tests, where bearings fail in hours "
        "instead of years. The times do not transfer to a real machine.\n"
        "- **Few bearings:** three, all at 1800 rpm and 4000 N. Two were used to set the limits.\n"
        f"- **Warning time varies:** unbroken ACT began {act['Bearing1_3']:.0f} minutes before the "
        f"end of the test for Bearing 1_3, but only {act['Bearing1_2']:.0f} minutes before for "
        "Bearing 1_2.\n"
        "- **Needs field validation** before it is used for real maintenance decisions."
    )
    st.caption(
        "Data: FEMTO-ST / PRONOSTIA, IEEE PHM 2012 challenge. Nectoux et al., *PRONOSTIA: An "
        "Experimental Platform for Bearings Accelerated Life Test*, 2012. "
        "Recommendations come from fixed rules, not from an AI model."
    )


def main() -> None:
    st.set_page_config(page_title="Machine Doctor", page_icon="🩺", layout="wide")
    st.title("🩺 Machine Doctor")
    st.caption("Replay of real bearing tests. Only data up to the chosen time is used.")

    choose, replay = st.columns([1, 2])
    name = choose.selectbox("Bearing", list(BEARING_LABELS), format_func=BEARING_LABELS.get)
    run = load_features(name)
    now = replay.slider(
        "Time since start (minutes)", 1, int(run["minutes"].iloc[-1]), 60, key=f"time_{name}"
    )

    result = health.assess(run, now)
    show_status(result)
    show_triggers(result)
    st.subheader("Vibration over time")
    history = health.add_vibration(run[run["minutes"] <= now])
    st.plotly_chart(trend_chart(history, result), width="stretch")
    if result.baseline is not None:
        st.caption("Shaded band: normal variation around the healthy baseline.")
    show_margin(result)
    show_limitations()


if __name__ == "__main__":
    main()
