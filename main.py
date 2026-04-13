import streamlit as st
import asyncio
import os
import tempfile
from google.genai.types import MediaResolution, VideoMetadata
from src.main import run, list_results, get_result
from src.schemas import DEFAULT_FIELD_LABELS
from datetime import datetime

def get_time_ago(date_str: str | None) -> str:
    if not date_str:
        return ""
    try:
        dt = datetime.strptime(date_str, "%Y-%m-%d %H:%M:%S")
        diff = datetime.now() - dt
        seconds = diff.total_seconds()
        if seconds < 60:
            return "just now"
        elif seconds < 3600:
            mins = int(seconds / 60)
            return f"{mins} min{'s' if mins != 1 else ''} ago"
        elif seconds < 86400:
            hours = int(seconds / 3600)
            return f"{hours} hr{'s' if hours != 1 else ''} ago"
        else:
            days = int(seconds / 86400)
            return f"{days} day{'s' if days != 1 else ''} ago"
    except Exception:
        return ""

st.set_page_config(layout="wide", page_title="Incident Logs Extractor")

# Custom CSS for styling cards, badges, and layout
st.markdown("""
<style>
    .severity-high { background-color: rgba(255, 75, 75, 0.2); color: #ff4b4b; padding: 4px 10px; border-radius: 12px; font-weight: bold; font-size: 0.85em; }
    .severity-medium { background-color: rgba(255, 164, 33, 0.2); color: #ffa421; padding: 4px 10px; border-radius: 12px; font-weight: bold; font-size: 0.85em; }
    .severity-low { background-color: rgba(9, 171, 59, 0.2); color: #09ab3b; padding: 4px 10px; border-radius: 12px; font-weight: bold; font-size: 0.85em; }
    .stContainer { box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06); }
</style>
""", unsafe_allow_html=True)

st.title("Video Incident Logs Analysis")

UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs("results", exist_ok=True)

if "start_time" not in st.session_state:
    st.session_state.start_time = 0
if "autoplay" not in st.session_state:
    st.session_state.autoplay = False

# --- Async helper ---
def _safe_run_async(coro):
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            import nest_asyncio
            nest_asyncio.apply()
        return loop.run_until_complete(coro)
    except Exception:
        return asyncio.run(coro)


def analyze_video(source: str, model: str, media_res_enum, metadata_obj, field_labels: dict):
    """Run the backend analysis pipeline on a YouTube URL or local file path."""
    with st.spinner("Analyzing video..."):
        try:
            result = _safe_run_async(run(source, model=model, media_resolution=media_res_enum, video_metadata=metadata_obj, field_labels=field_labels))
            st.session_state.current_result_id = result.id
            st.session_state.start_time = 0
            st.session_state.autoplay = False
            st.success("Analysis complete!")
        except Exception as e:
            st.error(f"Error during analysis: {e}")


# ────────────────────────────────────────────
#  Sidebar
# ────────────────────────────────────────────
st.sidebar.header("Input")
input_method = st.sidebar.radio("Choose input method", ["YouTube URL", "Upload Video File"])

if input_method == "YouTube URL":
    input_source = st.sidebar.text_input(
        "YouTube Video URL",
        value="https://www.youtube.com/watch?v=n-dAVgIpJHo",
        placeholder="https://www.youtube.com/watch?v=...",
    )
else:
    input_source = st.sidebar.file_uploader(
        "Upload a video file",
        type=["mp4", "mpeg", "mov", "avi", "webm", "wmv", "mkv"],
    )

st.sidebar.divider()
with st.sidebar.expander("Advanced Setup"):
    model_input = st.text_input("Model", value="models/gemini-3.1-flash-lite-preview")

    media_res_options = {
        "Low": MediaResolution.MEDIA_RESOLUTION_LOW,
        "Medium": MediaResolution.MEDIA_RESOLUTION_MEDIUM,
        "High": MediaResolution.MEDIA_RESOLUTION_HIGH
    }
    media_res_selection = st.selectbox("Media Resolution", options=list(media_res_options.keys()), index=0)

    st.markdown("**Video Metadata (Optional)**")
    start_time_input = st.text_input("Start Offset (e.g. 10s)", value="")
    end_time_input = st.text_input("End Offset (e.g. 60s)", value="")
    fps_input = st.number_input("FPS", min_value=1.0, value=None, placeholder="Default (e.g., 1)")

with st.sidebar.expander("Schema Labels"):
    st.caption("Customize field labels for your domain. Changes apply to the next analysis.")
    label_organization = st.text_input("Organization", value=DEFAULT_FIELD_LABELS["organization"])
    label_what_happened = st.text_input("What Happened", value=DEFAULT_FIELD_LABELS["what_happened"])
    label_contributing_factors = st.text_input("Contributing Factors", value=DEFAULT_FIELD_LABELS["contributing_factors"])
    label_what_went_right = st.text_input("What Went Right", value=DEFAULT_FIELD_LABELS["what_went_right"])
    label_what_went_wrong = st.text_input("What Went Wrong", value=DEFAULT_FIELD_LABELS["what_went_wrong"])
    label_lessons_learned = st.text_input("Lessons Learned", value=DEFAULT_FIELD_LABELS["lessons_learned"])
    label_actionable_suggestions = st.text_input("Actionable Suggestions", value=DEFAULT_FIELD_LABELS["actionable_suggestions"])
    label_severity = st.text_input("Severity", value=DEFAULT_FIELD_LABELS["severity"])
    label_confidence = st.text_input("Confidence", value=DEFAULT_FIELD_LABELS["confidence"])

current_labels = {
    "organization": label_organization,
    "what_happened": label_what_happened,
    "contributing_factors": label_contributing_factors,
    "what_went_right": label_what_went_right,
    "what_went_wrong": label_what_went_wrong,
    "lessons_learned": label_lessons_learned,
    "actionable_suggestions": label_actionable_suggestions,
    "severity": label_severity,
    "confidence": label_confidence,
}

if st.sidebar.button("Analyze Video", type="primary", use_container_width=True):
    v_start = start_time_input.strip() if start_time_input.strip() else None
    v_end = end_time_input.strip() if end_time_input.strip() else None

    metadata_obj = None
    if v_start or v_end or fps_input:
        metadata_obj = VideoMetadata(
            start_offset=v_start,
            end_offset=v_end,
            fps=fps_input if fps_input else None
        )

    if input_method == "YouTube URL":
        if input_source:
            analyze_video(input_source, model_input, media_res_options[media_res_selection], metadata_obj, current_labels)
        else:
            st.sidebar.warning("Paste a YouTube URL first.")
    else:
        if input_source is not None:
            save_path = os.path.join(UPLOAD_DIR, input_source.name)
            with open(save_path, "wb") as f:
                f.write(input_source.getbuffer())
            analyze_video(save_path, model_input, media_res_options[media_res_selection], metadata_obj, current_labels)
        else:
            st.sidebar.warning("Upload a video file first.")

# ────────────────────────────────────────────
#  Sidebar – Past analyses
# ────────────────────────────────────────────
try:
    results = _safe_run_async(list_results())
except Exception:
    results = []

if results:
    st.sidebar.divider()
    st.sidebar.header("Past Analyses")
    results_map = {res.id: res for res in results}
    
    def format_result_label(res_id: str) -> str:
        res = results_map[res_id]
        time_display = get_time_ago(res.created_at) or res.created_at or res.id[:8]
        return f"{time_display} - {res.filename} ({res.source})"

    idx = 0
    if "current_result_id" in st.session_state:
        try:
            val_list = list(results_map.keys())
            idx = val_list.index(st.session_state.current_result_id)
        except ValueError:
            idx = 0

    selected_id = st.sidebar.selectbox(
        "Select a result",
        options=list(results_map.keys()),
        index=idx,
        format_func=format_result_label
    )

    if (
        "current_result_id" not in st.session_state
        or st.session_state.current_result_id != selected_id
    ):
        st.session_state.current_result_id = selected_id
        st.session_state.start_time = 0
        st.session_state.autoplay = False

# ────────────────────────────────────────────
#  Main content
# ────────────────────────────────────────────
if "current_result_id" in st.session_state:
    result = _safe_run_async(get_result(st.session_state.current_result_id))
    labels = result.field_labels

    def jump_to_timestamp(timestamp_str: str):
        parts = timestamp_str.split(":")
        if len(parts) >= 2:
            seconds = int(parts[-2]) * 60 + int(parts[-1])
            if len(parts) == 3:
                seconds += int(parts[-3]) * 3600
            st.session_state.start_time = seconds
            st.session_state.autoplay = True

    left_col, right_col = st.columns([1, 1], gap="large")

    with left_col:
        st.subheader("Video")
        if result.source == "yt":
            vid_url = f"https://www.youtube.com/watch?v={result.filename}"
            st.video(vid_url, start_time=st.session_state.start_time, autoplay=st.session_state.autoplay)
        else:
            st.video(result.filename, start_time=st.session_state.start_time, autoplay=st.session_state.autoplay)

        with st.expander("Processing Metadata"):
            st.json({
                "Model": result.model,
                "Media Resolution": result.media_resolution,
                "Video Metadata": result.metadata,
                "Field Labels": result.field_labels,
            })

    with right_col:
        st.subheader(f"Extracted Incidents ({len(result.incidents)})")
        if result.created_at:
            st.caption(f"Created {get_time_ago(result.created_at)}")

        if not result.incidents:
            st.info("No incidents were found in this video.")

        for i, incident in enumerate(result.incidents):
            with st.container(border=True):
                severity_class = f"severity-{incident.severity.lower()}"

                header_col1, header_col2 = st.columns([4, 1])
                with header_col1:
                    st.markdown(f"### {incident.organization}")

                with header_col2:
                    st.markdown(f'<div style="text-align: right;"><span class="{severity_class}">{incident.severity.upper()}</span></div>', unsafe_allow_html=True)

                st.caption(f"{incident.timestamp_start} \u2013 {incident.timestamp_end}")

                if st.button(f"Jump to {incident.timestamp_start}", key=f"jump_{incident.incident_id}_{i}", help="Play video at this timestamp"):
                    jump_to_timestamp(incident.timestamp_start)
                    st.rerun()

                st.markdown(f"**{labels['confidence']}:** `{incident.confidence:.2f}`")

                st.markdown(f"#### {labels['what_happened']}")
                st.info(incident.what_happened)

                st.divider()

                col1, col2 = st.columns(2)
                with col1:
                    st.markdown(f"**{labels['what_went_right']}**")
                    if incident.what_went_right:
                        for item in incident.what_went_right:
                            st.markdown(f"- {item}")
                    else:
                        st.caption("Not mentioned")

                with col2:
                    st.markdown(f"**{labels['what_went_wrong']} / {labels['contributing_factors']}**")
                    combined = incident.what_went_wrong + incident.contributing_factors
                    if combined:
                        for item in list(dict.fromkeys(combined)):
                            st.markdown(f"- {item}")
                    else:
                        st.caption("Not mentioned")

                st.divider()

                st.markdown(f"#### {labels['lessons_learned']} / {labels['actionable_suggestions']}")
                sub1, sub2 = st.columns(2)
                with sub1:
                    st.markdown(f"**{labels['lessons_learned']}**")
                    if incident.lessons_learned:
                        for lesson in incident.lessons_learned:
                            st.markdown(f"- {lesson}")
                    else:
                        st.caption("Not mentioned")
                with sub2:
                    st.markdown(f"**{labels['actionable_suggestions']}**")
                    if incident.actionable_suggestions:
                        for s in incident.actionable_suggestions:
                            st.markdown(f"- {s}")
                    else:
                        st.caption("Not mentioned")
else:
    st.info("Use the sidebar to provide a YouTube URL or upload a video file, configure your settings, and then click Analyze.")