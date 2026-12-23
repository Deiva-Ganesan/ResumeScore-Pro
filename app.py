import hashlib
import html
import re

import streamlit as st

from parser import parse_resume
from analyzer import analyze, rule_fixes
from issue_details import enrich_findings
from local_ai import MODELS, rewrite_bullet, summary, list_models
from report import generate_report


# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="ResumeScore Pro",
    page_icon="◈",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ==========================================
# DEPLOYMENT CONFIGURATION
# ==========================================

try:
    CLOUD_MODE = bool(
        st.secrets.get("CLOUD_MODE", False)
    )
except FileNotFoundError:
    CLOUD_MODE = False

APP_MODE = "Cloud" if CLOUD_MODE else "Local"


# ==========================================
# CUSTOM CSS
# ==========================================

st.html("""
<style>

.block-container {
    max-width: 1400px;
    padding-top: 2rem;
    padding-bottom: 3rem;
}

[data-testid="stSidebar"] {
    border-right: 1px solid #213351;
}

[data-testid="stMetric"] {
    background: #101B2D;
    border: 1px solid #223754;
    border-radius: 12px;
    padding: 18px;
}

[data-testid="stMetricValue"] {
    color: #398BFF;
}

[data-testid="stFileUploaderDropzone"] {
    background: #111D30;
    border: 1px dashed #398BFF;
    border-radius: 12px;
}

[data-testid="stExpander"] {
    border: 1px solid #223754;
    border-radius: 10px;
}

.stButton > button {
    border-radius: 8px;
    font-weight: 600;
}

h1, h2, h3 {
    letter-spacing: -0.025em;
}

.score-ring {
    width: 185px;
    height: 185px;
    border-radius: 50%;
    display: grid;
    place-items: center;
    margin: 10px auto 24px;
}

.score-inner {
    width: 157px;
    height: 157px;
    border-radius: 50%;
    background: #0B1423;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    color: #EFF6FF;
}

.score-inner strong {
    font-size: 58px;
    font-weight: 700;
    line-height: 1;
}

.score-inner span {
    font-size: 12px;
    color: #A5B5CD;
    margin-top: 12px;
}

</style>
""")


# ==========================================
# HELPER FUNCTIONS
# ==========================================

def plain(value):

    safe = html.escape(
        str(value).strip(),
        quote=False
    )

    safe = re.sub(
        r"([\\`*_{}\[\]()#+\-.!|>])",
        r"\\\1",
        safe
    )

    st.markdown(safe)


def reset():

    keys = [
        "result",
        "ai_edits",
        "ai_summary",
        "ai_errors",
        "sig"
    ]

    for key in keys:
        st.session_state.pop(key, None)


def score_rating(score):

    if score >= 90:
        return "Excellent"

    elif score >= 75:
        return "Good"

    elif score >= 60:
        return "Needs Improvement"

    else:
        return "Significant Improvement Required"


def show_score_ring(score):

    score = max(
        0,
        min(100, int(score))
    )

    score_html = (
        f'<div class="score-ring" '
        f'style="background:conic-gradient('
        f'#398BFF {score}%, #213351 0);">'
        f'<div class="score-inner">'
        f'<strong>{score}</strong>'
        f'<span>OUT OF 100</span>'
        f'</div>'
        f'</div>'
    )

    st.html(score_html)


# ==========================================
# SIDEBAR
# ==========================================

with st.sidebar:

    st.title("ResumeScore Pro")

    st.caption(
        "Standalone ATS Resume Checker"
    )

    st.divider()

    if CLOUD_MODE:

        st.success("Online Version")

    else:

        st.success("Local Version")

    st.subheader("Upload Resume")

    file = st.file_uploader(
        "Choose your resume",
        type=["pdf", "docx"],
        help="Supported formats: PDF and DOCX"
    )

    run = st.button(
        "Analyze Resume",
        type="primary",
        disabled=file is None,
        use_container_width=True
    )

    if st.button(
        "Clear Analysis",
        use_container_width=True
    ):
        reset()

    st.divider()

    st.markdown("### Analysis Features")

    st.markdown("""
- ATS Compatibility
- Resume Structure
- Experience and Impact
- Writing Quality
- Contact Information
- Recommended Fixes
- Downloadable Reports
""")

    st.divider()

    if CLOUD_MODE:

        st.caption(
            "Your resume is processed on a hosted "
            "server. Avoid uploading confidential "
            "documents or unnecessary sensitive "
            "personal information."
        )

        st.caption(
            "Generative AI assistance is currently "
            "available in the local version."
        )

    else:

        st.caption(
            "Resume analysis is performed locally. "
            "AI assistance uses Ollama."
        )

    st.divider()

    st.caption("ResumeScore Pro")


# ==========================================
# FILE IDENTIFICATION
# ==========================================

sig = (
    file.name,
    hashlib.sha256(
        file.getvalue()
    ).hexdigest()
) if file else None


if st.session_state.get("sig") != sig:

    reset()


# ==========================================
# RESUME ANALYSIS
# ==========================================

if run and file:

    reset()

    try:

        with st.spinner(
            "Analyzing your resume..."
        ):

            parsed = parse_resume(
                file.name,
                file.getvalue()
            )

            result = enrich_findings(
                analyze(parsed)
            )

        st.session_state.update(
            sig=sig,
            result=result,
            ai_edits=[],
            ai_summary="",
            ai_errors=[]
        )

    except (ValueError, RuntimeError) as exc:

        st.error(str(exc))

    except Exception:

        st.error(
            "The resume could not be analyzed. "
            "Please verify that the document is "
            "a valid PDF or DOCX file."
        )


# ==========================================
# MAIN HEADER
# ==========================================

st.title("ATS Resume Analysis")

st.caption(
    "Evaluate your resume's ATS compatibility, "
    "structure, content and writing quality."
)

r = st.session_state.get("result")


# ==========================================
# LANDING PAGE
# ==========================================

if not r:

    st.info(
        "Upload your resume using the sidebar "
        "and click Analyze Resume to begin."
    )

    st.markdown("## What We Analyze")

    col1, col2, col3 = st.columns(3)

    with col1:

        with st.container(border=True):

            st.subheader("ATS Compatibility")

            st.markdown("""
- Text extraction
- Resume formatting
- Tables and columns
- Font readability
- Document structure
""")

    with col2:

        with st.container(border=True):

            st.subheader("Content Quality")

            st.markdown("""
- Professional summary
- Experience descriptions
- Action verbs
- Measurable achievements
- Skills and qualifications
""")

    with col3:

        with st.container(border=True):

            st.subheader("Writing Quality")

            st.markdown("""
- Common spelling errors
- Repeated words
- Weak phrases
- Bullet readability
- Technical terminology
""")

    st.divider()

    st.caption(
        "No job description is required. "
        "This is a standalone resume quality checker."
    )

    st.stop()


# ==========================================
# ANALYZED FILE
# ==========================================

plain(
    "Analyzed Resume: " + r["filename"]
)

st.divider()


# ==========================================
# MAIN SCORE DASHBOARD
# ==========================================

left, right = st.columns([1, 2])

with left:

    score = r["score"]

    if score is not None:

        show_score_ring(score)

        st.subheader("Estimated ATS Score")

        rating = score_rating(score)

        if score >= 75:

            st.success(rating)

        elif score >= 60:

            st.warning(rating)

        else:

            st.error(rating)

    else:

        st.subheader("Score Unavailable")

        st.warning(
            "Insufficient information to calculate "
            "a reliable score."
        )

    st.caption(
        f'{r["earned"]:g}/{r["assessed"]} '
        f'assessed points. '
        f'{r["maximum"]} possible.'
    )


# ==========================================
# CATEGORY-WISE SCORE BREAKDOWN
# ==========================================

with right:

    st.subheader("Score Breakdown")

    for category in r["categories"]:

        name = category["name"]
        earned = category["earned"]
        assessed = category["assessed"]
        maximum = category["maximum"]

        st.markdown(
            f"**{name}** — "
            f"{earned:g}/{assessed} assessed"
        )

        if assessed > 0:

            progress = min(
                1.0,
                max(
                    0.0,
                    earned / assessed
                )
            )

            st.progress(progress)

        else:

            st.caption("Not assessed")

        if assessed < maximum:

            remaining = maximum - assessed

            st.caption(
                f"{remaining} points unavailable "
                "or optional."
            )


# ==========================================
# RESUME STATISTICS
# ==========================================

st.divider()

passed_checks = sum(
    check["status"] == "Passed"
    for check in r["checks"]
)

review_checks = len(r["issues"])

word_count = r["metrics"]["Words"]

quantified_bullets = (
    r["metrics"]["Quantified bullets"]
)

experience_bullets = (
    r["metrics"]["Experience bullets"]
)

col1, col2, col3, col4 = st.columns(4)

col1.metric(
    "Checks Passed",
    passed_checks
)

col2.metric(
    "Issues to Review",
    review_checks
)

col3.metric(
    "Total Words",
    word_count
)

col4.metric(
    "Quantified Bullets",
    f"{quantified_bullets}/{experience_bullets}"
)


# ==========================================
# ANALYSIS NOTES
# ==========================================

for note in r.get("notes", []):

    st.info(note)

st.divider()


# ==========================================
# ANALYSIS TABS
# ==========================================

tabs = st.tabs([
    "Recommended Fixes",
    "All Checks",
    "Parsed Resume",
    "Writing Coach",
    "Export Report"
])


# ==========================================
# TAB 1 - RECOMMENDED FIXES
# ==========================================

with tabs[0]:

    st.subheader("Recommended Fixes")

    st.caption(
        "Prioritized improvements based on "
        "the actual content of your resume."
    )

    issues = r.get("issues", [])

    if not issues:

        st.success(
            "No scored issues were detected "
            "by the current checks."
        )

    for check in issues:

        with st.container(border=True):

            heading, details = st.columns([4, 1])

            with heading:

                st.markdown(
                    f'### {check["title"]}'
                )

                st.caption(
                    check["category"]
                )

            with details:

                priority = check["priority"]

                if priority == "High":

                    st.error("High Priority")

                elif priority == "Medium":

                    st.warning("Medium Priority")

                else:

                    st.info("Low Priority")

                lost_points = (
                    check["weight"]
                    - (check["earned"] or 0)
                )

                st.caption(
                    f"{lost_points:.2f} points lost"
                )

            findings = check.get(
                "findings",
                []
            )

            if findings:

                for index, finding in enumerate(
                    findings
                ):

                    if index > 0:

                        st.divider()

                    st.markdown(
                        "**Evidence from your resume**"
                    )

                    plain(
                        finding.get(
                            "evidence",
                            "No evidence available."
                        )
                    )

                    st.markdown(
                        "**Issue identified**"
                    )

                    plain(
                        finding.get(
                            "problem",
                            check["title"]
                        )
                    )

                    st.markdown(
                        "**Specific recommendation**"
                    )

                    st.info(
                        finding.get(
                            "recommendation",
                            check["fix"]
                        )
                    )

            else:

                st.markdown(
                    "**Evidence**"
                )

                for evidence in check["evidence"]:

                    plain(evidence)

                st.markdown(
                    "**Recommended fix**"
                )

                plain(check["fix"])


# ==========================================
# TAB 2 - ALL CHECKS
# ==========================================

with tabs[1]:

    st.subheader("Complete Resume Diagnostics")

    filter1, filter2 = st.columns(2)

    with filter1:

        selected_category = st.selectbox(
            "Filter by category",
            ["All"] + [
                category["name"]
                for category in r["categories"]
            ]
        )

    with filter2:

        selected_status = st.selectbox(
            "Filter by status",
            [
                "All",
                "Passed",
                "Review",
                "Not assessed"
            ]
        )

    filtered_checks = []

    for check in r["checks"]:

        if (
            selected_category != "All"
            and selected_category
            != check["category"]
        ):

            continue

        if (
            selected_status != "All"
            and selected_status
            != check["status"]
        ):

            continue

        filtered_checks.append(check)

    st.caption(
        f"{len(filtered_checks)} checks displayed"
    )

    for check in filtered_checks:

        status = check["status"]
        title = check["title"]
        earned = check["earned"]
        weight = check["weight"]

        if status == "Passed":

            icon = "✅"

        elif status == "Review":

            icon = "⚠️"

        else:

            icon = "➖"

        earned_text = (
            f"{earned:g}"
            if earned is not None
            else "N/A"
        )

        with st.expander(
            f"{icon} {title} — "
            f"{earned_text}/{weight}"
        ):

            st.markdown(
                f"**Status:** {status}"
            )

            st.markdown(
                f'**Category:** {check["category"]}'
            )

            st.markdown("**Evidence**")

            for evidence in check["evidence"]:

                plain(evidence)

            findings = check.get(
                "findings",
                []
            )

            if findings:

                for finding in findings:

                    st.divider()

                    st.markdown(
                        "**Specific evidence**"
                    )

                    plain(
                        finding["evidence"]
                    )

                    st.markdown(
                        "**Issue identified**"
                    )

                    plain(
                        finding["problem"]
                    )

                    st.markdown(
                        "**Recommendation**"
                    )

                    plain(
                        finding["recommendation"]
                    )

            else:

                st.markdown(
                    "**Recommendation**"
                )

                plain(check["fix"])


# ==========================================
# TAB 3 - PARSED RESUME
# ==========================================

with tabs[2]:

    st.subheader("Extracted Resume Content")

    st.caption(
        "Review how the system extracted your "
        "resume text and identified its sections."
    )

    st.text_area(
        "Parsed resume",
        value=r["text"],
        height=550,
        disabled=True
    )

    st.subheader("Recognized Sections")

    for section, lines in r["sections"].items():

        with st.expander(
            f"{section.title()} — "
            f"{len(lines)} lines"
        ):

            for line in lines:

                plain(line)


# ==========================================
# TAB 4 - WRITING COACH
# ==========================================

with tabs[3]:

    st.subheader("Resume Writing Coach")

    st.caption(
        "Improve the clarity and impact of "
        "your resume statements."
    )

    st.markdown("### Writing Recommendations")

    writing_fixes = rule_fixes(r)

    if not writing_fixes:

        st.success(
            "No additional writing guidance "
            "was generated by the current rules."
        )

    for fix in writing_fixes:

        with st.container(border=True):

            st.caption(
                fix["kind"]
            )

            st.markdown(
                "**Original statement**"
            )

            plain(
                fix["original"]
            )

            st.markdown(
                "**Issue identified**"
            )

            plain(
                fix["reason"]
            )

            st.markdown(
                "**Recommended improvement**"
            )

            st.info(
                fix["suggestion"]
            )

    st.divider()


    # ======================================
    # CLOUD MODE - AI DISABLED
    # ======================================

    if CLOUD_MODE:

        st.subheader(
            "Personalized AI Recommendations"
        )

        st.info(
            "Advanced generative AI writing "
            "assistance is currently available "
            "in the local version only."
        )

        st.caption(
            "All ATS scoring, diagnostics, "
            "evidence-based recommendations "
            "and writing checks remain "
            "available online."
        )


    # ======================================
    # LOCAL MODE - OLLAMA AI
    # ======================================

    else:

        st.subheader(
            "Personalized AI Recommendations"
        )

        st.caption(
            "Generate AI-assisted resume "
            "rewrites using your local "
            "Ollama model."
        )

        model = st.selectbox(
            "Select AI model",
            MODELS
        )

        if st.button(
            "Check AI Model Availability"
        ):

            try:

                installed_models = list_models()

                if installed_models:

                    st.success(
                        "Installed models: "
                        + ", ".join(installed_models)
                    )

                else:

                    st.warning(
                        "No Ollama models found."
                    )

            except RuntimeError as exc:

                st.warning(str(exc))

        options = list(
            dict.fromkeys(r["bullets"])
        )

        choices = st.multiselect(
            "Select up to 3 resume statements",
            options,
            default=options[:2],
            max_selections=3
        )

        wants_summary = st.checkbox(
            "Generate a professional summary",
            value=False
        )

        generate_ai = st.button(
            "Generate AI Recommendations",
            type="primary",
            disabled=(
                not choices
                and not wants_summary
            )
        )

        if generate_ai:

            edits = []
            errors = []
            draft = ""

            with st.spinner(
                "Generating personalized "
                "AI recommendations..."
            ):

                for original in choices:

                    try:

                        edit = rewrite_bullet(
                            model,
                            original
                        )

                        edits.append(edit)

                    except (
                        RuntimeError,
                        ValueError
                    ) as exc:

                        errors.append(str(exc))

                        break

                if wants_summary and not errors:

                    try:

                        draft = summary(
                            model,
                            r["text"]
                        )

                    except (
                        RuntimeError,
                        ValueError
                    ) as exc:

                        errors.append(str(exc))

            st.session_state.update(
                ai_edits=edits,
                ai_summary=draft,
                ai_errors=errors
            )

        for error in st.session_state.get(
            "ai_errors",
            []
        ):

            st.warning(error)

        ai_summary = st.session_state.get(
            "ai_summary",
            ""
        )

        if ai_summary:

            with st.container(border=True):

                st.markdown(
                    "### Suggested Professional Summary"
                )

                plain(ai_summary)

        for edit in st.session_state.get(
            "ai_edits",
            []
        ):

            with st.container(border=True):

                original_col, improved_col = (
                    st.columns(2)
                )

                with original_col:

                    st.markdown(
                        "**Original Statement**"
                    )

                    plain(edit["original"])

                with improved_col:

                    st.markdown(
                        "**Improved Statement**"
                    )

                    if edit["suggestion"]:

                        plain(
                            edit["suggestion"]
                        )

                    else:

                        plain(
                            edit["reason"]
                        )

                if edit["suggestion"]:

                    st.markdown(
                        "**Reason for Improvement**"
                    )

                    plain(edit["reason"])

        st.caption(
            "Always verify AI-generated statements. "
            "Do not add unsupported skills, "
            "achievements or numerical results."
        )


# ==========================================
# TAB 5 - EXPORT REPORT
# ==========================================

with tabs[4]:

    st.subheader("Download ATS Analysis Report")

    st.caption(
        "Download your resume score, "
        "diagnostics, recommended fixes "
        "and available AI recommendations."
    )

    report_col1, report_col2 = st.columns(2)

    with report_col1:

        st.metric(
            "Estimated ATS Score",
            (
                f'{r["score"]}/100'
                if r["score"] is not None
                else "N/A"
            )
        )

    with report_col2:

        st.metric(
            "Recommended Fixes",
            len(r["issues"])
        )

    try:

        pdf = generate_report(
            r,
            st.session_state.get(
                "ai_edits",
                []
            ),
            st.session_state.get(
                "ai_summary",
                ""
            )
        )

        st.download_button(
            label="Download PDF Report",
            data=pdf,
            file_name="ResumeScore_Analysis.pdf",
            mime="application/pdf",
            type="primary",
            use_container_width=True
        )

    except Exception:

        st.warning(
            "PDF report generation failed. "
            "Your analysis is still available."
        )


# ==========================================
# FOOTER
# ==========================================

st.divider()

st.caption(
    "ResumeScore Pro | Standalone ATS Resume Checker"
)

st.caption(
    "The score is an estimated resume quality "
    "and ATS compatibility assessment. "
    "It is not an official recruitment platform "
    "score or a guarantee of shortlisting."
)