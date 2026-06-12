import sys
import base64
from pathlib import Path

PROJECT_PACKAGES = Path(__file__).with_name(".packages")
if PROJECT_PACKAGES.exists():
    sys.path.insert(0, str(PROJECT_PACKAGES))

import gradio as gr
from PIL import Image

from inference import analyze_with_model
from utils import get_ui_text, strengthen_risk_warning


def png_data_uri(path: str) -> str:
    encoded = base64.b64encode(Path(path).read_bytes()).decode("ascii")
    return f"data:image/png;base64,{encoded}"


CAT_SLIDE_PNG = png_data_uri(
    str(Path(__file__).with_name("assets") / "cat_slide_clean.png")
)


APP_CSS = """
:root {
    --ink: #2f241b;
    --muted: #705b49;
    --line: #efcfab;
    --accent: #f28c28;
    --accent-deep: #e16a11;
    --bg: #fff7ee;
    --panel: #fffdf8;
    --hero: #fff4e2;
    --shadow: 0 18px 48px rgba(106, 58, 17, 0.12);
}

body {
    background:
        radial-gradient(circle at top left, rgba(242, 140, 40, 0.16), transparent 22%),
        radial-gradient(circle at 86% 10%, rgba(255, 215, 164, 0.28), transparent 18%),
        linear-gradient(180deg, #fff8ef 0%, #fffdf9 54%, #fff8ef 100%);
}

.gradio-container {
    max-width: 1360px !important;
    margin: 0 auto !important;
    padding: 18px 22px 28px !important;
    background: transparent !important;
    font-family: "Trebuchet MS", "Segoe UI", sans-serif !important;
}

.app-shell {
    gap: 22px;
}

.hero-card {
    border: 2px solid var(--line);
    border-radius: 28px;
    background: linear-gradient(135deg, rgba(255, 242, 222, 0.98) 0%, rgba(255, 249, 239, 0.98) 58%, rgba(255, 232, 193, 0.98) 100%);
    box-shadow: var(--shadow);
    padding: 26px 30px;
}

.hero-grid {
    display: grid;
    grid-template-columns: minmax(0, 1.12fr) minmax(360px, 0.88fr);
    gap: 22px;
    align-items: center;
}

.hero-copy {
    display: flex;
    flex-direction: column;
    gap: 14px;
}

.hero-kicker {
    display: inline-flex;
    align-items: center;
    gap: 10px;
    align-self: flex-start;
    padding: 7px 13px;
    border-radius: 999px;
    border: 1px solid rgba(225, 106, 17, 0.15);
    background: rgba(255,255,255,0.82);
    color: var(--accent-deep);
    font: 0.84rem "Courier New", monospace;
    letter-spacing: 0.1em;
    text-transform: uppercase;
}

.hero-kicker::before {
    content: "";
    width: 12px;
    height: 12px;
    background: linear-gradient(180deg, var(--accent) 0%, var(--accent-deep) 100%);
}

.hero-copy h1 {
    margin: 0;
    color: var(--ink);
    font-family: "Arial Rounded MT Bold", "Trebuchet MS", sans-serif;
    font-size: clamp(2.7rem, 2.5vw + 1.3rem, 4.8rem);
    line-height: 0.97;
}

.hero-copy p {
    margin: 0;
    max-width: 41rem;
    color: var(--muted);
    font-size: 1.12rem;
    line-height: 1.78;
}

.hero-chip-row {
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
}

.hero-chip {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    padding: 10px 14px;
    border-radius: 16px;
    background: rgba(255,255,255,0.84);
    border: 1px solid rgba(239, 207, 171, 0.95);
    color: var(--ink);
    font-size: 0.93rem;
}

.hero-chip::before {
    content: "";
    width: 10px;
    height: 10px;
    border-radius: 3px;
    background: var(--accent);
}

.hero-visual {
    display: flex;
    align-items: center;
    justify-content: center;
}

.hero-stage {
    width: 100%;
    min-height: 320px;
    padding: 14px 18px;
    border-radius: 24px;
    border: 2px solid rgba(239, 207, 171, 0.96);
    background: linear-gradient(180deg, rgba(255,255,255,0.88) 0%, rgba(255,247,233,0.98) 100%);
    box-shadow: 0 14px 30px rgba(88, 53, 20, 0.1);
    display: flex;
    align-items: center;
    justify-content: center;
    overflow: hidden;
}

.hero-stage img {
    width: 100%;
    max-width: 460px;
    image-rendering: pixelated;
    image-rendering: crisp-edges;
    animation: catJitter 1.8s steps(2, end) infinite;
}

.content-row {
    gap: 20px;
    align-items: stretch !important;
}

.panel-card {
    height: 100%;
    border: 2px solid var(--line);
    border-radius: 26px;
    padding: 20px;
    background: linear-gradient(180deg, rgba(255,255,255,0.96) 0%, rgba(255,252,247,0.98) 100%);
    box-shadow: var(--shadow);
}

.panel-head {
    display: flex;
    align-items: center;
    gap: 12px;
    margin-bottom: 12px;
}

.panel-badge {
    width: 42px;
    height: 42px;
    border-radius: 14px;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    background: linear-gradient(180deg, var(--accent) 0%, var(--accent-deep) 100%);
    color: white;
    font: 700 0.8rem "Courier New", monospace;
    letter-spacing: 0.08em;
}

.panel-head h3 {
    margin: 0;
    color: var(--ink);
    font-size: 1.38rem;
}

.panel-copy {
    margin: 0 0 14px;
    color: var(--muted);
    font-size: 0.98rem;
    line-height: 1.7;
}

.upload-panel .image-container,
.upload-panel .gradio-image {
    border-radius: 22px !important;
    overflow: hidden;
    border: 2px solid rgba(239, 207, 171, 0.96);
}

.upload-panel button,
.results-panel button {
    min-height: 56px !important;
    border-radius: 18px !important;
    font-size: 1rem !important;
    font-weight: 700 !important;
}

.upload-panel button.primary {
    background: linear-gradient(180deg, #ff9736 0%, #e86b12 100%) !important;
    border: none !important;
    box-shadow: 0 14px 26px rgba(232, 107, 18, 0.22);
}

.results-panel .gr-form,
.results-panel .gr-group {
    gap: 14px;
}

.results-panel label,
.upload-panel label {
    color: var(--muted) !important;
    font-size: 0.93rem !important;
}

.results-panel textarea,
.results-panel input {
    border-radius: 18px !important;
    background: #fffdfa !important;
    font-size: 1rem !important;
    line-height: 1.7 !important;
}

.audio-row {
    gap: 12px;
}

.audio-row button {
    background: linear-gradient(180deg, rgba(255,249,239,0.98) 0%, rgba(255,235,206,0.98) 100%) !important;
    border: 2px solid rgba(239, 207, 171, 0.95) !important;
    color: var(--ink) !important;
}

.disclaimer {
    margin-top: 12px;
    padding: 14px 16px;
    border-radius: 18px;
    background: rgba(255,248,237,0.92);
    border: 1px solid rgba(239, 207, 171, 0.88);
    color: var(--muted);
    font-size: 0.94rem;
    line-height: 1.72;
}

@keyframes catJitter {
    0%,
    100% {
        transform: translate(0, 0);
    }
    25% {
        transform: translate(2px, -1px);
    }
    50% {
        transform: translate(-1px, 1px);
    }
    75% {
        transform: translate(1px, 0);
    }
}

@media (max-width: 1180px) {
    .hero-grid {
        grid-template-columns: 1fr;
    }
}

@media (max-width: 768px) {
    .gradio-container {
        padding: 12px !important;
    }

    .hero-card,
    .panel-card {
        padding: 16px;
        border-radius: 22px;
    }

    .hero-copy h1 {
        font-size: clamp(2.25rem, 8vw, 3.6rem);
    }
}
"""


def build_speech_text(
    language: str, what_is_this: str, action_needed: str, risk_warning: str
) -> str:
    if not any([what_is_this, action_needed, risk_warning]):
        return ""

    return "\n".join(
        part.strip()
        for part in [what_is_this, action_needed, risk_warning]
        if part and part.strip()
    )


def analyze_screenshot(image: Image.Image):
    default_ui = get_ui_text("en")

    if image is None:
        return (
            default_ui["language_value"],
            default_ui["empty"],
            default_ui["empty"],
            default_ui["empty"],
            default_ui["disclaimer"],
            "",
            "",
        )

    try:
        result = strengthen_risk_warning(analyze_with_model(image))
        ui = get_ui_text("en")
        language_code = result.language
        language_value = get_ui_text(language_code)["language_value"]
        speech_status = "Result ready. Tap Read Aloud if you want spoken guidance."
        return (
            language_value,
            result.what_is_this,
            result.do_i_need_to_act,
            result.risk_warning,
            ui["disclaimer"],
            build_speech_text(
                language_code,
                result.what_is_this,
                result.do_i_need_to_act,
                result.risk_warning,
            ),
            speech_status,
        )
    except Exception as exc:
        error_message = str(exc).strip() or default_ui["error"]
        return (
            default_ui["language_value"],
            error_message,
            error_message,
            error_message,
            default_ui["disclaimer"],
            build_speech_text(
                "en",
                error_message,
                error_message,
                error_message,
            ),
            "Analysis failed, so voice playback is not reliable yet.",
        )


def reset_results():
    default_ui = get_ui_text("en")
    return (
        default_ui["language_value"],
        "",
        "",
        "",
        default_ui["disclaimer"],
        "",
        "Ready for a new screenshot.",
    )


def start_analysis():
    default_ui = get_ui_text("en")
    return (
        default_ui["language_value"],
        "",
        "",
        "",
        default_ui["disclaimer"],
        "",
        "Analyzing the new screenshot...",
    )


SPEAK_JS = """
(languageValue, speechText) => {
    const synth = window.speechSynthesis;
    if (!synth) {
        return "This browser does not support voice playback.";
    }

    const text = (speechText || "").trim();
    if (!text) {
        return "No analysis result to read yet.";
    }

    synth.cancel();

    const utterance = new SpeechSynthesisUtterance(text);
    const normalized = (languageValue || "").toLowerCase();
    utterance.lang = normalized === "chinese" ? "zh-CN" : "en-US";
    utterance.rate = normalized === "chinese" ? 0.92 : 0.96;
    utterance.pitch = 1.0;

    synth.speak(utterance);
    return normalized === "chinese"
        ? "Reading the result aloud in Chinese."
        : "Reading the result aloud.";
}
"""


STOP_SPEAK_JS = """
() => {
    const synth = window.speechSynthesis;
    if (!synth) {
        return "This browser does not support voice playback.";
    }

    synth.cancel();
    return "Voice playback stopped.";
}
"""


HERO_HTML = f"""
<div class="hero-card">
  <div class="hero-grid">
    <div class="hero-copy">
      <div class="hero-kicker">Pixel Guide Mode</div>
      <h1>Grandma Gets It</h1>
      <p>
        Upload one phone screenshot and get a calm explanation, clear next steps,
        and a simple warning when something feels risky.
      </p>
      <div class="hero-chip-row">
        <span class="hero-chip">Large-text guidance</span>
        <span class="hero-chip">Voice playback</span>
        <span class="hero-chip">Screenshot helper</span>
      </div>
    </div>
    <div class="hero-visual">
      <div class="hero-stage">
        <img src="{CAT_SLIDE_PNG}" alt="Pixel orange cat mascot" />
      </div>
    </div>
  </div>
</div>
"""


with gr.Blocks(title="Grandma Gets It", css=APP_CSS, fill_width=True) as app:
    with gr.Column(elem_classes=["app-shell"]):
        gr.Markdown(HERO_HTML)

        with gr.Row(equal_height=True, elem_classes=["content-row"]):
            with gr.Column(scale=5, min_width=360, elem_classes=["panel-card", "upload-panel"]):
                gr.Markdown(
                    """
                    <div class="panel-head">
                      <span class="panel-badge">IN</span>
                      <h3>Upload</h3>
                    </div>
                    <p class="panel-copy">
                      Use one phone screenshot at a time. Full-page context and readable text usually give the clearest result.
                    </p>
                    """
                )
                image_input = gr.Image(type="pil", label="Upload Screenshot", height=560)
                analyze_button = gr.Button("Analyze Screenshot", variant="primary", size="lg")

            with gr.Column(scale=7, min_width=420, elem_classes=["panel-card", "results-panel"]):
                gr.Markdown(
                    """
                    <div class="panel-head">
                      <span class="panel-badge">OUT</span>
                      <h3>Results</h3>
                    </div>
                    <p class="panel-copy">
                      Each answer is kept short so the page feels clear instead of overwhelming.
                    </p>
                    """
                )
                language_output = gr.Textbox(label="Detected language", interactive=False, lines=1)
                what_output = gr.Textbox(label="What does this screen mean?", lines=5, interactive=False)
                action_output = gr.Textbox(label="What should I do now?", lines=6, interactive=False)
                risk_output = gr.Textbox(label="What should I be careful about?", lines=5, interactive=False)
                speech_text_output = gr.Textbox(visible=False)
                with gr.Row(elem_classes=["audio-row"]):
                    speak_button = gr.Button("Read Aloud", variant="secondary")
                    stop_button = gr.Button("Stop Voice", variant="secondary")
                speech_status_output = gr.Textbox(label="Voice playback", interactive=False, lines=1)
                disclaimer_output = gr.Markdown(
                    """
                    <div class="disclaimer">
                      Reminder: this tool helps people understand screens and notice possible warning signs.
                      It does not guarantee scam detection. For money transfers, verification codes, or account decisions,
                      please confirm with family or a trusted contact.
                    </div>
                    """
                )

    image_input.change(
        fn=reset_results,
        inputs=[],
        outputs=[
            language_output,
            what_output,
            action_output,
            risk_output,
            disclaimer_output,
            speech_text_output,
            speech_status_output,
        ],
    )

    analyze_button.click(
        fn=start_analysis,
        inputs=[],
        outputs=[
            language_output,
            what_output,
            action_output,
            risk_output,
            disclaimer_output,
            speech_text_output,
            speech_status_output,
        ],
        queue=False,
    ).then(
        fn=analyze_screenshot,
        inputs=[image_input],
        outputs=[
            language_output,
            what_output,
            action_output,
            risk_output,
            disclaimer_output,
            speech_text_output,
            speech_status_output,
        ],
    )

    speak_button.click(
        fn=None,
        inputs=[language_output, speech_text_output],
        outputs=[speech_status_output],
        js=SPEAK_JS,
    )

    stop_button.click(
        fn=None,
        inputs=[],
        outputs=[speech_status_output],
        js=STOP_SPEAK_JS,
    )


if __name__ == "__main__":
    app.launch()
