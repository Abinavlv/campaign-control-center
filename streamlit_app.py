import streamlit as st
import requests

# ──────────────────────────────────────────
# PAGE CONFIG
# ──────────────────────────────────────────
st.set_page_config(
    page_title="Campaign Control Center",
    page_icon="🚀",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ──────────────────────────────────────────
# SESSION STATE INIT
# ──────────────────────────────────────────
for key in ["analysis_result", "execution_plan", "qa_result", "tickets_result", "final_payload"]:
    if key not in st.session_state:
        st.session_state[key] = None

# ──────────────────────────────────────────
# PIPELINE STATUS COMPUTATION
# ──────────────────────────────────────────
s1_done = st.session_state["analysis_result"] is not None
s2_done = st.session_state["execution_plan"] is not None
s3_done = st.session_state["qa_result"] is not None
s4_done = st.session_state["tickets_result"] is not None

# Determine current active step (first incomplete step that is unlocked)
if not s1_done:
    active_step = 1
elif not s2_done:
    active_step = 2
elif not s3_done:
    active_step = 3
elif not s4_done:
    active_step = 4
else:
    active_step = 5  # all done

completed_count = sum([s1_done, s2_done, s3_done, s4_done])

# ──────────────────────────────────────────
# CUSTOM CSS — Professional Workflow Theme
# ──────────────────────────────────────────
st.markdown("""
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
<style>
    /* ── Global ── */
    .stApp {
        background: linear-gradient(180deg, #f6f9fc 0%, #ffffff 100%);
        font-family: 'Inter', sans-serif;
    }
    .stMarkdown, .stText, p, span, label { color: #1a1a2e; }
    h1, h2, h3, h4, h5, h6 { color: #1a1a2e !important; font-family: 'Inter', sans-serif; }

    .block-container {
        padding-top: 1.5rem;
        padding-bottom: 2rem;
        max-width: 1200px;
    }

    /* ── Progress Bar ── */
    .progress-container {
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding: 20px 32px;
        background: linear-gradient(135deg, #ffffff 0%, #f0f6ff 100%);
        border-radius: 16px;
        margin-bottom: 28px;
        box-shadow: 0 2px 12px rgba(77, 166, 255, 0.08);
        border: 1px solid #e8f0fe;
        position: relative;
    }
    .progress-step {
        display: flex;
        flex-direction: column;
        align-items: center;
        flex: 1;
        position: relative;
        z-index: 2;
    }
    .step-circle {
        width: 44px;
        height: 44px;
        border-radius: 50%;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 1.1rem;
        font-weight: 700;
        margin-bottom: 8px;
        transition: all 0.3s ease;
        border: 3px solid transparent;
    }
    .step-completed .step-circle {
        background: linear-gradient(135deg, #22c55e, #16a34a);
        color: white;
        box-shadow: 0 4px 14px rgba(34, 197, 94, 0.3);
    }
    .step-active .step-circle {
        background: linear-gradient(135deg, #4DA6FF, #2563eb);
        color: white;
        box-shadow: 0 4px 14px rgba(77, 166, 255, 0.4);
        animation: pulse-ring 2s ease-in-out infinite;
    }
    .step-locked .step-circle {
        background: #e5e7eb;
        color: #9ca3af;
    }
    @keyframes pulse-ring {
        0%, 100% { box-shadow: 0 4px 14px rgba(77, 166, 255, 0.4); }
        50% { box-shadow: 0 4px 24px rgba(77, 166, 255, 0.7); }
    }
    .step-label {
        font-size: 0.78rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }
    .step-completed .step-label { color: #16a34a; }
    .step-active .step-label { color: #2563eb; }
    .step-locked .step-label { color: #9ca3af; }

    /* Connector lines */
    .step-connector {
        flex: 1;
        height: 3px;
        margin: 0 -8px;
        margin-bottom: 24px;
        border-radius: 2px;
        z-index: 1;
    }
    .connector-done { background: linear-gradient(90deg, #22c55e, #16a34a); }
    .connector-pending { background: #e5e7eb; }

    /* ── Step Cards ── */
    .step-card {
        background: #ffffff;
        border-radius: 14px;
        padding: 28px;
        margin-bottom: 20px;
        border: 1px solid #e8f0fe;
        box-shadow: 0 2px 12px rgba(0, 0, 0, 0.04);
        transition: all 0.25s ease;
    }
    .step-card:hover {
        box-shadow: 0 6px 20px rgba(0, 0, 0, 0.07);
    }
    .step-card-active {
        border-left: 4px solid #4DA6FF;
        box-shadow: 0 4px 20px rgba(77, 166, 255, 0.1);
    }
    .step-card-completed {
        border-left: 4px solid #22c55e;
    }
    .step-card-locked {
        border-left: 4px solid #e5e7eb;
        opacity: 0.6;
    }

    .step-card-header {
        font-size: 1.3rem;
        font-weight: 700;
        margin-bottom: 16px;
        padding-bottom: 12px;
        border-bottom: 2px solid #f1f5f9;
        display: flex;
        align-items: center;
        gap: 10px;
    }
    .step-card-completed .step-card-header { color: #16a34a; }
    .step-card-active .step-card-header { color: #2563eb; }
    .step-card-locked .step-card-header { color: #9ca3af; }

    /* ── Buttons ── */
    div.stButton > button:first-child {
        background: linear-gradient(135deg, #4DA6FF 0%, #2563eb 100%);
        color: white;
        border-radius: 10px;
        border: none;
        padding: 0.7rem 1.5rem;
        font-weight: 600;
        font-size: 0.95rem;
        width: 100%;
        transition: all 0.25s ease;
        letter-spacing: 0.3px;
    }
    div.stButton > button:first-child:hover {
        background: linear-gradient(135deg, #3b8de6 0%, #1d4ed8 100%);
        box-shadow: 0 6px 20px rgba(77, 166, 255, 0.35);
        transform: translateY(-1px);
        color: white;
    }

    /* ── Sidebar ── */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #f8fafc 0%, #f0f4f8 100%);
        border-right: 1px solid #e2e8f0;
    }
    [data-testid="stSidebar"] .stMarkdown h2,
    [data-testid="stSidebar"] .stMarkdown h3 {
        color: #1a1a2e !important;
    }

    /* ── Question Cards ── */
    .question-card {
        background-color: #f8fafc;
        border-radius: 10px;
        padding: 16px 20px;
        margin-bottom: 10px;
        border-left: 4px solid #ccc;
        transition: transform 0.15s ease;
    }
    .question-card:hover { transform: translateX(4px); }
    .question-high { border-left-color: #ef4444; }
    .question-medium { border-left-color: #f59e0b; }
    .question-low { border-left-color: #22c55e; }

    .assumption-card {
        background: linear-gradient(135deg, #f1f5f9, #e8f0fe);
        border-radius: 8px;
        padding: 12px 16px;
        margin-bottom: 8px;
        color: #475569;
        font-size: 0.92rem;
        border-left: 3px solid #4DA6FF;
    }

    /* ── Ticket Cards ── */
    .ticket-card {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 10px;
        padding: 16px 20px;
        margin-bottom: 10px;
        transition: all 0.2s ease;
    }
    .ticket-card:hover {
        box-shadow: 0 4px 16px rgba(0,0,0,0.06);
        transform: translateY(-2px);
    }
    .ticket-priority {
        display: inline-block;
        padding: 2px 10px;
        border-radius: 12px;
        font-size: 0.75rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }
    .priority-high { background: #fef2f2; color: #dc2626; }
    .priority-medium { background: #fffbeb; color: #d97706; }
    .priority-low { background: #f0fdf4; color: #16a34a; }

    /* ── Locked message ── */
    .locked-msg {
        color: #94a3b8;
        font-style: italic;
        font-size: 0.95rem;
        display: flex;
        align-items: center;
        gap: 8px;
    }
</style>
""", unsafe_allow_html=True)

# ──────────────────────────────────────────
# HEADER
# ──────────────────────────────────────────
st.markdown("""
<div style="text-align: center; margin-bottom: 8px;">
    <h1 style="margin-bottom: 4px; font-size: 2.2rem; background: linear-gradient(135deg, #1a1a2e, #4DA6FF); -webkit-background-clip: text; -webkit-text-fill-color: transparent;">
        🚀 Campaign Control Center
    </h1>
    <p style="color: #64748b; font-size: 1rem; margin-top: 0;">AI-powered marketing campaign pipeline</p>
</div>
""", unsafe_allow_html=True)

# ──────────────────────────────────────────
# PROGRESS BAR
# ──────────────────────────────────────────
step_labels = ["Brief Analysis", "Execution Plan", "QA Audit", "Ticket Generation"]
step_icons_done = ["✓", "✓", "✓", "✓"]
step_nums = ["1", "2", "3", "4"]
step_states = [
    "completed" if s1_done else ("active" if active_step == 1 else "locked"),
    "completed" if s2_done else ("active" if active_step == 2 else "locked"),
    "completed" if s3_done else ("active" if active_step == 3 else "locked"),
    "completed" if s4_done else ("active" if active_step == 4 else "locked"),
]

progress_html = '<div class="progress-container">'
for i in range(4):
    state = step_states[i]
    icon_text = step_icons_done[i] if state == "completed" else step_nums[i]
    lock_icon = "🔒" if state == "locked" else ""
    circle_content = f"✓" if state == "completed" else (f"{step_nums[i]}" if state == "active" else f"🔒")

    progress_html += f'''
    <div class="progress-step step-{state}">
        <div class="step-circle">{circle_content}</div>
        <span class="step-label">{step_labels[i]}</span>
    </div>'''
    if i < 3:
        conn_class = "connector-done" if step_states[i] == "completed" else "connector-pending"
        progress_html += f'<div class="step-connector {conn_class}"></div>'

progress_html += '</div>'
st.markdown(progress_html, unsafe_allow_html=True)

# ──────────────────────────────────────────
# SIDEBAR
# ──────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div style="text-align: center; padding: 8px 0 16px 0;">
        <h2 style="margin: 0; font-size: 1.3rem;">📝 Campaign Inputs</h2>
        <p style="color: #64748b; font-size: 0.85rem; margin-top: 4px;">Provide the core details of your campaign</p>
    </div>
    """, unsafe_allow_html=True)

    uploaded_file = st.file_uploader("Upload Document (Optional)", type=["txt"])

    objective = st.text_area("Objective", placeholder="e.g. Increase brand awareness...")
    target_audience = st.text_area("Target Audience", placeholder="e.g. Gen Z, US based...")
    budget = st.number_input("Budget ($)", min_value=1.0, value=10000.0, step=1000.0)
    channels_input = st.text_input("Channels (comma-separated)", placeholder="Instagram, TikTok...")
    timeline = st.text_input("Timeline", placeholder="e.g. 3 months")

    additional_context = st.text_area(
        "Additional Context",
        height=100,
        placeholder="Enter strict guidelines, brand voice rules, or other constraints..."
    )

    st.markdown("<br>", unsafe_allow_html=True)
    analyze_button = st.button("🔍 Analyze Brief")

# ==========================================
# STEP 1: Brief Analysis
# ==========================================
card_class = "step-card-completed" if s1_done else "step-card-active"
st.markdown(f'<div class="step-card {card_class}"><div class="step-card-header">{"✅" if s1_done else "⏳"} Step 1: Brief Analysis</div>', unsafe_allow_html=True)

if analyze_button:
    st.session_state["execution_plan"] = None
    st.session_state["qa_result"] = None
    st.session_state["tickets_result"] = None

    if uploaded_file is not None:
        file_content = uploaded_file.read().decode("utf-8")
        final_brief_text = file_content

        if additional_context.strip():
            final_brief_text += "\n\nAdditional Context:\n" + additional_context

        form_fields_list = []
        if objective.strip(): form_fields_list.append(f"Objective: {objective}")
        if target_audience.strip(): form_fields_list.append(f"Target Audience: {target_audience}")
        form_fields_list.append(f"Budget: {budget}")
        if channels_input.strip(): form_fields_list.append(f"Channels: {channels_input}")
        if timeline.strip(): form_fields_list.append(f"Timeline: {timeline}")

        if form_fields_list:
            final_brief_text += "\n\nStructured Inputs:\n" + "\n".join(form_fields_list)

    else:
        final_brief_text = (
            f"Objective: {objective}\n"
            f"Target Audience: {target_audience}\n"
            f"Budget: {budget}\n"
            f"Channels: {channels_input}\n"
            f"Timeline: {timeline}\n"
        )
        if additional_context.strip():
            final_brief_text += f"\nAdditional Context:\n{additional_context}"

    payload = {
        "objective": final_brief_text,
        "target_audience": "",
        "budget": 0.0,
        "channels": [],
        "timeline": ""
    }

    st.session_state["final_payload"] = payload

    with st.spinner("🔄 Analyzing Campaign Brief..."):
        try:
            response = requests.post("http://127.0.0.1:8000/api/v1/brief/analyze-brief", json=payload)
            if response.status_code == 200:
                st.session_state["analysis_result"] = response.json()
                st.rerun()
            else:
                st.error(f"API Failed: {response.status_code} - {response.text}")
        except Exception as e:
            st.error(f"Failed to connect to backend: {e}")

if not st.session_state["analysis_result"]:
    st.markdown('<p class="locked-msg">⏳ Waiting for brief analysis... Submit the brief in the sidebar to begin.</p>', unsafe_allow_html=True)
else:
    result = st.session_state["analysis_result"]

    st.markdown("#### 🤔 Clarifying Questions")
    for i, q in enumerate(result.get("clarifying_questions", [])):
        if isinstance(q, dict):
            text = q.get("question", "")
            impact = q.get("impact_level", q.get("impact", "")).lower()
            reason = q.get("reason", "")
        else:
            text = str(q)
            reason = ""
            impact = "high" if i < 3 else "medium" if i < 8 else "low"

        css_class = "question-high" if impact == "high" else "question-medium" if impact == "medium" else "question-low"
        icon = "🔴" if impact == "high" else "🟡" if impact == "medium" else "🟢"
        reason_html = f"<br/><span style='color: #64748b; font-size: 0.85em;'><em>Reason: {reason}</em></span>" if reason else ""

        st.markdown(f"""
        <div class="question-card {css_class}">
            <strong>{icon} {impact.capitalize()} Impact:</strong><br/>
            {text}
            {reason_html}
        </div>
        """, unsafe_allow_html=True)

    st.markdown("#### ⚠️ Missing Information")
    for info in result.get("missing_information", []):
        st.markdown(f"- ⚠️ {info}")

    st.markdown("#### 🧠 Assumptions Made")
    for asm in result.get("assumptions", []):
        st.markdown(f'<div class="assumption-card">{asm}</div>', unsafe_allow_html=True)

st.markdown('</div>', unsafe_allow_html=True)

# ==========================================
# STEP 2: Execution Plan Generation
# ==========================================
if s2_done:
    card_class_2 = "step-card-completed"
elif s1_done:
    card_class_2 = "step-card-active"
else:
    card_class_2 = "step-card-locked"

step2_icon = "✅" if s2_done else ("⏳" if s1_done else "🔒")
st.markdown(f'<div class="step-card {card_class_2}"><div class="step-card-header">{step2_icon} Step 2: Execution Plan Generation</div>', unsafe_allow_html=True)

if not s1_done:
    st.markdown('<p class="locked-msg">🔒 Complete Step 1 to unlock plan generation.</p>', unsafe_allow_html=True)
else:
    if not st.session_state["execution_plan"]:
        if st.button("📋 Generate Execution Plan"):
            with st.spinner("🔄 Generating Execution Plan..."):
                context_payload = {
                    "original_brief": st.session_state["final_payload"],
                    "qa_pairs": [],
                    "system_assumptions": st.session_state["analysis_result"].get("assumptions", [])
                }
                try:
                    res = requests.post("http://127.0.0.1:8000/api/v1/plan/generate-plan", json=context_payload)
                    if res.status_code == 200:
                        st.session_state["execution_plan"] = res.json()
                        st.session_state["qa_result"] = None
                        st.session_state["tickets_result"] = None
                        st.rerun()
                    else:
                        st.error(f"Failed to generate plan: {res.text}")
                except Exception as e:
                    st.error(f"Network error: {e}")

    if st.session_state["execution_plan"]:
        plan = st.session_state["execution_plan"]
        st.markdown(f"**Campaign Name:** {plan.get('campaign_name')}")
        st.markdown(f"**Strategy:** {plan.get('strategy_summary')}")

        st.markdown("#### Execution Steps:")
        for step in plan.get("steps", []):
            st.markdown(f"- **{step.get('title')}**: {step.get('description')} *(Channel: {step.get('channel')}, Timeline: {step.get('timeline')})*")

st.markdown('</div>', unsafe_allow_html=True)

# ==========================================
# STEP 3: QA Audit
# ==========================================
if s3_done:
    card_class_3 = "step-card-completed"
elif s2_done:
    card_class_3 = "step-card-active"
else:
    card_class_3 = "step-card-locked"

step3_icon = "✅" if s3_done else ("⏳" if s2_done else "🔒")
st.markdown(f'<div class="step-card {card_class_3}"><div class="step-card-header">{step3_icon} Step 3: QA Audit</div>', unsafe_allow_html=True)

if not s2_done:
    st.markdown('<p class="locked-msg">🔒 Complete Step 2 to unlock QA audit.</p>', unsafe_allow_html=True)
else:
    if not st.session_state["qa_result"]:
        if st.button("🔍 Run QA Audit"):
            with st.spinner("🔄 Auditing Plan..."):
                audit_payload = {
                    "plan": st.session_state["execution_plan"],
                    "context": {
                        "original_brief": st.session_state["final_payload"],
                        "qa_pairs": [],
                        "system_assumptions": st.session_state["analysis_result"].get("assumptions", []) if st.session_state["analysis_result"] else []
                    }
                }
                try:
                    res = requests.post("http://127.0.0.1:8000/api/v1/qa/qa-audit", json=audit_payload)
                    if res.status_code == 200:
                        st.session_state["qa_result"] = res.json()
                        st.session_state["tickets_result"] = None
                        st.rerun()
                    else:
                        st.error("Failed to audit plan.")
                except Exception as e:
                    st.error(f"Network error: {e}")

    if st.session_state["qa_result"]:
        qa = st.session_state["qa_result"]

        st.markdown("#### 🔴 Identified Risks")
        for r in qa.get("risks", []):
            st.markdown(f"- {r}")

        st.markdown("#### 🟡 Strategic Gaps")
        for g in qa.get("gaps", []):
            st.markdown(f"- {g}")

        st.markdown("#### 🟢 Recommendations")
        for rec in qa.get("recommendations", []):
            st.markdown(f"- {rec}")

st.markdown('</div>', unsafe_allow_html=True)

# ==========================================
# STEP 4: Ticket Generation
# ==========================================
if s4_done:
    card_class_4 = "step-card-completed"
elif s3_done:
    card_class_4 = "step-card-active"
else:
    card_class_4 = "step-card-locked"

step4_icon = "✅" if s4_done else ("⏳" if s3_done else "🔒")
st.markdown(f'<div class="step-card {card_class_4}"><div class="step-card-header">{step4_icon} Step 4: Ticket Generation</div>', unsafe_allow_html=True)

if not s3_done:
    st.markdown('<p class="locked-msg">🔒 Complete Step 3 to unlock ticket generation.</p>', unsafe_allow_html=True)
else:
    if not st.session_state["tickets_result"]:
        if st.button("🎟️ Generate Tickets"):
            with st.spinner("🔄 Generating Tickets..."):
                ticket_payload = {
                    "plan": st.session_state["execution_plan"],
                    "strictness": 0.5,
                    "context": {
                        "original_brief": st.session_state["final_payload"],
                        "qa_pairs": [],
                        "system_assumptions": st.session_state["analysis_result"].get("assumptions", []) if st.session_state["analysis_result"] else []
                    }
                }
                try:
                    res = requests.post("http://127.0.0.1:8000/api/v1/tickets/generate-tickets", json=ticket_payload)
                    if res.status_code == 200:
                        st.session_state["tickets_result"] = res.json()
                        st.rerun()
                    else:
                        st.error("Failed to generate tickets.")
                except Exception as e:
                    st.error(f"Network error: {e}")

    if st.session_state["tickets_result"]:
        tickets = st.session_state["tickets_result"]

        for t in tickets:
            priority = t.get('priority', 'low').lower()
            priority_class = f"priority-{priority}" if priority in ["high", "medium", "low"] else "priority-low"
            st.markdown(f"""
            <div class="ticket-card">
                <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
                    <strong style="font-size: 1.05rem;">{t.get('title')}</strong>
                    <span class="ticket-priority {priority_class}">{priority.upper()}</span>
                </div>
                <p style="color: #475569; margin: 6px 0;">{t.get('description')}</p>
                <div style="display: flex; gap: 16px; font-size: 0.85rem; color: #64748b;">
                    <span>📺 {t.get('channel')}</span>
                    <span>⏱️ {t.get('timeline')}</span>
                    <span>📌 {t.get('status')}</span>
                </div>
            </div>
            """, unsafe_allow_html=True)

st.markdown('</div>', unsafe_allow_html=True)

# ── Pipeline Complete Banner ──
if active_step == 5:
    st.markdown("""
    <div style="text-align: center; padding: 24px; margin-top: 12px; background: linear-gradient(135deg, #f0fdf4, #dcfce7); border-radius: 14px; border: 1px solid #bbf7d0;">
        <h2 style="color: #16a34a !important; margin: 0;">🎉 Pipeline Complete!</h2>
        <p style="color: #15803d; margin-top: 6px;">All 4 steps have been successfully executed. Your campaign is ready for deployment.</p>
    </div>
    """, unsafe_allow_html=True)
