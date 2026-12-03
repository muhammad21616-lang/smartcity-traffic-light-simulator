
import streamlit as st
import pandas as pd
import plotly.graph_objects as go

from simulation import Simulation, compare, DIRECTIONS, AXIS

st.set_page_config(
    page_title="SmartCity AI Traffic Simulator",
    page_icon="🚦",
    layout="wide"
)

st.title("🚦 SmartCity AI Traffic Intelligence Lab")
st.caption(
    "Intelligent Traffic Signal Simulation | "
    "Synthetic traffic data | Rule-based adaptive control"
)

# ---------------- SESSION STATE ----------------

if "sim" not in st.session_state:
    st.session_state.sim = Simulation(
        seed=42,
        demand=1.0,
        mode="Adaptive"
    )

if "running" not in st.session_state:
    st.session_state.running = True

if "speed" not in st.session_state:
    st.session_state.speed = 1

if "comparison" not in st.session_state:
    st.session_state.comparison = None

# ---------------- SIDEBAR ----------------

st.sidebar.header("⚙️ Simulation Controls")

strategy = st.sidebar.selectbox(
    "Traffic Signal Strategy",
    ["Adaptive", "Fixed-time"],
    index=0
)

demand = st.sidebar.slider(
    "Traffic Demand",
    min_value=0.4,
    max_value=2.5,
    value=1.0,
    step=0.1
)

speed = st.sidebar.slider(
    "Simulation Speed",
    min_value=1,
    max_value=5,
    value=1
)

seed = st.sidebar.number_input(
    "Random Seed",
    min_value=1,
    max_value=99999,
    value=42
)

st.sidebar.divider()

if st.sidebar.button("▶️ Start Simulation", use_container_width=True):
    st.session_state.running = True

if st.sidebar.button("⏸️ Pause Simulation", use_container_width=True):
    st.session_state.running = False

if st.sidebar.button("🔄 Reset Simulation", use_container_width=True):
    st.session_state.sim = Simulation(
        seed=int(seed),
        demand=demand,
        mode=strategy
    )
    st.session_state.comparison = None
    st.session_state.running = True

sim = st.session_state.sim
sim.mode = strategy
sim.demand = demand
st.session_state.speed = speed

# ---------------- INTERSECTION VISUAL ----------------

def intersection_figure(sim):
    fig = go.Figure()

    # Road surfaces
    fig.add_shape(
        type="rect",
        x0=-1.2, x1=1.2,
        y0=-6, y1=6,
        fillcolor="#343b46",
        line=dict(width=0)
    )

    fig.add_shape(
        type="rect",
        x0=-6, x1=6,
        y0=-1.2, y1=1.2,
        fillcolor="#343b46",
        line=dict(width=0)
    )

    # Lane markings
    for x in [-0.6, 0.6]:
        fig.add_shape(
            type="line",
            x0=x, x1=x,
            y0=-1.2, y1=1.2,
            line=dict(color="white", width=1, dash="dash")
        )

    for y in [-0.6, 0.6]:
        fig.add_shape(
            type="line",
            x0=-1.2, x1=1.2,
            y0=y, y1=y,
            line=dict(color="white", width=1, dash="dash")
        )

    # Traffic lights
    signals = [
        ("N", -1.65, 1.65),
        ("S", 1.65, -1.65),
        ("E", 1.65, 1.65),
        ("W", -1.65, -1.65),
    ]

    for lane, x, y in signals:
        green = AXIS[lane] == sim.phase
        color = "#00e676" if green else "#ff3d3d"

        fig.add_trace(go.Scatter(
            x=[x],
            y=[y],
            mode="markers+text",
            marker=dict(
                size=20,
                color=color,
                line=dict(color="white", width=2)
            ),
            text=[lane],
            textposition="top center",
            textfont=dict(color="white", size=12),
            showlegend=False,
            hovertemplate=f"{lane} signal<extra></extra>"
        ))

    # Queued vehicles
    car_x = []
    car_y = []
    car_colors = []
    car_labels = []

    for lane in DIRECTIONS:
        for i, vehicle in enumerate(sim.queues[lane]):
            if lane == "N":
                x, y = -0.55, 2.1 + i * 0.58
            elif lane == "S":
                x, y = 0.55, -2.1 - i * 0.58
            elif lane == "E":
                x, y = 2.1 + i * 0.58, 0.55
            else:
                x, y = -2.1 - i * 0.58, -0.55

            car_x.append(x)
            car_y.append(y)
            car_colors.append(
                f"rgb({vehicle.color[0]},{vehicle.color[1]},{vehicle.color[2]})"
            )
            car_labels.append(f"{lane} queue")

    # Moving vehicles
    for vehicle in sim.moving:
        p = min(vehicle.progress, 1.0)

        if vehicle.lane == "N":
            x, y = -0.55, 1.0 - p * 2
        elif vehicle.lane == "S":
            x, y = 0.55, -1.0 + p * 2
        elif vehicle.lane == "E":
            x, y = 1.0 - p * 2, 0.55
        else:
            x, y = -1.0 + p * 2, -0.55

        car_x.append(x)
        car_y.append(y)
        car_colors.append(
            f"rgb({vehicle.color[0]},{vehicle.color[1]},{vehicle.color[2]})"
        )
        car_labels.append(f"{vehicle.lane} moving")

    if car_x:
        fig.add_trace(go.Scatter(
            x=car_x,
            y=car_y,
            mode="markers",
            marker=dict(
                size=13,
                color=car_colors,
                symbol="square",
                line=dict(color="white", width=1)
            ),
            text=car_labels,
            hoverinfo="text",
            showlegend=False
        ))

    fig.add_annotation(
        x=0, y=0,
        text="INTERSECTION",
        showarrow=False,
        font=dict(color="white", size=11)
    )

    fig.update_layout(
        height=570,
        margin=dict(l=5, r=5, t=5, b=5),
        paper_bgcolor="#151922",
        plot_bgcolor="#151922",
        xaxis=dict(
            range=[-6, 6],
            visible=False,
            fixedrange=True
        ),
        yaxis=dict(
            range=[-6, 6],
            visible=False,
            fixedrange=True,
            scaleanchor="x",
            scaleratio=1
        ),
        showlegend=False,
        uirevision="traffic-intersection"
    )

    return fig


# ---------------- LIVE SIMULATION ----------------

@st.fragment(run_every=0.5)
def live_dashboard():
    sim = st.session_state.sim

    if st.session_state.running:
        for _ in range(st.session_state.speed * 5):
            sim.step(0.1)

    # Performance metrics
    c1, c2, c3, c4 = st.columns(4)

    c1.metric("🚗 Vehicles Arrived", sim.spawned)
    c2.metric("✅ Vehicles Passed", sim.completed)
    c3.metric("🚦 Waiting Vehicles", sim.total_queue)
    c4.metric("⏱️ Simulation Time", f"{sim.time:.1f}s")

    left, right = st.columns([2, 1])

    with left:
        st.subheader("Live Traffic Intersection")
        st.plotly_chart(
            intersection_figure(sim),
            use_container_width=True,
            config={"displayModeBar": False}
        )

    with right:
        st.subheader("Signal Information")

        st.markdown(
            f"### Current Green Signal: `{sim.phase}`"
        )

        st.markdown(
            f"**Strategy:** {sim.mode}"
        )

        st.markdown(
            f"**Signal Duration:** {sim.phase_elapsed:.1f}s"
        )

        st.markdown("### Vehicle Queues")

        for lane in DIRECTIONS:
            st.write(f"**{lane} Direction:** {len(sim.queues[lane])} vehicles")
            st.progress(
                min(len(sim.queues[lane]) / 20, 1.0)
            )

        st.divider()

        st.metric(
            "Average Waiting Time",
            f"{sim.avg_wait:.2f}s"
        )

        st.metric(
            "Maximum Waiting Time",
            f"{sim.max_wait:.2f}s"
        )

    # Queue history chart
    if sim.queue_samples:
        st.subheader("📊 Live Queue History")

        history = pd.DataFrame(sim.queue_samples)

        chart = go.Figure()

        for lane in DIRECTIONS:
            chart.add_trace(go.Scatter(
                x=history["time"],
                y=history[lane],
                mode="lines",
                name=f"{lane} Queue"
            ))

        chart.update_layout(
            height=300,
            xaxis_title="Simulation Time (seconds)",
            yaxis_title="Vehicles Waiting",
            template="plotly_dark",
            margin=dict(l=10, r=10, t=20, b=10)
        )

        st.plotly_chart(
            chart,
            use_container_width=True,
            key="queue_history"
        )


live_dashboard()

# ---------------- STRATEGY COMPARISON ----------------

st.divider()
st.header("📈 Traffic Strategy Comparison")

st.write(
    "Compare Fixed-time and Adaptive signal strategies "
    "using the same random seed and traffic demand."
)

if st.button("🔍 Run Strategy Comparison"):
    with st.spinner("Running traffic simulations..."):
        st.session_state.comparison = compare(
            seed=int(seed),
            demand=demand,
            horizon=240
        )

if st.session_state.comparison:
    results = st.session_state.comparison

    comparison_df = pd.DataFrame([
        {
            "Strategy": name,
            "Vehicles Passed": data["completed"],
            "Average Waiting Time (s)": round(
                data["average_wait"], 2
            ),
            "Maximum Waiting Time (s)": round(
                data["max_wait"], 2
            ),
            "Remaining Queue": data["remaining_queue"]
        }
        for name, data in results.items()
    ])

    st.dataframe(
        comparison_df,
        use_container_width=True,
        hide_index=True
    )

    chart = go.Figure()

    for metric in [
        "Vehicles Passed",
        "Remaining Queue"
    ]:
        chart.add_trace(go.Bar(
            x=comparison_df["Strategy"],
            y=comparison_df[metric],
            name=metric
        ))

    chart.update_layout(
        barmode="group",
        template="plotly_dark",
        height=350
    )

    st.plotly_chart(
        chart,
        use_container_width=True
    )

# ---------------- CSV DOWNLOAD ----------------

st.divider()
st.header("📥 Export Simulation Data")

csv_data = pd.DataFrame(sim.departures)

if not csv_data.empty:
    csv_data = csv_data.rename(columns={
        "time": "Time",
        "lane": "Direction",
        "wait": "Waiting Time"
    })

    st.download_button(
        "Download Traffic Results (CSV)",
        data=csv_data.to_csv(index=False),
        file_name="smartcity_traffic_results.csv",
        mime="text/csv"
    )
else:
    st.info("Traffic results will be available after vehicles pass.")

st.caption(
    "SmartCity AI Traffic Simulator | "
    "All traffic data is synthetic. Adaptive control is rule-based; "
    "no machine-learning model is trained."
)

