import io
import time
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import requests
import streamlit as st
from PIL import Image, ImageDraw, ImageFont
from streamlit_agraph import Config, Edge, Node, agraph

from app.components.auth_ui import render_auth_portal
from utils.config_loader import load_config, save_config

API_URL = "http://127.0.0.1:8000/api/v1"

st.set_page_config(
    page_title="AtlasMind AI",
    page_icon="🌌",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom CSS for Premium Cyber-Glass UI
st.markdown(
    """
<style>
    @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;700&display=swap');

    html, body, [class*="css"] {
        font-family: 'Outfit', sans-serif;
        background-color: #0e1117;
    }

    .premium-header {
        background: linear-gradient(135deg, #00f2fe 0%, #4facfe 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-weight: 800;
        font-size: 3.2rem;
        margin-bottom: 0px;
        letter-spacing: -1px;
    }

    .sub-header {
        color: #a0aec0;
        font-size: 1.15rem;
        font-weight: 300;
        margin-bottom: 2rem;
    }

    .glass-card {
        background: rgba(17, 25, 40, 0.75);
        backdrop-filter: blur(16px) saturate(180%);
        -webkit-backdrop-filter: blur(16px) saturate(180%);
        border: 1px solid rgba(255, 255, 255, 0.125);
        border-radius: 16px;
        padding: 24px;
        margin-bottom: 24px;
        box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.3);
        transition: transform 0.3s ease, box-shadow 0.3s ease;
    }

    .glass-card:hover {
        transform: translateY(-4px);
        box-shadow: 0 15px 45px rgba(0, 242, 254, 0.15);
        border: 1px solid rgba(0, 242, 254, 0.3);
    }

    div[data-testid="metric-container"] {
        background: rgba(255, 255, 255, 0.03);
        border: 1px solid rgba(255, 255, 255, 0.06);
        padding: 18px;
        border-radius: 12px;
        box-shadow: inset 0 0 20px rgba(0, 0, 0, 0.2);
    }

    div[data-testid="stMetricValue"] {
        font-weight: 700 !important;
        background: linear-gradient(90deg, #00f2fe 0%, #4facfe 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }

    .stButton>button {
        background: linear-gradient(135deg, #00f2fe 0%, #4facfe 100%);
        color: white;
        border: none;
        border-radius: 8px;
        padding: 10px 24px;
        font-weight: 600;
        letter-spacing: 0.5px;
        transition: all 0.3s ease;
        text-transform: uppercase;
        font-size: 0.85rem;
    }

    .stButton>button:hover {
        transform: translateY(-2px);
        box-shadow: 0 10px 20px rgba(0, 242, 254, 0.35);
    }

    .stChatMessage {
        background-color: rgba(17, 25, 40, 0.5) !important;
        border-radius: 15px !important;
        border: 1px solid rgba(255, 255, 255, 0.05) !important;
        padding: 1rem !important;
        margin-bottom: 1rem !important;
    }
</style>
""",
    unsafe_allow_html=True,
)


def _auth_headers() -> dict:
    token = st.session_state.get("token")
    return {"Authorization": f"Bearer {token}"} if token else {}


def _fetch_system_status() -> dict:
    try:
        resp = requests.get(f"{API_URL}/system/status", timeout=5)
        if resp.status_code == 200:
            return resp.json()
    except Exception:
        pass
    return {}


def _fetch_current_user() -> dict:
    try:
        resp = requests.get(f"{API_URL}/auth/me", headers=_auth_headers(), timeout=5)
        if resp.status_code == 200:
            return resp.json()
    except Exception:
        pass
    return {}


def main():
    if "token" not in st.session_state:
        st.session_state.token = None

    if not st.session_state.token:
        render_auth_portal(API_URL)
    else:
        main_application()


def main_application():
    sys_status = _fetch_system_status()
    user_info = _fetch_current_user()

    with st.sidebar:
        st.markdown("<h1 style='text-align: center; font-weight: 800;'>🌌 AtlasMind AI</h1>", unsafe_allow_html=True)
        st.markdown("<p style='text-align: center; color: gray;'>Multimodal Cognitive Platform</p>", unsafe_allow_html=True)
        if user_info.get("username"):
            st.caption(f"Signed in as **{user_info['username']}** ({user_info.get('role', 'User')})")
        st.divider()

        pages = {
            "🏠 Dashboard": dashboard_overview,
            "👁️ Vision Engine": vision_intelligence,
            "💬 Language Engine": language_intelligence,
            "🎙️ Speech Engine": speech_intelligence,
            "🕸️ Knowledge Graph": knowledge_graph,
            "📈 Predictive AI": predictions,
            "🧠 Decision & Agents": decision_intelligence,
            "🔑 API Keys": api_keys_settings,
        }

        selection = st.radio("Navigation", list(pages.keys()), label_visibility="collapsed")

        st.divider()
        online = sys_status.get("status") == "online"
        st.caption(f"Backend Status: {'🟢 Online' if online else '🔴 Offline'}")
        if sys_status.get("database_mode"):
            st.caption(f"Database: {sys_status['database_mode']}")
        st.caption("v1.0.0 Enterprise Edition")
        if st.button("Disconnect (Log out)"):
            st.session_state.token = None
            st.rerun()

    pages[selection]()


def dashboard_overview():
    st.markdown("<h1 class='premium-header'>Command Center</h1>", unsafe_allow_html=True)
    st.markdown("<p class='sub-header'>Live operational overview of your cognitive architecture.</p>", unsafe_allow_html=True)

    sys_status = _fetch_system_status()
    engines = sys_status.get("engines", [])

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric(label="Active AI Engines", value=len(engines) if engines else 7, delta="Online" if sys_status else "Offline")
    with col2:
        st.metric(label="Vector Memory Nodes", value=f"{sys_status.get('vector_nodes', 0)}", delta=f"{sys_status.get('qdrant_collections', 0)} collections")
    with col3:
        st.metric(label="Database Mode", value=sys_status.get("database_mode", "Checking..."))
    with col4:
        st.metric(label="Groq LPU Inference", value="Ready" if sys_status.get("groq_configured") else "Key Missing")

    st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
    st.subheader("Registered Cognitive Modules")
    if engines:
        cols = st.columns(2)
        for idx, eng in enumerate(engines):
            cols[idx % 2].success(f"✅ {eng}")
    else:
        st.warning("Backend API is currently unreachable. Start `uvicorn app.main:app --host 127.0.0.1 --port 8000` to view live status.")
    st.markdown("</div>", unsafe_allow_html=True)


def vision_intelligence():
    st.markdown("<h1 class='premium-header'>Vision Intelligence</h1>", unsafe_allow_html=True)
    st.markdown("<p class='sub-header'>Powered by YOLOv8 Spatial Reasoning & Object Counting.</p>", unsafe_allow_html=True)

    st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
    tab1, tab2, tab3 = st.tabs(["🖼️ Upload Image", "📷 Live Camera", "🎥 Analyze Video"])

    with tab1:
        st.subheader("Neural Image Analysis")
        uploaded_file = st.file_uploader("Upload Image for Object Detection", type=["jpg", "png", "jpeg"])
        if uploaded_file is not None:
            st.image(uploaded_file, caption="Input Image", use_container_width=True)
            if st.button("Run Spatial Detection (Image)"):
                _process_image_detection(uploaded_file)

    with tab2:
        st.subheader("Live Real-time Capture")
        camera_photo = st.camera_input("Take a photo of your environment")
        if camera_photo is not None and st.button("Analyze Live Feed"):
            _process_image_detection(camera_photo)

    with tab3:
        st.subheader("Video Scene Report")
        uploaded_video = st.file_uploader("Upload Video for Scene Analytics", type=["mp4", "mov", "avi"])
        if uploaded_video is not None and st.button("Process Video Analytics"):
            with st.spinner("Extracting frames and running Neural Network..."):
                try:
                    files = {"file": (uploaded_video.name, uploaded_video.getvalue(), uploaded_video.type)}
                    response = requests.post(f"{API_URL}/vision/analyze_video", files=files, headers=_auth_headers())
                    if response.status_code == 200:
                        data = response.json()
                        st.success(f"Video Analysis Complete! {data['total_detections']} objects detected across frames.")
                        cols = st.columns(3)
                        for idx, (obj_name, count) in enumerate(data.get("summary", {}).items()):
                            cols[idx % 3].metric(label=f"Detected {obj_name.capitalize()}s", value=count)
                    else:
                        st.error(f"Engine Error: {response.text}")
                except Exception as e:
                    st.error(f"Neural Link Failed: {e}")
    st.markdown("</div>", unsafe_allow_html=True)


def _process_image_detection(file_buffer):
    with st.spinner("Engaging vision neural networks..."):
        files = {"file": (file_buffer.name, file_buffer.getvalue(), file_buffer.type)}
        try:
            response = requests.post(f"{API_URL}/vision/detect", files=files, headers=_auth_headers())
            if response.status_code == 200:
                st.success("Analysis Complete")
                data = response.json()
                img = Image.open(io.BytesIO(file_buffer.getvalue()))
                draw = ImageDraw.Draw(img)
                object_counts = {}

                for obj in data.get("objects", []):
                    bbox = obj["bbox"]
                    name = obj["name"]
                    confidence = obj["confidence"]
                    label = f"{name} ({confidence:.2f})"
                    object_counts[name] = object_counts.get(name, 0) + 1
                    draw.rectangle(bbox, outline="#FF4B4B", width=4)
                    try:
                        font = ImageFont.truetype("arial.ttf", 16)
                    except IOError:
                        font = ImageFont.load_default()
                    left, top, _, _ = bbox
                    draw.text((left, max(0, top - 20)), label, fill="#FF4B4B", font=font)

                st.image(img, caption="Object Detection Results", use_container_width=True)
                if object_counts:
                    st.subheader("Scene Breakdown")
                    cols = st.columns(min(4, len(object_counts)))
                    for idx, (name, count) in enumerate(object_counts.items()):
                        cols[idx % 4].metric(label=name.capitalize(), value=count)
                else:
                    st.info("No recognizable objects detected in this frame.")
            else:
                st.error(f"Engine Error: {response.status_code}")
        except Exception as e:
            st.error(f"Neural Link Failed: {e}")


def language_intelligence():
    st.markdown("<h1 class='premium-header'>Language Intelligence</h1>", unsafe_allow_html=True)
    st.markdown("<p class='sub-header'>Powered by Groq LPUs & Qdrant Vector Memory.</p>", unsafe_allow_html=True)

    st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
    st.subheader("1. Feed AI Memory (Upload Documents)")
    uploaded_file = st.file_uploader("Upload a PDF or Text Document", type=["txt", "pdf"])

    if st.button("Index Document to Memory"):
        if uploaded_file is not None:
            with st.spinner("Processing & Vectorizing Document..."):
                try:
                    files = {"file": (uploaded_file.name, uploaded_file.getvalue(), uploaded_file.type)}
                    response = requests.post(f"{API_URL}/language/upload_document", files=files, headers=_auth_headers())
                    if response.status_code == 200:
                        st.success(response.json().get("message"))
                    else:
                        st.error(f"Engine Error: {response.text}")
                except Exception as e:
                    st.error(f"Neural Link Failed: {e}")
        else:
            st.warning("Please upload a document first.")

    with st.expander("Quick Text Summarizer"):
        raw_text = st.text_area("Paste text to summarize:", height=100)
        if st.button("Summarize Text"):
            if raw_text.strip():
                try:
                    resp = requests.post(f"{API_URL}/language/summarize", json={"text": raw_text}, headers=_auth_headers())
                    if resp.status_code == 200:
                        res = resp.json()
                        st.info(f"Engine: {res.get('engine', 'LLM')}")
                        st.write(res.get("summary"))
                    else:
                        st.error(resp.text)
                except Exception as e:
                    st.error(f"Neural Link Failed: {e}")
    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
    st.subheader("2. Ask the AI (Conversational RAG)")

    if "messages" not in st.session_state:
        st.session_state.messages = []

    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    if prompt := st.chat_input("Ask a question about your documents..."):
        st.chat_message("user").markdown(prompt)
        st.session_state.messages.append({"role": "user", "content": prompt})

        with st.chat_message("assistant"):
            with st.spinner("Searching Memory & Generating Answer..."):
                try:
                    response = requests.post(f"{API_URL}/language/chat", json={"query": prompt}, headers=_auth_headers())
                    if response.status_code == 200:
                        data = response.json()
                        st.markdown(data.get("answer"))
                        with st.expander("View Memory Context Retrieved"):
                            st.write(data.get("context"))
                        st.session_state.messages.append({"role": "assistant", "content": data.get("answer")})
                    else:
                        st.error(f"Engine Error: {response.text}")
                except Exception as e:
                    st.error(f"Neural Link Failed: {e}")
    st.markdown("</div>", unsafe_allow_html=True)


def speech_intelligence():
    st.markdown("<h1 class='premium-header'>Speech Intelligence</h1>", unsafe_allow_html=True)
    st.markdown("<p class='sub-header'>Powered by Groq Cloud (Whisper v3 + Llama 3 Translation).</p>", unsafe_allow_html=True)

    st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
    uploaded_file = st.file_uploader("Upload Audio Stream", type=["wav", "mp3", "m4a"])

    if uploaded_file is not None:
        st.audio(uploaded_file)
        if st.button("Extract Transcript (Instant)"):
            with st.spinner("Connecting to Groq LPU cluster..."):
                files = {"file": (uploaded_file.name, uploaded_file.getvalue(), uploaded_file.type)}
                try:
                    start_time = time.time()
                    response = requests.post(f"{API_URL}/speech/transcribe", files=files, headers=_auth_headers())
                    elapsed = time.time() - start_time

                    if response.status_code == 200:
                        data = response.json()
                        if data.get("status") == "success":
                            st.success(f"Instant Decoding Complete! (Processed in {elapsed:.2f}s)")
                            st.code(data.get("transcription"), language="text")
                        else:
                            st.error(f"Processing Error: {data.get('error')}")
                    else:
                        st.error(f"Engine Error: {response.status_code}")
                except Exception as e:
                    st.error(f"Neural Link Failed: {e}")
    st.markdown("</div>", unsafe_allow_html=True)


def knowledge_graph():
    st.markdown("<h1 class='premium-header'>Knowledge Graph</h1>", unsafe_allow_html=True)
    st.markdown("<p class='sub-header'>Interactive Entity Extraction & Dependency Relationship Mapping.</p>", unsafe_allow_html=True)

    st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
    text_input = st.text_area(
        "Input text to extract structured entities & relations:",
        height=120,
        value="Apple was founded by Steve Jobs in Cupertino, California. Google acquired DeepMind in London.",
    )

    if st.button("Generate Interactive Graph", use_container_width=True):
        if text_input.strip():
            with st.spinner("Parsing syntax trees & mapping relationships..."):
                try:
                    response = requests.post(f"{API_URL}/knowledge/extract", json={"text": text_input}, headers=_auth_headers())
                    if response.status_code == 200:
                        data = response.json()
                        entities = data.get("entities", [])
                        relations = data.get("relations", [])
                        st.success(f"Extracted {len(entities)} entities and {len(relations)} relationships!")

                        label_colors = {
                            "PERSON": "#00f2fe",
                            "ORG": "#4facfe",
                            "GPE": "#38ef7d",
                            "LOC": "#38ef7d",
                            "DATE": "#f6d365",
                        }
                        nodes = [
                            Node(
                                id=ent["text"],
                                label=f"{ent['text']} ({ent['label']})",
                                size=420,
                                color=label_colors.get(ent["label"], "#a18cd1"),
                            )
                            for ent in entities
                        ]
                        edges = [
                            Edge(source=rel["source"], target=rel["target"], label=rel["relation"], type="CURVE_SMOOTH")
                            for rel in relations
                        ]

                        # Connect isolated entities to a Context hub if no pairwise relations exist
                        connected_ids = {r["source"] for r in relations} | {r["target"] for r in relations}
                        isolated = [ent["text"] for ent in entities if ent["text"] not in connected_ids]
                        if isolated:
                            nodes.insert(0, Node(id="Context", label="Document Context", size=520, color="#764ba2"))
                            for ent_name in isolated:
                                edges.append(Edge(source="Context", target=ent_name, label="mentions", type="CURVE_SMOOTH"))

                        if nodes:
                            config = Config(width=850, height=500, directed=True, physics=True, hierarchical=False)
                            agraph(nodes=nodes, edges=edges, config=config)
                        else:
                            st.warning("No named entities found in the provided text.")
                    else:
                        st.error(f"Engine Error: {response.text}")
                except Exception as e:
                    st.error(f"Neural Link Failed: {e}")
        else:
            st.warning("Please enter some text.")
    st.markdown("</div>", unsafe_allow_html=True)


def predictions():
    st.markdown("<h1 class='premium-header'>Predictive Intelligence</h1>", unsafe_allow_html=True)
    st.markdown("<p class='sub-header'>Real Prophet Time-Series Forecasting & Isolation Forest Anomaly Detection.</p>", unsafe_allow_html=True)

    st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
    col1, col2 = st.columns([1, 3])

    with col1:
        st.write("### Data & Parameters")
        data_source = st.radio("Input Source", ["Sample Operational Series", "Upload CSV (ds, y)"])
        uploaded_csv = None
        if data_source == "Upload CSV (ds, y)":
            uploaded_csv = st.file_uploader("Upload CSV with 'ds' (date) & 'y' (numeric)", type=["csv"])
        forecast_days = st.slider("Forecast Horizon (Days)", 7, 180, 30)
        run_btn = st.button("Run Real Forecast & Anomaly Scan", use_container_width=True)

    with col2:
        if run_btn:
            if uploaded_csv is not None:
                df_in = pd.read_csv(uploaded_csv)
            else:
                rng = np.random.default_rng(42)
                dates = pd.date_range(end=pd.Timestamp.today().normalize(), periods=90, freq="D")
                trend = np.linspace(100, 145, 90) + np.sin(np.linspace(0, 12, 90)) * 8 + rng.normal(0, 2.5, 90)
                trend[25] += 35  # injected anomaly spike
                trend[68] -= 30  # injected anomaly drop
                df_in = pd.DataFrame({"ds": dates.strftime("%Y-%m-%d"), "y": np.round(trend, 2)})

            if "ds" not in df_in.columns or "y" not in df_in.columns:
                st.error("CSV must contain 'ds' and 'y' columns.")
            else:
                with st.spinner("Running Prophet forecaster & Isolation Forest backend..."):
                    try:
                        payload = {
                            "time_series_data": df_in[["ds", "y"]].to_dict(orient="records"),
                            "periods": forecast_days,
                        }
                        f_resp = requests.post(f"{API_URL}/prediction/forecast", json=payload, headers=_auth_headers(), timeout=60)
                        a_resp = requests.post(
                            f"{API_URL}/prediction/anomalies",
                            json={"data": df_in["y"].astype(float).tolist()},
                            headers=_auth_headers(),
                            timeout=30,
                        )

                        if f_resp.status_code == 200 and a_resp.status_code == 200:
                            f_data = f_resp.json()
                            a_data = a_resp.json()
                            if f_data.get("status") != "success":
                                st.error(f_data.get("error", "Forecasting failed."))
                            else:
                                fc_df = pd.DataFrame(f_data["forecast"])
                                anomalies = a_data.get("anomalies", [])

                                fig = go.Figure()
                                fig.add_trace(
                                    go.Scatter(x=df_in["ds"], y=df_in["y"], mode="lines+markers", name="Historical", line=dict(color="#4facfe", width=2.5))
                                )
                                fig.add_trace(
                                    go.Scatter(x=fc_df["ds"], y=fc_df["yhat"], mode="lines", name="Forecast", line=dict(color="#00f2fe", width=3, dash="dash"))
                                )
                                fig.add_trace(
                                    go.Scatter(
                                        x=list(fc_df["ds"]) + list(fc_df["ds"][::-1]),
                                        y=list(fc_df["yhat_upper"]) + list(fc_df["yhat_lower"][::-1]),
                                        fill="toself",
                                        fillcolor="rgba(0, 242, 254, 0.12)",
                                        line=dict(color="rgba(255,255,255,0)"),
                                        name="Confidence Band",
                                    )
                                )
                                if anomalies:
                                    anom_x = [df_in["ds"].iloc[a["index"]] for a in anomalies]
                                    anom_y = [a["value"] for a in anomalies]
                                    fig.add_trace(
                                        go.Scatter(
                                            x=anom_x,
                                            y=anom_y,
                                            mode="markers",
                                            name="Detected Anomalies",
                                            marker=dict(color="#ff0844", size=11, symbol="x"),
                                        )
                                    )

                                fig.update_layout(
                                    plot_bgcolor="rgba(0,0,0,0)",
                                    paper_bgcolor="rgba(0,0,0,0)",
                                    font=dict(color="#a0aec0"),
                                    xaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,0.05)"),
                                    yaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,0.05)"),
                                )
                                st.plotly_chart(fig, use_container_width=True)
                                st.success(
                                    f"Forecast complete via `{f_data.get('engine')}` | Detected {len(anomalies)} statistical anomalies."
                                )
                        else:
                            st.error(f"Backend error: {f_resp.text}")
                    except Exception as e:
                        st.error(f"Neural Link Failed: {e}")
        else:
            st.info("Configure your data source and click 'Run Real Forecast & Anomaly Scan'.")
    st.markdown("</div>", unsafe_allow_html=True)


def decision_intelligence():
    st.markdown("<h1 class='premium-header'>Decision & Multi-Agent AI</h1>", unsafe_allow_html=True)
    st.markdown("<p class='sub-header'>Policy Optimization & Multi-Agent Cognitive Orchestration.</p>", unsafe_allow_html=True)

    st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
    st.subheader("1. Operational State Policy Advisor")
    c1, c2, c3, c4 = st.columns(4)
    cpu = c1.slider("CPU Load (%)", 0, 100, 82)
    memory = c2.slider("Memory Usage (%)", 0, 100, 76)
    latency = c3.slider("Latency (ms)", 5, 500, 45)
    err_rate = c4.slider("Error Rate (%)", 0.0, 10.0, 0.8, step=0.1)

    if st.button("Generate Strategic Action"):
        sample_state = {"cpu": cpu, "memory": memory, "latency_ms": latency, "error_rate": err_rate}
        with st.spinner("Evaluating operational stress & computing policy..."):
            try:
                response = requests.post(f"{API_URL}/decision/recommend", json={"state": sample_state}, headers=_auth_headers())
                if response.status_code == 200:
                    res = response.json()
                    st.success(f"Priority: {res.get('priority')} | Recommended Action: {res.get('recommended_action')}")
                    m1, m2 = st.columns(2)
                    m1.metric("Operational Stress Index", f"{res.get('stress_score')}/100")
                    m2.metric("Policy Confidence", f"{int(res.get('confidence', 0) * 100)}%")
                    st.write("**Rationale:**", res.get("rationale"))
                    for step in res.get("action_steps", []):
                        st.write(f"- {step}")
                else:
                    st.error(f"Engine Error: {response.text}")
            except Exception as e:
                st.error(f"Neural Link Failed: {e}")
    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
    st.subheader("2. Multi-Agent Coordinator (Memory + Knowledge + Reasoning + Decision)")
    goal = st.text_area(
        "Enter a complex operational or research goal for the Coordinator Agent:",
        value="Analyze why server latency spiked after deploying our new Qdrant RAG module in Mumbai and recommend an action.",
        height=90,
    )
    if st.button("Orchestrate Multi-Agent Pipeline"):
        if goal.strip():
            with st.spinner("Coordinator invoking Memory, Knowledge Graph, Reasoning & Decision agents..."):
                try:
                    resp = requests.post(
                        f"{API_URL}/agents/orchestrate",
                        json={
                            "prompt": goal,
                            "state": {"cpu": cpu, "memory": memory, "latency_ms": latency, "error_rate": err_rate},
                        },
                        headers=_auth_headers(),
                    )
                    if resp.status_code == 200:
                        data = resp.json()
                        st.success(f"Pipeline complete! Memory hits: {data.get('memory_hits')} | Entities found: {len(data.get('entities', []))}")
                        st.write("**Reasoning Chain:**")
                        st.markdown(data.get("reasoning", {}).get("path", ""))
                        st.write("**Strategic Decision:**", data.get("decision", {}).get("recommended_action"))
                    else:
                        st.error(f"Engine Error: {resp.text}")
                except Exception as e:
                    st.error(f"Neural Link Failed: {e}")
    st.markdown("</div>", unsafe_allow_html=True)


def api_keys_settings():
    st.markdown("<h1 class='premium-header'>API Key Management</h1>", unsafe_allow_html=True)
    st.markdown("<p class='sub-header'>Securely configure your cloud provider keys for instant processing.</p>", unsafe_allow_html=True)

    st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
    st.subheader("Groq Cloud (LPU Inference)")
    st.markdown("Required for instant processing in the **Speech Engine**, **Language Engine**, **Reasoning**, and **Decision**.")

    config = load_config()
    new_groq_key = st.text_input("Groq API Key", type="password", value=config.get("GROQ_API_KEY", ""), help="Starts with gsk_...")

    st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
    st.subheader("Database (PostgreSQL)")
    st.markdown("Leave empty to use local SQLite (`atlasmind.db`).")
    new_pg_url = st.text_input("PostgreSQL Connection URL", type="password", value=config.get("POSTGRES_URL", ""), help="postgres://user:pass@host:5432/db")
    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
    st.subheader("Email (SMTP Server)")
    st.markdown("Required to send real password reset emails.")
    new_smtp_host = st.text_input("SMTP Host", value=config.get("SMTP_HOST", ""), help="smtp.gmail.com")
    new_smtp_port = st.text_input("SMTP Port", value=str(config.get("SMTP_PORT", "587")))
    new_smtp_user = st.text_input("SMTP Username (Email)", value=config.get("SMTP_USER", ""))
    new_smtp_pass = st.text_input("SMTP App Password", type="password", value=config.get("SMTP_PASS", ""))
    st.markdown("</div>", unsafe_allow_html=True)

    if st.button("Save Keys", use_container_width=True):
        config["GROQ_API_KEY"] = new_groq_key
        config["POSTGRES_URL"] = new_pg_url
        config["SMTP_HOST"] = new_smtp_host
        config["SMTP_PORT"] = new_smtp_port
        config["SMTP_USER"] = new_smtp_user
        config["SMTP_PASS"] = new_smtp_pass
        save_config(config)
        st.success("API Keys saved successfully! The backend will use these keys automatically.")

    st.markdown("</div>", unsafe_allow_html=True)


if __name__ == "__main__":
    main()
