
import streamlit as st
import pandas as pd
import json
from datetime import date, timedelta
from pathlib import Path

st.set_page_config(
    page_title="StrategicReach AI v2 | Board Strategy Command Centre",
    page_icon="🧭",
    layout="wide"
)

st.markdown("""
<style>
.block-container {padding-top: 1.4rem; padding-bottom: 2rem; max-width: 1280px;}
.hero {
    padding: 1.4rem 1.6rem;
    border-radius: 28px;
    background: linear-gradient(135deg, #0f172a 0%, #172554 50%, #334155 100%);
    color: white;
    margin-bottom: 1.1rem;
}
.hero h1 {font-size: 2.45rem; margin-bottom: 0.25rem; line-height: 1.1;}
.hero p {font-size: 1rem; opacity: 0.94; max-width: 1050px;}
.badge {
    display: inline-block;
    padding: 0.22rem 0.6rem;
    border-radius: 999px;
    background: #dbeafe;
    color: #1e3a8a;
    font-weight: 700;
    font-size: 0.78rem;
    margin: 0.15rem 0.2rem 0.15rem 0;
}
.card {
    padding: 1rem 1.1rem;
    border: 1px solid #e5e7eb;
    border-radius: 20px;
    background: white;
    box-shadow: 0 2px 7px rgba(15,23,42,0.06);
    margin-bottom: 0.7rem;
}
.card h3, .card h4 {margin-top: 0;}
.dark-card {
    padding: 1rem 1.1rem;
    border-radius: 20px;
    background: #0f172a;
    color: white;
    margin-bottom: 0.7rem;
}
.good-box {
    padding: 1rem 1.1rem;
    border-radius: 20px;
    background: #ecfdf5;
    border: 1px solid #a7f3d0;
}
.warn-box {
    padding: 1rem 1.1rem;
    border-radius: 20px;
    background: #fffbeb;
    border: 1px solid #fde68a;
}
.bad-box {
    padding: 1rem 1.1rem;
    border-radius: 20px;
    background: #fef2f2;
    border: 1px solid #fecaca;
}
.small-muted {color:#6b7280; font-size:0.87rem;}
.step {
    padding: 0.75rem 0.9rem;
    border-left: 5px solid #2563eb;
    background: #f8fafc;
    border-radius: 12px;
    margin-bottom: 0.45rem;
}
</style>
""", unsafe_allow_html=True)

@st.cache_data
def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

KB = load_json("knowledge_base.json")
AUD = load_json("audience_knowledge.json")
CAM = load_json("campaign_playbooks.json")

ROLES = {
    "Board": "Approve priorities, risk, message architecture and performance logic.",
    "Marketing": "Design campaign direction, content, channel sequence and measurement.",
    "Membership": "Strengthen conversion, renewal nudges and member-value pathways.",
    "University partner": "Frame institutional collaboration and student pathways."
}
CHANNELS = ["LinkedIn", "Email", "Webinar", "Newsletter", "University partner outreach", "Direct invitation", "Executive briefing", "Website landing page"]
PRIORITIES = ["Awareness", "Engagement", "Conversion", "Retention", "Partnership", "Certification"]

def analyse_csv(uploaded):
    signal = {"has_data": False, "rows": 0, "engagement_rate": 0.035, "conversion_rate": 0.12, "contains_pii": False, "summary": "No CSV uploaded. Using model baseline assumptions."}
    df = None
    if uploaded is None:
        return signal, df
    try:
        df = pd.read_csv(uploaded)
        cols = {c.lower(): c for c in df.columns}
        signal["has_data"] = True
        signal["rows"] = len(df)
        pii_terms = ["email", "name", "phone", "mobile", "address"]
        signal["contains_pii"] = any(any(term in c for term in pii_terms) for c in cols)
        if "engagement_rate" in cols:
            signal["engagement_rate"] = float(pd.to_numeric(df[cols["engagement_rate"]], errors="coerce").fillna(0).mean())
        elif "impressions" in cols and "engagements" in cols:
            imp = pd.to_numeric(df[cols["impressions"]], errors="coerce").replace(0, pd.NA)
            eng = pd.to_numeric(df[cols["engagements"]], errors="coerce")
            signal["engagement_rate"] = float((eng / imp).fillna(0).mean())
        if "clicks" in cols and "registrations" in cols:
            clicks = pd.to_numeric(df[cols["clicks"]], errors="coerce").sum()
            regs = pd.to_numeric(df[cols["registrations"]], errors="coerce").sum()
            signal["conversion_rate"] = float(regs / clicks) if clicks else 0.12
        signal["summary"] = f"{signal['rows']} rows uploaded. Engagement estimate: {signal['engagement_rate']:.2%}. Conversion proxy: {signal['conversion_rate']:.2%}. PII flag: {signal['contains_pii']}."
    except Exception as e:
        signal["summary"] = f"Could not read CSV: {e}"
    return signal, df

def layer_scores(audience, campaign, channel, priority, data_sensitivity, external, review, signal):
    aud = AUD[audience]
    camp = CAM[campaign]
    systems = 14
    systems_notes = []
    if priority in ["Engagement", "Conversion", "Retention", "Partnership"]:
        systems += 4; systems_notes.append("Priority moves the audience through a system, not only awareness.")
    if channel in aud["channels"]:
        systems += 4; systems_notes.append("Channel fits the audience journey.")
    if signal["conversion_rate"] < 0.25:
        systems += 2; systems_notes.append("Conversion gap can be targeted through follow-up.")
    systems = min(systems, 25)

    marketing = 14
    marketing_notes = []
    if audience in camp["best_for"]:
        marketing += 5; marketing_notes.append("Campaign is strongly matched to the selected audience.")
    if channel in aud["channels"]:
        marketing += 3; marketing_notes.append("Channel-market fit is strong.")
    if priority in ["Conversion", "Certification", "Partnership"]:
        marketing += 2; marketing_notes.append("CTA is action-oriented.")
    if camp["metric"] not in ["likes", "views"]:
        marketing += 1; marketing_notes.append("Metric is outcome-focused.")
    marketing = min(marketing, 25)

    association = 15
    association_notes = []
    if any(w in camp["objective"].lower() for w in ["student", "member", "professional", "certification", "partnership"]):
        association += 4; association_notes.append("Supports association growth logic.")
    if audience in ["University students", "Academic and university partners", "Emerging strategy professionals"]:
        association += 3; association_notes.append("Builds future pipeline or community relevance.")
    if any(w in aud["value"].lower() for w in ["community", "professional", "certification", "pathway"]):
        association += 2; association_notes.append("Creates repeated value and professional identity.")
    association = min(association, 25)

    governance = 21
    gov_notes = []
    hard_stop = False
    if data_sensitivity == "Personal/member-sensitive data":
        governance -= 7; gov_notes.append("Sensitive data requires approved routing and stronger controls.")
    if signal["contains_pii"]:
        governance -= 8; hard_stop = True; gov_notes.append("Uploaded file appears to contain personal identifiers.")
    if external and not review:
        governance = min(governance, 11); hard_stop = True; gov_notes.append("External release without human approval is not acceptable.")
    if external:
        governance -= 2; gov_notes.append("External output needs tone, claims and privacy review.")
    if "Certification" in campaign:
        governance -= 1; gov_notes.append("Certification wording must avoid unverified accreditation claims.")
    governance = max(governance, 0)

    rows = [
        {"Layer": "Systems Intelligence", "Score": systems, "Status": status(systems), "Rationale": " ".join(systems_notes) or "System pathway is acceptable.", "Check": "Leverage point and journey flow"},
        {"Layer": "Marketing Strategy", "Score": marketing, "Status": status(marketing), "Rationale": " ".join(marketing_notes) or "Marketing fit is acceptable.", "Check": "Audience-offer-channel-CTA fit"},
        {"Layer": "Association Growth", "Score": association, "Status": status(association), "Rationale": " ".join(association_notes) or "Association relevance is acceptable.", "Check": "Member value and repeatability"},
        {"Layer": "Governance and Trust", "Score": governance, "Status": "Hard stop" if hard_stop else status(governance), "Rationale": " ".join(gov_notes) or "Governance controls are adequate.", "Check": "Privacy, claims, approval and release readiness"},
    ]
    df = pd.DataFrame(rows)
    total = int(df["Score"].sum())
    weakest = df.sort_values("Score").iloc[0]["Layer"]
    strongest = df.sort_values("Score", ascending=False).iloc[0]["Layer"]
    if hard_stop or governance < 14:
        verdict = "BLOCK EXTERNAL RELEASE"; decision = "Governance controls must be fixed before external use."; klass = "bad-box"
    elif total >= 85:
        verdict = "APPROVE FOR HUMAN REVIEW"; decision = "Proceed to human reviewer approval and controlled release."; klass = "good-box"
    elif total >= 75:
        verdict = "REVISE THEN REVIEW"; decision = "Viable direction, but weakest layer needs improvement."; klass = "warn-box"
    elif total >= 65:
        verdict = "REWORK STRATEGY"; decision = "Strategic concept needs stronger fit before review."; klass = "warn-box"
    else:
        verdict = "REBUILD"; decision = "Campaign is not coherent enough to proceed."; klass = "bad-box"
    return df, {"score": total, "weakest": weakest, "strongest": strongest, "verdict": verdict, "decision": decision, "klass": klass}

def status(score):
    if score >= 21: return "Strong"
    if score >= 17: return "Acceptable"
    if score >= 14: return "Needs control"
    return "Weak"

def score_campaign(audience, campaign, channel, priority, data_sensitivity, external, review, signal):
    df, v = layer_scores(audience, campaign, channel, priority, data_sensitivity, external, review, signal)
    return v["score"], v["verdict"], df.sort_values("Score").iloc[0]["Layer"]

def scenario_battle(audience, channel, priority, data_sensitivity, external, review, signal):
    rows = []
    for c in CAM:
        score, verdict, weak = score_campaign(audience, c, channel, priority, data_sensitivity, external, review, signal)
        rows.append({
            "Scenario": c,
            "Score": score,
            "Verdict": verdict,
            "Best fit": "Primary" if audience in CAM[c]["best_for"] else "Secondary",
            "Risk / Weakest layer": weak,
            "Why it matters": CAM[c]["why_next"]
        })
    return pd.DataFrame(rows).sort_values(["Score", "Best fit"], ascending=[False, True])

def recommend(df):
    safe = df[~df["Verdict"].str.contains("BLOCK|REBUILD", regex=True)]
    if safe.empty:
        return df.iloc[0]
    return safe.iloc[0]

def build_brief(role, audience, campaign, channel, priority, start, timeframe):
    aud = AUD[audience]; camp = CAM[campaign]
    return {
        "Role mode": role,
        "Audience": audience,
        "Recommended campaign": campaign,
        "Strategic priority": priority,
        "Objective": camp["objective"],
        "Offer": camp["offer"],
        "Audience job-to-be-done": aud["job"],
        "Value proposition": aud["value"],
        "Channel": channel,
        "CTA": camp["cta"],
        "Metric": camp["metric"],
        "Journey": aud["journey"],
        "Impact": aud["impact"],
        "Risk to control": aud["risk"],
        "Start": start.isoformat(),
        "Timeframe": timeframe
    }

def outputs(brief):
    linkedin = f"""IASP Australia can strengthen its national strategy community by supporting {brief['Audience'].lower()} with a clearer pathway into strategic capability.

The need: {brief['Audience job-to-be-done']}

The proposed campaign: {brief['Recommended campaign']}

The value: {brief['Value proposition']}

This is designed to move people through a clear journey:
{brief['Journey']}

Next step: {brief['CTA']}

#IASPAustralia #Strategy #StrategicThinking #ProfessionalDevelopment #AI"""

    email = f"""Subject: {brief['Offer']} | IASP Australia

Dear [First Name],

IASP Australia is developing a focused pathway for {brief['Audience'].lower()} through the {brief['Recommended campaign']}.

Why this matters:
{brief['Audience job-to-be-done']}

What this provides:
{brief['Value proposition']}

Next step:
{brief['CTA']}

This campaign is designed to support measurable progress through:
{brief['Journey']}

Kind regards,
IASP Australia"""

    landing = {
        "Headline": brief["Offer"].title(),
        "Subheadline": f"A practical pathway for {brief['Audience'].lower()} to engage with IASP Australia's strategy community.",
        "Primary CTA": brief["CTA"],
        "Trust message": "AI-assisted draft. Human review, claims control and privacy checks required before publication.",
        "Proof points": ["Professional strategy community", "Clear next step", "Measurable engagement pathway"]
    }
    return linkedin, email, landing

def action_calendar(brief):
    start = date.fromisoformat(brief["Start"])
    rows = [
        {"Week": "Week 1", "Date": start.isoformat(), "Action": "Approve board brief, claims and message architecture", "Output": "Approved campaign decision"},
        {"Week": "Week 2", "Date": (start + timedelta(days=7)).isoformat(), "Action": f"Launch {brief['Channel']} first-touch campaign", "Output": "Awareness and engagement"},
        {"Week": "Week 3", "Date": (start + timedelta(days=14)).isoformat(), "Action": "Run conversion event, briefing or partner follow-up", "Output": brief["CTA"]},
        {"Week": "Week 4", "Date": (start + timedelta(days=21)).isoformat(), "Action": "Review scorecard and improve next cycle", "Output": "Board dashboard narrative"}
    ]
    return pd.DataFrame(rows)

def metrics(brief, signal, verdict):
    return pd.DataFrame([
        {"KPI": "Triangulation score", "Current": f"{verdict['score']}/100", "Target": "85+ for priority campaigns"},
        {"KPI": "Release verdict", "Current": verdict["verdict"], "Target": "Approve for human review"},
        {"KPI": "Engagement quality", "Current": f"{signal['engagement_rate']:.2%}", "Target": "10–20% lift"},
        {"KPI": brief["Metric"], "Current": f"{signal['conversion_rate']:.2%} proxy", "Target": "5–10% lift"},
        {"KPI": "Workflow efficiency", "Current": "Manual baseline", "Target": "40–60% faster brief-to-plan cycle"},
        {"KPI": "Adoption", "Current": "Pilot users", "Target": "3–5 weekly active users"}
    ])

def evidence_frame():
    rows = []
    for p in KB["design_principles"]:
        rows.append({"Evidence logic": p, "Application": "Used in scoring, governance and output design"})
    return pd.DataFrame(rows)

def board_brief_md(brief, verdict, score_df, scenario_df, metric_df, cal_df, linkedin, email, landing):
    def md(df):
        cols = list(df.columns)
        out = ["| " + " | ".join(cols) + " |", "| " + " | ".join(["---"]*len(cols)) + " |"]
        for _, r in df.iterrows():
            out.append("| " + " | ".join(str(r[c]).replace("|","\\|").replace("\n"," ") for c in cols) + " |")
        return "\n".join(out)

    parts = ["# StrategicReach AI v2: One-Page Board Brief", ""]
    parts += [f"**Verdict:** {verdict['verdict']}", f"**Score:** {verdict['score']}/100", f"**Decision:** {verdict['decision']}", f"**Weakest layer:** {verdict['weakest']}", ""]
    parts.append("## Recommended strategy")
    for k, v in brief.items():
        parts.append(f"**{k}:** {v}")
    parts += ["", "## Hidden expert checks", md(score_df), "", "## Scenario battle", md(scenario_df), "", "## KPI dashboard", md(metric_df), "", "## Four-week action plan", md(cal_df), ""]
    parts += ["## LinkedIn draft", linkedin, "", "## Email draft", email, "", "## Landing page copy", json.dumps(landing, indent=2), ""]
    parts.append("## Human approval gate")
    for s in KB["approval_gate"]:
        parts.append(f"- {s}")
    return "\n".join(parts)

# UI
st.markdown("""
<div class="hero">
<h1>🧭 StrategicReach AI v2</h1>
<p><strong>Board Strategy Command Centre for IASP Australia.</strong> This version starts with a recommendation, battles scenarios, runs hidden expert checks, applies a human approval gate, and exports a board-ready brief.</p>
<span class="badge">Scenario Battle</span>
<span class="badge">Hidden Expert Layers</span>
<span class="badge">Human Approval Gate</span>
<span class="badge">Board Brief Export</span>
</div>
""", unsafe_allow_html=True)

with st.sidebar:
    st.header("Command input")
    role = st.selectbox("Role mode", list(ROLES.keys()), index=1)
    audience = st.selectbox("Audience", list(AUD.keys()), index=0)
    campaign = st.selectbox("Initial campaign idea", list(CAM.keys()), index=0)
    channel = st.selectbox("Primary channel", ["LinkedIn", "Email", "Webinar", "Newsletter", "University partner outreach", "Direct invitation", "Executive briefing", "Website landing page"], index=0)
    priority = st.selectbox("Strategic priority", ["Awareness", "Engagement", "Conversion", "Retention", "Partnership", "Certification"], index=2)
    start = st.date_input("Start date", date.today())
    timeframe = st.selectbox("Timeframe", ["4 weeks", "8 weeks", "12 weeks"], index=0)
    st.divider()
    st.header("Governance gate")
    data_sensitivity = st.selectbox("Data sensitivity", ["No personal data", "Aggregated operational data", "Personal/member-sensitive data"], index=1)
    external = st.checkbox("External-facing output", value=True)
    review = st.checkbox("Human approval gate confirmed", value=True)
    uploaded = st.file_uploader("Upload operational CSV", type=["csv"])
    run = st.button("Run Board Strategy Command", type="primary", use_container_width=True)

signal, uploaded_df = analyse_csv(uploaded)

if not run:
    st.subheader("What should IASP Australia do next?")
    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown('<div class="card"><h3>1. Choose the audience</h3><p>Select who IASP Australia needs to move: students, members, executives, consultants or partners.</p></div>', unsafe_allow_html=True)
    with c2:
        st.markdown('<div class="card"><h3>2. Battle the scenarios</h3><p>The model compares campaign options and recommends the strongest pathway.</p></div>', unsafe_allow_html=True)
    with c3:
        st.markdown('<div class="card"><h3>3. Export the board brief</h3><p>Generate a one-page decision brief with outputs, checks, KPI logic and approval gate.</p></div>', unsafe_allow_html=True)

    st.markdown('<div class="dark-card"><h3>Best demo setup</h3><p>Use Campaign mode, University students, Future Strategist Pathway, LinkedIn, Conversion, aggregated data, external-facing output, and human approval confirmed. Upload the sample CSV, then run the command.</p></div>', unsafe_allow_html=True)
    st.subheader("Command centre flow")
    st.dataframe(pd.DataFrame([
        {"Stage": "Input", "What happens": "Role, audience, campaign, channel, priority and governance settings"},
        {"Stage": "Scenario Battle", "What happens": "All campaign playbooks are scored and compared"},
        {"Stage": "Hidden Checks", "What happens": "Systems, marketing, association and governance layers cross-check the recommendation"},
        {"Stage": "Recommendation", "What happens": "The model selects the strongest next strategy and explains why"},
        {"Stage": "Board Brief", "What happens": "The app exports an executive-ready decision report"}
    ]), use_container_width=True, hide_index=True)

else:
    scenario_df = scenario_battle(audience, channel, priority, data_sensitivity, external, review, signal)
    winner = recommend(scenario_df)
    selected_campaign = winner["Scenario"]

    score_df, verdict = layer_scores(audience, selected_campaign, channel, priority, data_sensitivity, external, review, signal)
    brief = build_brief(role, audience, selected_campaign, channel, priority, start, timeframe)
    linkedin, email, landing = outputs(brief)
    cal_df = action_calendar(brief)
    metric_df = metrics(brief, signal, verdict)
    evidence_df = evidence_frame()
    board_md = board_brief_md(brief, verdict, score_df, scenario_df, metric_df, cal_df, linkedin, email, landing)

    st.subheader("Recommended strategy")
    d1, d2, d3, d4 = st.columns(4)
    d1.metric("Recommended campaign", selected_campaign)
    d2.metric("Triangulation score", f"{verdict['score']}/100")
    d3.metric("Verdict", verdict["verdict"])
    d4.metric("Control focus", verdict["weakest"])

    st.markdown(f'<div class="{verdict["klass"]}"><h3>{verdict["verdict"]}</h3><p>{verdict["decision"]}</p><p><strong>Why this recommendation:</strong> {CAM[selected_campaign]["why_next"]}</p></div>', unsafe_allow_html=True)
    st.caption(f"Operational signal: {signal['summary']}")

    st.subheader("Scenario Battle")
    st.dataframe(scenario_df, use_container_width=True, hide_index=True)

    st.subheader("Hidden expert checks")
    cols = st.columns(4)
    for i, (_, r) in enumerate(score_df.iterrows()):
        with cols[i]:
            st.markdown(f'<div class="card"><h4>{r["Layer"]}</h4><h2>{r["Score"]}/25</h2><p><strong>{r["Status"]}</strong></p><p class="small-muted">{r["Rationale"]}</p><p><em>{r["Check"]}</em></p></div>', unsafe_allow_html=True)

    st.subheader("Human approval gate")
    gate_cols = st.columns(4)
    for i, step in enumerate(KB["approval_gate"]):
        with gate_cols[i]:
            if i == 0:
                st.markdown(f'<div class="step"><strong>{i+1}. {step}</strong><br><span class="small-muted">AI output only</span></div>', unsafe_allow_html=True)
            elif i < 3:
                st.markdown(f'<div class="step"><strong>{i+1}. {step}</strong><br><span class="small-muted">Reviewer control</span></div>', unsafe_allow_html=True)
            else:
                st.markdown(f'<div class="step"><strong>{i+1}. {step}</strong><br><span class="small-muted">Release decision</span></div>', unsafe_allow_html=True)

    st.subheader("Board-ready brief")
    left, right = st.columns([1,1])
    with left:
        st.markdown("#### Decision brief")
        st.dataframe(pd.DataFrame([{"Field": k, "Value": v} for k, v in brief.items()]), use_container_width=True, hide_index=True)
        st.markdown("#### 4-week action plan")
        st.dataframe(cal_df, use_container_width=True, hide_index=True)
    with right:
        st.markdown("#### LinkedIn draft")
        st.text_area("LinkedIn", linkedin, height=230)
        st.markdown("#### Email draft")
        st.text_area("Email", email, height=230)

    st.markdown("#### Landing page copy")
    st.json(landing)

    st.subheader("Board KPI dashboard")
    st.dataframe(metric_df, use_container_width=True, hide_index=True)
    st.info("Metrics are illustrative unless operational data is uploaded. The model prioritises conversion, approval, engagement quality and workflow improvement over vanity metrics.")

    with st.expander("Evidence grounding", expanded=False):
        st.dataframe(evidence_df, use_container_width=True, hide_index=True)

    if uploaded_df is not None:
        with st.expander("Uploaded operational data preview", expanded=False):
            st.dataframe(uploaded_df.head(20), use_container_width=True)

    st.subheader("Export centre")
    e1, e2, e3, e4 = st.columns(4)
    with e1:
        st.download_button("One-page board brief", board_md, "strategicreach_v2_board_brief.md", "text/markdown", use_container_width=True)
    with e2:
        st.download_button("Scenario battle CSV", scenario_df.to_csv(index=False), "strategicreach_v2_scenarios.csv", "text/csv", use_container_width=True)
    with e3:
        st.download_button("Scorecard CSV", score_df.to_csv(index=False), "strategicreach_v2_scorecard.csv", "text/csv", use_container_width=True)
    with e4:
        package = {"recommended_campaign": selected_campaign, "verdict": verdict, "brief": brief, "scenarios": scenario_df.to_dict(orient="records"), "scorecard": score_df.to_dict(orient="records")}
        st.download_button("JSON package", json.dumps(package, indent=2), "strategicreach_v2_package.json", "application/json", use_container_width=True)

st.divider()
st.caption("StrategicReach AI v2 | Board Strategy Command Centre")
