# Video Incident Logs Extractor

A tool that watches a video of someone discussing real world system outages and produces a structured incident log. It takes a YouTube link or a video file, sends it to Google's Gemini model for analysis, and outputs a JSON file with each incident broken out into fields like what happened, what went wrong, lessons learned, and suggested actions. A Streamlit web interface lets you view the results alongside the video and jump to the relevant section for any incident.


## How to run

You need Python 3.13 or later and uv for dependency management.

Install uv if you do not have it:

```
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Clone the repository and set up the environment:

```
git clone https://github.com/jaygupta17/incident_analysis.git
cd incident_analysis
uv sync
```

Create a `.env` file in the project root with your Google API key:

```
GOOGLE_API_KEY=your_key_here
```

Start the application:

```
uv run streamlit run main.py
```

The web page opens in your browser. Paste a YouTube URL or upload a video file, then click Analyze Video. Results appear in the right column. Click any incident timestamp to jump to that point in the video.


## Technical choices

**Direct video input over transcript first.** Gemini processes video natively, ingesting both the audio track and visual frames simultaneously. This means timestamps are grounded in the model's own understanding of the video timeline rather than being reverse mapped from a separate transcript. It also preserves visual context like slides or diagrams the speaker may reference. A transcript first pipeline would add an extra step, lose visual information, and require manual timestamp alignment, all for no measurable improvement in extraction quality on this type of content.

**Single pass extraction.** The model receives one prompt and returns all incidents in a single structured response. Splitting into per field extraction would triple the API cost without improving accuracy. Gemini 3.1 Flash Lite handles multi field extraction reliably within a single turn. That said, for very long videos approaching the context window limit, splitting the video into chunks and processing each separately would be the right approach. A one hour video at low resolution uses roughly 25 to 35 percent of the model's context, which is well within comfortable range for single pass processing.

**Structured JSON output with schema enforcement.** The Gemini API accepts a Pydantic JSON schema as a constraint on the output format. This guarantees the response is always valid JSON matching the expected structure, eliminating the need for regex parsing or output validation. The schema is defined once in `src/schemas.py` and reused across the API call and the storage layer.

**Streamlit for the web interface.** It provides a built in video player with start time and autoplay support, session state for interactive navigation, and file upload handling. This is a good fit for a local tool that does not need deployment infrastructure.

**Cost profile.** The default model (Gemini 3.1 Flash Lite) costs $0.25 per million input tokens and $1.50 per million output tokens. A 30 minute video at low resolution consumes roughly 180,000 input tokens, which comes to about $0.045 per analysis. This makes experimentation inexpensive.

**Schema translation through configurable labels.** Rather than hardcoding a mapping table between incident terminology and another domain, the tool stores a `field_labels` dictionary with each result. Users can customize the display labels in the sidebar before running an analysis. For example, renaming "What Happened" to "Hazard Description" and "Lessons Learned" to "Mitigations" adapts the interface for a hospital patient safety context without changing any code.


## Where the tool gets things wrong

**Hallucinated timestamps.** Sometimes the tool produces wildly inaccurate timestamps for the same video across different runs. For example, reporting `10:xx` instead of `01:xx` for an incident that occurs early in the video. This indicates the model occasionally hallucinates or misinterprets the time format despite having access to the timeline. For now, this issue is mitigated by enabling the model's thinking to a medium level.

**Timestamp precision on the Stitch Fix incident.** The model reported the Stitch Fix discussion starting at 08:37 and ending at 09:51. In the actual video, the speaker transitions into the Stitch Fix case a bit earlier and continues discussing it somewhat beyond the reported end time. The likely cause is that the model is working from 1 FPS frame sampling at low resolution, which gives it coarse temporal resolution. The speaker also transitions between topics gradually rather than at a clean boundary, which makes it harder for the model to pick a precise start and end point.

**Empty "what went right" for Stitch Fix and WeWork (Resolved).** Initially, both of these incidents came back with empty lists for things that went well. In the video, the speaker does mention some positive aspects, like teams rallying to respond or communication being handled reasonably. The model likely dropped these because the speaker's tone was more focused on what failed, and the positive mentions were brief or embedded in longer negative descriptions. However, enabling the model's thinking capabilities at a medium level successfully mitigated this issue, allowing the model to reason through the transcript and correctly extract these subtle positive aspects instead of returning empty arrays.


## What I would improve with more time

**Video chunking for long content.** The current approach sends the entire video in one request. For videos longer than an hour, this risks exhausting the model's context window. The improvement would be to split the video into overlapping time segments, process each segment independently, and merge the results. This is not a transcript based split but a video level split using the API's start and end offset parameters.

**Confidence calibration and hallucination detection through indexed content.** Instead of relying solely on the model's self-reported confidence, I would add a rigorous evaluation and verification step. First, convert each video chunk into a detailed, searchable markdown document that captures both the literal speech transcript and the visual content. Then run the extraction on that chunk. Finally, evaluate each extracted field and timestamp against the indexed markdown to produce a grounded confidence score. This creates an automated evaluation loop specifically designed to detect and cure hallucinations (like the wild timestamp inaccuracies discussed above), giving confidence values that actually reflect how well the extraction matches the factual source material.

**Export options.** Adding CSV and Excel export alongside the current JSON output would make the results more accessible for people who want to work with them in spreadsheets.

**Batch processing.** Supporting a queue of videos rather than one at a time would be useful for teams that need to process multiple incident review recordings.


## Schema translation

The tool supports domain specific labeling through the Schema Labels panel in the sidebar. Before running an analysis, you can rename any field to match your domain. These labels are saved with the result and used in the display.

For a hospital patient safety review, the mapping would look like this:

| Default label | Patient safety label | Why |
|---|---|---|
| Organization | Department | The hospital unit or ward where the event occurred. |
| What Happened | Hazard Description | A description of the patient safety event. |
| Contributing Factors | Root Causes | Systemic or procedural factors that led to the event. |
| What Went Right | Protective Factors | Safeguards or responses that prevented further harm. |
| What Went Wrong | Failure Points | Where protocols or systems broke down. |
| Lessons Learned | Mitigations | Preventive measures identified after the event. |
| Actionable Suggestions | Corrective Actions | Specific steps the team should implement. |
| Severity | Harm Level | The degree of patient impact or risk. |
| Confidence | Evidence Strength | How well documented or clearly described the event was in the recording. |

This is not a code change. You type these labels into the sidebar before analyzing the video, and they are stored and displayed with the result.


## Project structure

```
main.py              Streamlit web interface
src/
  main.py            Orchestration layer (run, get_result, list_results)
  indexing.py         Gemini API calls for YouTube URLs and uploaded files
  schemas.py          Pydantic models for Incident, Result, ResultStore
  prompts.py          System prompt for the extraction task
  files.py            JSON file read/write utilities
results/              Stored analysis outputs (one folder per analysis)
```
