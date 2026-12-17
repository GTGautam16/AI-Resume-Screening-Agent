import os
import time
import requests
import streamlit as st
from config import API_URL

# ---------------------------------------------------------
# Page Configuration
# ---------------------------------------------------------
st.set_page_config(
    page_title="TalentIQ Pro | Autonomous AI Talent Intelligence Platform",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ---------------------------------------------------------
# Custom Styling (Modern SaaS Glassmorphism Theme)
# ---------------------------------------------------------
st.markdown("""
<style>
    /* Global Font & Smoothness */
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');
    
    html, body, [class*="css"] {
        font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
    }

    /* Website Header Banner */
    .website-hero {
        background: linear-gradient(135deg, #0f172a 0%, #1e1b4b 50%, #0f172a 100%);
        border: 1px solid rgba(99, 102, 241, 0.25);
        border-radius: 16px;
        padding: 32px 36px;
        margin-bottom: 28px;
        box-shadow: 0 20px 35px -10px rgba(15, 23, 42, 0.6);
        position: relative;
        overflow: hidden;
    }
    .website-hero::before {
        content: "";
        position: absolute;
        top: -50%;
        right: -20%;
        width: 300px;
        height: 300px;
        background: radial-gradient(circle, rgba(99, 102, 241, 0.2) 0%, transparent 70%);
        border-radius: 50%;
    }
    .website-hero h1 {
        font-size: 2.3rem;
        font-weight: 800;
        letter-spacing: -0.8px;
        color: #f8fafc;
        margin: 0;
        display: flex;
        align-items: center;
        gap: 12px;
    }
    .website-hero p {
        color: #94a3b8;
        font-size: 1.05rem;
        margin: 10px 0 0 0;
        max-width: 850px;
        line-height: 1.6;
    }

    /* Metric Cards */
    .metric-card {
        background: rgba(30, 41, 59, 0.6);
        backdrop-filter: blur(12px);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 14px;
        padding: 20px 22px;
        transition: all 0.25s ease;
    }
    .metric-card:hover {
        transform: translateY(-3px);
        border-color: rgba(99, 102, 241, 0.4);
        box-shadow: 0 12px 24px -6px rgba(0, 0, 0, 0.4);
    }
    .metric-card .num {
        font-size: 2.2rem;
        font-weight: 800;
        color: #38bdf8;
        margin: 0;
        line-height: 1.1;
    }
    .metric-card .title {
        font-size: 0.82rem;
        color: #94a3b8;
        text-transform: uppercase;
        letter-spacing: 0.8px;
        margin-top: 6px;
        font-weight: 600;
    }

    /* Feature Cards */
    .feature-card {
        background: rgba(15, 23, 42, 0.7);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 12px;
        padding: 22px;
        height: 100%;
        transition: border-color 0.2s ease;
    }
    .feature-card:hover {
        border-color: rgba(129, 140, 248, 0.4);
    }
    .feature-card h4 {
        color: #f1f5f9;
        margin: 0 0 8px 0;
        font-size: 1.1rem;
    }
    .feature-card p {
        color: #94a3b8;
        font-size: 0.9rem;
        line-height: 1.5;
        margin: 0;
    }

    /* Score Banner */
    .score-badge-box {
        border-radius: 16px;
        padding: 24px;
        text-align: center;
        margin: 20px 0 28px 0;
        box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.3);
    }

    /* List items in Competency */
    .strength-item {
        background: rgba(34, 197, 94, 0.08);
        border-left: 4px solid #22c55e;
        padding: 12px 16px;
        border-radius: 8px;
        margin-bottom: 10px;
        color: #f1f5f9;
        font-size: 0.95rem;
    }
    .gap-item {
        background: rgba(239, 68, 68, 0.08);
        border-left: 4px solid #ef4444;
        padding: 12px 16px;
        border-radius: 8px;
        margin-bottom: 10px;
        color: #f1f5f9;
        font-size: 0.95rem;
    }
    .rec-item {
        background: rgba(56, 189, 248, 0.08);
        border-left: 4px solid #38bdf8;
        padding: 12px 16px;
        border-radius: 8px;
        margin-bottom: 10px;
        color: #f1f5f9;
        font-size: 0.95rem;
    }

    /* Candidate Directory Card */
    .cand-card {
        background: rgba(30, 41, 59, 0.5);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 12px;
        padding: 18px 22px;
        margin-bottom: 14px;
    }
</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------
# Backend Helper Functions
# ---------------------------------------------------------
@st.cache_data(ttl=10)
def get_system_stats():
    """Fetch live counts from FastAPI backend."""
    try:
        r = requests.get(f"{API_URL}/stats", timeout=3)
        if r.status_code == 200:
            return r.json()
    except Exception:
        pass
    return {"status": "offline", "total_resumes": 0, "total_embeddings": 0}

@st.cache_data(ttl=10)
def get_candidate_history():
    """Fetch previously evaluated resumes from PostgreSQL."""
    try:
        r = requests.get(f"{API_URL}/resumes", timeout=4)
        if r.status_code == 200:
            return r.json()
    except Exception:
        pass
    return []

def generate_report_markdown(result, resume_name, jd_name):
    """Generate clean downloadable report markdown."""
    analysis = result.get("analysis", {})
    match_pct = analysis.get("match_percentage", 0)
    strengths = analysis.get("strengths", [])
    missing = analysis.get("missing_skills", [])
    recs = analysis.get("recommendations", [])
    interview = result.get("interview_questions", "")
    roadmap = result.get("learning_roadmap", "")

    md = f"""# 📄 TalentIQ Candidate Screening Report

**Candidate Resume:** {resume_name}  
**Job Description:** {jd_name}  
**Overall Alignment Score:** {match_pct}%  
**Generated Date:** {time.strftime('%Y-%m-%d %H:%M:%S')}  

---

## 1. Executive Competency Summary
- **Match Score:** {match_pct}%
- **Verdict:** {"High Alignment (Recommended for Interview)" if match_pct >= 70 else ("Moderate Alignment (Requires Upskilling)" if match_pct >= 45 else "Low Alignment (Significant Competency Gaps)")}

### ✅ Key Strengths
"""
    for s in strengths:
        md += f"- {s}\n"

    md += "\n### ⚠️ Critical Missing Skills & Gaps\n"
    for m in missing:
        md += f"- {m}\n"

    md += "\n### 💡 Strategic Hiring Recommendations\n"
    for r in recs:
        md += f"- {r}\n"

    md += f"\n---\n\n## 2. AI-Generated Interview Kit\n\n{interview}\n"
    md += f"\n---\n\n## 3. Career & Upskilling Roadmap\n\n{roadmap}\n"
    return md

# ---------------------------------------------------------
# Sidebar Navigation & System Telemetry
# ---------------------------------------------------------
stats = get_system_stats()
is_online = stats.get("status") == "healthy"

with st.sidebar:
    st.markdown("## ⚡ **TalentIQ Pro**")
    st.caption("Enterprise Agentic Talent Intelligence")
    st.divider()

    menu = st.radio(
        "Navigation Hub",
        [
            "🏠 Overview & Hub",
            "🎯 Screening Studio",
            "⚖️ Candidate Comparison",
            "🔍 Semantic Talent Search",
            "👥 Candidate Directory",
            "⚙️ System Diagnostics"
        ],
        index=1
    )

    st.divider()

    # System Status Monitor
    st.markdown("#### 🖥️ Engine Telemetry")
    if is_online:
        st.markdown("🟢 **API Gateway:** `Online (200 OK)`")
    else:
        st.markdown(f"🔴 **API Gateway:** `Offline`\n\n*Run:* `uvicorn api.main:app --reload`")

    st.markdown(f"🐘 **PostgreSQL:** `{stats.get('total_resumes', 0)} Candidates`")
    st.markdown(f"🧠 **ChromaDB:** `{stats.get('total_embeddings', 0)} Vectors`")
    active_provider = stats.get("llm_provider", "groq")
    active_model = stats.get("active_model", "openai/gpt-oss-120b")
    st.markdown(f"⚡ **LLM:** `{active_provider} / {active_model}`")
    st.markdown(f"🧬 **Embeddings:** `{stats.get('embedding_model', 'all-MiniLM-L6-v2 (ChromaDB ONNX)')}`")

    st.divider()

    # Quick vector sync trigger
    if st.button("🔄 Sync Database to Vector Store", use_container_width=True):
        with st.spinner("Syncing PostgreSQL to ChromaDB..."):
            try:
                res = requests.post(f"{API_URL}/sync-embeddings", timeout=20)
                if res.status_code == 200:
                    data = res.json().get("result", {})
                    st.cache_data.clear()
                    st.success(f"Synced! Total vectors: {data.get('total_in_chroma', 'N/A')}")
                    time.sleep(1)
                    st.rerun()
                else:
                    st.error("Failed to sync embeddings.")
            except Exception as e:
                st.error(f"Error: {e}")

    st.caption("TalentIQ v2.2.0 • LangGraph + ChromaDB + PostgreSQL")


# ---------------------------------------------------------
# VIEW 1: OVERVIEW & HUB
# ---------------------------------------------------------
if menu == "🏠 Overview & Hub":
    st.markdown("""
    <div class="website-hero">
        <h1>⚡ TalentIQ Autonomous Talent Intelligence</h1>
        <p>
            An end-to-end recruitment intelligence system orchestrating 4 autonomous LangGraph agents. 
            Evaluate candidate profiles against job requirements, synthesize tailored interview kits, 
            design learning roadmaps, and retrieve candidates using semantic vector embeddings.
        </p>
    </div>
    """, unsafe_allow_html=True)

    # Key Metrics Bar
    m1, m2, m3, m4 = st.columns(4)
    with m1:
        st.markdown(f"""
        <div class="metric-card">
            <div class="num">{stats.get('total_resumes', 0)}</div>
            <div class="title">Resumes Evaluated</div>
        </div>
        """, unsafe_allow_html=True)
    with m2:
        st.markdown(f"""
        <div class="metric-card">
            <div class="num">{stats.get('total_embeddings', 0)}</div>
            <div class="title">Vector Embeddings</div>
        </div>
        """, unsafe_allow_html=True)
    with m3:
        st.markdown("""
        <div class="metric-card">
            <div class="num">4 Agents</div>
            <div class="title">LangGraph Pipeline</div>
        </div>
        """, unsafe_allow_html=True)
    with m4:
        st.markdown("""
        <div class="metric-card">
            <div class="num">~99%</div>
            <div class="title">Token Reduction</div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # Core Features Showcase
    st.markdown("### 🌟 Platform Capabilities")
    f1, f2, f3 = st.columns(3)
    with f1:
        st.markdown("""
        <div class="feature-card">
            <h4>🎯 Multi-Agent Screening</h4>
            <p>Runs dual-document preprocessing, compact LLM extraction, deterministic scoring, customized technical interview question creation, and career coaching roadmaps.</p>
        </div>
        """, unsafe_allow_html=True)
    with f2:
        st.markdown("""
        <div class="feature-card">
            <h4>🔍 Semantic RAG Search</h4>
            <p>Find candidates using plain natural language (e.g. <em>"Python engineer with VoIP and Docker"</em>). Dense 384-dim local ONNX vectors retrieve and rank the best fits.</p>
        </div>
        """, unsafe_allow_html=True)
    with f3:
        st.markdown("""
        <div class="feature-card">
            <h4>⚖️ Comparative Talent Studio</h4>
            <p>Benchmark candidates against identical roles. Uncover matching competencies, specific advantages, and missing requirements to make data-backed hiring decisions.</p>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # Architecture Visualizer
    st.markdown("### 🏗️ LangGraph Orchestration Flow")
    st.markdown("""
    ```mermaid
    flowchart LR
        subgraph Ingestion ["1. Document Ingestion"]
            R[Resume PDF] --> P_R["preprocess_resume()\nBudget: 1500 words"]
            J[Job Description PDF] --> P_J["preprocess_jd()\nCutoff Guides + 1200 words"]
        end

        subgraph Agents ["2. LangGraph State Machine"]
            P_R & P_J --> Parser["1. Parser Agent\n(Structured Summaries)"]
            Parser --> Scorer["2. Scorer Agent\n(Match %, Strengths, Gaps)"]
            Scorer --> Interviewer["3. Interviewer Agent\n(Custom Technical Questions)"]
            Interviewer --> Roadmap["4. Roadmap Agent\n(Career Growth Plan)"]
        end

        subgraph Storage ["3. Dual Storage"]
            Roadmap --> PG[("PostgreSQL\nCandidate History")]
            Roadmap --> CHROMA[("ChromaDB\nVector Search")]
        end
    ```
    """)


# ---------------------------------------------------------
# VIEW 2: SCREENING STUDIO (ANALYZE)
# ---------------------------------------------------------
elif menu == "🎯 Screening Studio":
    st.markdown("""
    <div class="website-hero">
        <h1>🎯 AI Screening Studio</h1>
        <p>Upload a candidate resume and target job description to trigger autonomous multi-agent analysis.</p>
    </div>
    """, unsafe_allow_html=True)

    # Document Upload Section
    col_upload_left, col_upload_right = st.columns(2)

    with col_upload_left:
        st.markdown("### 📄 Candidate Resume")
        resume_file = st.file_uploader(
            "Upload Resume (PDF)",
            type=["pdf"],
            key="studio_resume_upload",
            help="Upload the candidate's PDF resume or CV."
        )

    with col_upload_right:
        st.markdown("### 💼 Target Job Description (JD)")
        jd_file = st.file_uploader(
            "Upload Job Description (PDF)",
            type=["pdf"],
            key="studio_jd_upload",
            help="Upload target role requirements PDF."
        )

    st.markdown("<br>", unsafe_allow_html=True)
    analyze_btn = st.button("🚀 Store & Run Autonomous Screening Pipeline", use_container_width=True, type="primary")

    # Execution Handling
    if analyze_btn:
        if resume_file is None or jd_file is None:
            st.error("⚠️ Please upload both a Resume PDF and a Job Description PDF.")
            st.stop()

        files = {
            "resume": (resume_file.name, resume_file.getvalue(), "application/pdf"),
            "jd": (jd_file.name, jd_file.getvalue(), "application/pdf")
        }
        report_r_name = resume_file.name
        report_j_name = jd_file.name

        with st.status("🤖 Storing Documents & Running LangGraph Pipeline...", expanded=True) as status:
            st.write("1️⃣ **PDF Ingestion:** Extracting text & budgeting token window...")
            st.write("2️⃣ **Persistence Engine:** Saving Resume & JD in PostgreSQL and ChromaDB vectors...")
            st.write("3️⃣ **Parser Agent:** Creating structured profile & role summaries from stored records...")
            st.write("4️⃣ **Scorer Agent:** Evaluating match score, strengths & gap analysis...")
            st.write("5️⃣ **Interview Agent:** Formulating targeted technical & behavioral kit...")
            st.write("6️⃣ **Roadmap Agent:** Synthesizing personalized career acceleration guide...")

            try:
                response = requests.post(
                    f"{API_URL}/analyze",
                    files=files,
                    timeout=180
                )

                if response.status_code != 200:
                    status.update(label="❌ Pipeline Failed", state="error", expanded=True)
                    st.error(f"Error ({response.status_code}): {response.text}")
                    st.stop()

                result = response.json()
                st.session_state["last_analysis_result"] = result
                st.session_state["last_resume_name"] = report_r_name
                st.session_state["last_jd_name"] = report_j_name
                st.cache_data.clear()
                status.update(label="✅ Evaluation Completed & Indexed!", state="complete", expanded=False)

            except Exception as e:
                status.update(label="❌ Connection Error", state="error", expanded=True)
                st.error(f"Could not connect to backend at {API_URL}: {e}")
                st.stop()

    # Display Results if Available
    if "last_analysis_result" in st.session_state:
        res = st.session_state["last_analysis_result"]
        r_name = st.session_state.get("last_resume_name", "Candidate Resume")
        j_name = st.session_state.get("last_jd_name", "Job Description")

        analysis = res.get("analysis", {})
        questions = res.get("interview_questions", "")
        roadmap = res.get("learning_roadmap", "")
        match_pct = analysis.get("match_percentage", 0)

        # Dynamic Color Banner
        if match_pct >= 70:
            bg_color = "rgba(34, 197, 94, 0.12)"
            border_color = "#22c55e"
            badge_text = "Strong Fit • Highly Recommended"
        elif match_pct >= 45:
            bg_color = "rgba(234, 179, 8, 0.12)"
            border_color = "#eab308"
            badge_text = "Moderate Fit • Potential with Upskilling"
        else:
            bg_color = "rgba(239, 68, 68, 0.12)"
            border_color = "#ef4444"
            badge_text = "Low Fit • Significant Competency Gaps"

        st.markdown(f"""
        <div class="score-badge-box" style="background: {bg_color}; border: 1.5px solid {border_color};">
            <h2 style="margin: 0; font-size: 2.8rem; color: #f8fafc; font-weight: 800;">{match_pct}% Match Alignment</h2>
            <p style="margin: 6px 0 0 0; color: #cbd5e1; font-size: 1.1rem; font-weight: 600;">Verdict: {badge_text}</p>
        </div>
        """, unsafe_allow_html=True)

        telemetry = res.get("telemetry", {})
        if telemetry:
            tok = telemetry.get("token_evaluation", {})
            t_c1, t_c2, t_c3, t_c4 = st.columns(4)
            t_c1.metric("PostgreSQL ID", f"#{telemetry.get('resume_id', 'N/A')}")
            t_c2.metric("Active AI Model", telemetry.get("model_name", "Unknown"))
            t_c3.metric("Resume Tokens", f"{tok.get('evaluated_resume_tokens', 0)} tok")
            t_c4.metric("JD Tokens", f"{tok.get('evaluated_jd_tokens', 0)} tok")

        # Tabs for Structured Output
        t1, t2, t3, t4, t5 = st.tabs([
            "📊 Competency Analysis",
            "🎙️ Custom Interview Kit",
            "🛣️ Career Growth Roadmap",
            "📥 Export Report",
            "🔍 Raw Engineering Data"
        ])

        with t1:
            col_eval_left, col_eval_right = st.columns(2)

            with col_eval_left:
                st.markdown("#### ✅ Demonstrated Strengths")
                strengths = analysis.get("strengths", [])
                if strengths:
                    for s in strengths:
                        st.markdown(f'<div class="strength-item">✓ {s}</div>', unsafe_allow_html=True)
                else:
                    st.info("No explicit key strengths identified.")

            with col_eval_right:
                st.markdown("#### ⚠️ Missing Skills & Requirements")
                missing = analysis.get("missing_skills", [])
                if missing:
                    for m in missing:
                        st.markdown(f'<div class="gap-item">✗ {m}</div>', unsafe_allow_html=True)
                else:
                    st.info("No critical missing skills detected.")

            st.markdown("<br>", unsafe_allow_html=True)
            st.markdown("#### 💡 Strategic Recommendations for Hiring Decision")
            recs = analysis.get("recommendations", [])
            for r in recs:
                st.markdown(f'<div class="rec-item">💡 {r}</div>', unsafe_allow_html=True)

        with t2:
            st.markdown("### 🎙️ Custom Tailored Interview Kit")
            st.caption("Tailored technical, architectural, and behavioral questions targeted at the candidate's exact background.")
            st.markdown(questions)

        with t3:
            st.markdown("### 🛣️ Personalized Career Acceleration & Upskilling Roadmap")
            st.caption("Step-by-step career development path designed to close the identified skill gaps.")
            st.markdown(roadmap)

        with t4:
            st.markdown("### 📥 Downloadable Candidate Evaluation Report")
            st.write("Generate a formatted evaluation brief for hiring managers and interviewers:")
            report_content = generate_report_markdown(res, r_name, j_name)
            
            st.download_button(
                label="📄 Download Full Assessment Report (.md)",
                data=report_content,
                file_name=f"Assessment_{os.path.splitext(r_name)[0]}.md",
                mime="text/markdown",
                use_container_width=True
            )

            st.markdown("#### Report Preview:")
            with st.expander("View Formatted Report Preview", expanded=True):
                st.markdown(report_content)

        with t5:
            st.markdown("### 🔍 Raw Structured Pipeline Response")
            st.json(res)


# ---------------------------------------------------------
# VIEW 3: CANDIDATE COMPARISON STUDIO
# ---------------------------------------------------------
elif menu == "⚖️ Candidate Comparison":
    st.markdown("""
    <div class="website-hero">
        <h1>⚖️ Candidate Comparison Studio</h1>
        <p>Benchmark two screened candidates side-by-side to compare match scores, competency overlaps, and gap differentials.</p>
    </div>
    """, unsafe_allow_html=True)

    candidates = get_candidate_history()

    if len(candidates) < 2:
        st.info("💡 You need at least 2 evaluated candidates in the database to run a comparative analysis. Go to the Screening Studio to evaluate candidates!")
    else:
        candidate_options = {
            f"ID #{c['id']} - {os.path.basename(c.get('resume_path', 'Candidate'))} ({c.get('match_percentage', 0)}%)": c
            for c in candidates
        }

        col_c1, col_c2 = st.columns(2)
        with col_c1:
            choice_1 = st.selectbox("Select Candidate A:", list(candidate_options.keys()), index=0)
        with col_c2:
            choice_2 = st.selectbox("Select Candidate B:", list(candidate_options.keys()), index=1 if len(candidate_options) > 1 else 0)

        cand_a = candidate_options[choice_1]
        cand_b = candidate_options[choice_2]

        st.markdown("<br>", unsafe_allow_html=True)

        # Comparative Score Cards
        score_a = cand_a.get("match_percentage", 0)
        score_b = cand_b.get("match_percentage", 0)

        card_a, card_vs, card_b = st.columns([5, 1, 5])

        with card_a:
            st.markdown(f"""
            <div class="metric-card" style="text-align: center; border-color: rgba(56, 189, 248, 0.4);">
                <div class="num" style="color: #38bdf8;">{score_a}%</div>
                <div class="title" style="font-size: 1rem; color: #f1f5f9;">{os.path.basename(cand_a.get('resume_path', ''))}</div>
                <p style="color: #94a3b8; font-size: 0.85rem; margin-top: 4px;">Target JD: {os.path.basename(cand_a.get('jd_path', ''))}</p>
            </div>
            """, unsafe_allow_html=True)

        with card_vs:
            st.markdown("<h2 style='text-align: center; color: #64748b; margin-top: 25px;'>VS</h2>", unsafe_allow_html=True)

        with card_b:
            st.markdown(f"""
            <div class="metric-card" style="text-align: center; border-color: rgba(168, 85, 247, 0.4);">
                <div class="num" style="color: #c084fc;">{score_b}%</div>
                <div class="title" style="font-size: 1rem; color: #f1f5f9;">{os.path.basename(cand_b.get('resume_path', ''))}</div>
                <p style="color: #94a3b8; font-size: 0.85rem; margin-top: 4px;">Target JD: {os.path.basename(cand_b.get('jd_path', ''))}</p>
            </div>
            """, unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)

        # Comparison Grid
        col_comp_a, col_comp_b = st.columns(2)
        with col_comp_a:
            st.markdown("### 📄 Candidate A Breakdown")
            st.markdown("**Strengths:**")
            st.write(cand_a.get("strengths") or "None recorded")
            st.markdown("**Skill Gaps:**")
            st.write(cand_a.get("missing_skills") or "None recorded")

        with col_comp_b:
            st.markdown("### 📄 Candidate B Breakdown")
            st.markdown("**Strengths:**")
            st.write(cand_b.get("strengths") or "None recorded")
            st.markdown("**Skill Gaps:**")
            st.write(cand_b.get("missing_skills") or "None recorded")


# ---------------------------------------------------------
# VIEW 4: SEMANTIC TALENT SEARCH (RAG)
# ---------------------------------------------------------
elif menu == "🔍 Semantic Talent Search":
    st.markdown("""
    <div class="website-hero">
        <h1>🔍 Semantic Talent Search Engine</h1>
        <p>Query your candidate pool using natural language. ChromaDB vector retrieval + embeddings synthesize the top ranked talent.</p>
    </div>
    """, unsafe_allow_html=True)

    search_query = st.text_input(
        "Enter your candidate search prompt:",
        value=st.session_state.get("last_search_query", ""),
        placeholder="e.g. 'Looking for an AI engineer with Python and ChromaDB experience'"
    )

    if st.button("🔍 Search Talent Pool", type="primary"):
        if not search_query.strip():
            st.warning("Please enter a search prompt.")
        else:
            st.session_state["last_search_query"] = search_query
            with st.spinner("Querying ChromaDB vector space & synthesizing candidate rankings..."):
                try:
                    response = requests.post(
                        f"{API_URL}/search",
                        json={"query": search_query},
                        timeout=60
                    )
                    if response.status_code == 200:
                        ans = response.json().get("answer", "No results.")
                        st.markdown("### 🏆 AI Candidate Ranking & Fitment Analysis")
                        st.markdown(ans)
                    else:
                        st.error(f"Search failed ({response.status_code}): {response.text}")
                except Exception as e:
                    st.error(f"Search error: {e}")


# ---------------------------------------------------------
# VIEW 5: CANDIDATE DIRECTORY (POSTGRESQL)
# ---------------------------------------------------------
elif menu == "👥 Candidate Directory":
    st.markdown("""
    <div class="website-hero">
        <h1>👥 Candidate Directory & Records</h1>
        <p>Live repository of all evaluated candidates persisted in PostgreSQL (ordered latest to oldest).</p>
    </div>
    """, unsafe_allow_html=True)

    candidates = get_candidate_history()
    candidates = sorted(
        candidates,
        key=lambda c: (str(c.get("created_at", "")), int(c.get("id", 0))),
        reverse=True
    )

    if not candidates:
        st.info("No candidates recorded in the database yet. Run an evaluation in the Screening Studio to populate candidate records!")
    else:
        c_filter_text, c_min_score = st.columns([3, 1])
        with c_filter_text:
            filter_text = st.text_input("🔍 Filter by filename or keyword:", "")
        with c_min_score:
            min_score = st.slider("Minimum Match %", 0, 100, 0)

        filtered = [
            c for c in candidates
            if (min_score <= c.get("match_percentage", 0)) and (
                filter_text.lower() in str(c.get("resume_path", "")).lower()
                or filter_text.lower() in str(c.get("strengths", "")).lower()
                or filter_text.lower() in str(c.get("missing_skills", "")).lower()
            )
        ]

        st.caption(f"Showing **{len(filtered)}** of **{len(candidates)}** candidate records")

        for cand in filtered:
            score = cand.get("match_percentage", 0)
            badge_color = "#4ade80" if score >= 70 else ("#facc15" if score >= 45 else "#f87171")

            with st.container():
                st.markdown(f"""
                <div class="cand-card">
                    <div style="display: flex; justify-content: space-between; align-items: center;">
                        <div>
                            <h4 style="margin: 0; color: #f8fafc;">📄 #{cand.get('id', '')} — {os.path.basename(str(cand.get('resume_path', 'Unknown')))}</h4>
                            <p style="margin: 4px 0 0 0; color: #94a3b8; font-size: 0.85rem;">
                                Evaluated on: {cand.get('created_at', 'Recently')} • Against JD: <code>{os.path.basename(str(cand.get('jd_path', '')))}</code>
                            </p>
                        </div>
                        <div style="font-size: 1.6rem; font-weight: 800; color: {badge_color};">
                            {score}%
                        </div>
                    </div>
                </div>
                """, unsafe_allow_html=True)

                with st.expander("View Competency Breakdown"):
                    c_col1, c_col2 = st.columns(2)
                    with c_col1:
                        st.markdown("**✅ Strengths:**")
                        st.write(cand.get("strengths") or "None recorded")
                    with c_col2:
                        st.markdown("**⚠️ Missing Skills:**")
                        st.write(cand.get("missing_skills") or "None recorded")

                st.markdown("<br>", unsafe_allow_html=True)


# ---------------------------------------------------------
# VIEW 6: SYSTEM DIAGNOSTICS & SYNC
# ---------------------------------------------------------
elif menu == "⚙️ System Diagnostics":
    st.markdown("""
    <div class="website-hero">
        <h1>⚙️ System Diagnostics & Control</h1>
        <p>Verify active service endpoints, trigger database re-indexing, and review configurations.</p>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("### 🔌 Active Backend Connection")
    st.code(f"API_URL = {API_URL}", language="python")

    c_ping, c_sync = st.columns(2)
    with c_ping:
        if st.button("🧪 Ping Backend Health Endpoint", use_container_width=True):
            try:
                r = requests.get(f"{API_URL}/health", timeout=5)
                if r.status_code == 200:
                    st.success(f"Backend is Healthy! Details: `{r.json()}`")
                else:
                    st.warning(f"Backend returned status {r.status_code}")
            except Exception as e:
                st.error(f"Connection failed: {e}")

    with c_sync:
        if st.button("📥 Trigger Full Vector DB Sync", use_container_width=True):
            with st.spinner("Syncing resumes..."):
                try:
                    r = requests.post(f"{API_URL}/sync-embeddings", timeout=20)
                    if r.status_code == 200:
                        st.success(f"Sync complete! Details: `{r.json()}`")
                    else:
                        st.error(f"Sync failed: {r.text}")
                except Exception as e:
                    st.error(f"Error: {e}")

    st.divider()

    st.markdown("### 📋 Environment Variables Check")
    st.markdown("""
    | Variable | Purpose | Expected Value |
    | :--- | :--- | :--- |
    | `API_URL` | Frontend to Backend Gateway | `http://127.0.0.1:8000` |
    | `LLM_PROVIDER` | Inference Engine | `groq` (or `ollama`) |
    | `MODEL_NAME` | Active LLM Model | `llama-3.3-70b-versatile` or `openai/gpt-oss-120b` |
    | `EMBEDDING_PROVIDER` | Vector Embeddings | `onnx` (ChromaDB `all-MiniLM-L6-v2`) |
    | `DB_HOST` | Relational Database Host | `localhost` (or `postgres` in Docker) |
    """)

    st.divider()

    st.markdown("### 🚀 Quick Start Commands")
    st.code("""
# 1. Start the FastAPI backend
uvicorn api.main:app --reload --port 8000

# 2. Start the Streamlit frontend
streamlit run app.py
    """, language="bash")
