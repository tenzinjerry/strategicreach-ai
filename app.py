
import streamlit as st
import pandas as pd
import json
from datetime import date, timedelta
import plotly.graph_objects as go
import plotly.express as px

st.set_page_config(
    page_title="StrategicReach AI v3 | Strategy OS",
    page_icon="🧭",
    layout="wide"
)

st.markdown("""
<style>
.block-container {padding-top: 1rem; padding-bottom: 2rem; max-width: 1380px;}
[data-testid="stSidebar"] {background: #0b1120;}
[data-testid="stSidebar"] * {color: #f8fafc;}
.os-hero {
    padding: 1.1rem 1.25rem;
    border-radius: 26px;
    background: radial-gradient(circle at top left, #2563eb 0%, #111827 38%, #020617 100%);
    color: white;
    border: 1px solid #334155;
    margin-bottom: 1rem;
}
.os-hero h1 {font-size: 2.35rem; margin: 0 0 0.2rem 0;}
.os-hero p {opacity: 0.92; max-width: 1100px; margin-bottom: 0.8rem;}
.chip {display:inline-block; padding:0.25rem 0.6rem; border-radius:999px; background:#dbeafe; color:#1e3a8a; font-size:0.78rem; font-weight:800; margin-right:0.25rem;}
.kpi {
    padding: 1rem;
    border-radius: 20px;
    background: #ffffff;
    border: 1px solid #dbeafe;
    box-shadow: 0 2px 8px rgba(15,23,42,0.08);
    min-height: 128px;
}
.kpi .label {font-size:0.78rem; text-transform:uppercase; letter-spacing:.03rem; color:#64748b; font-weight:800;}
.kpi .value {font-size:1.35rem; line-height:1.25; color:#0f172a; font-weight:900; margin-top:.3rem;}
.command-card {
    padding:1rem 1.1rem;
    border-radius:20px;
    background:#f8fafc;
    border:1px solid #e2e8f0;
    margin-bottom:.8rem;
}
.decision {
    padding:1.15rem 1.25rem;
    border-radius:22px;
    background:#ecfdf5;
    border:1px solid #86efac;
    color:#064e3b;
    margin:.8rem 0;
}
.decision.warn {background:#fffbeb; border-color:#fbbf24; color:#78350f;}
.decision.bad {background:#fef2f2; border-color:#fca5a5; color:#7f1d1d;}
.layer-card {
    padding:1rem;
    border-radius:20px;
    background:#ffffff;
    border:1px solid #e5e7eb;
    box-shadow: 0 2px 8px rgba(15,23,42,.07);
    min-height:260px;
}
.layer-card h4 {color:#0f172a; margin-top:0;}
.layer-card .score {font-size:2rem; color:#1d4ed8; font-weight:900;}
.layer-card p {color:#334155; font-size:.9rem;}
.memo {
    padding:1rem 1.15rem;
    border-radius:20px;
    background:#0f172a;
    color:#f8fafc;
    border:1px solid #334155;
}
.memo h3, .memo h4 {color:#ffffff;}
.memo p, .memo li {color:#e5e7eb;}
.preview {
    padding:1.05rem 1.15rem;
    border-radius:20px;
    background:white;
    border:1px solid #e2e8f0;
    box-shadow:0 2px 8px rgba(15,23,42,.06);
}
.preview h3 {color:#0f172a;}
.cta {
    display:inline-block;
    background:#2563eb;
    color:white;
    padding:.55rem .9rem;
    border-radius:999px;
    font-weight:800;
    margin:.5rem 0;
}
.gate-step {
    padding:.9rem;
    border-radius:16px;
    background:#ffffff;
    border:1px solid #dbeafe;
    border-left:5px solid #2563eb;
    min-height:96px;
}
.gate-step strong {color:#0f172a;}
.gate-step span {color:#475569; font-size:.85rem;}
</style>
""", unsafe_allow_html=True)

@st.cache_data
def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

AUD = load_json("audience_knowledge.json")
CAM = load_json("campaign_playbooks.json")
KB = load_json("knowledge_base.json")

ROLES = ["Board", "Marketing", "Membership", "University partner"]
CHANNELS = ["LinkedIn", "Email", "Webinar", "Newsletter", "University partner outreach", "Direct invitation", "Executive briefing", "Website landing page"]
PRIORITIES = ["Awareness", "Engagement", "Conversion", "Retention", "Partnership", "Certification"]

def analyse_csv(uploaded):
    signal = {"has_data": False, "rows": 0, "engagement_rate": 0.035, "conversion_rate": 0.12, "contains_pii": False, "summary": "No operational CSV uploaded. Model baseline assumptions are active."}
    df = None
    if uploaded is None:
        return signal, df
    try:
        df = pd.read_csv(uploaded)
        cols = {c.lower(): c for c in df.columns}
        signal["has_data"] = True
        signal["rows"] = len(df)
        signal["contains_pii"] = any(any(t in c for t in ["email","name","phone","mobile","address"]) for c in cols)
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
        signal["summary"] = f"{signal['rows']} rows loaded. Engagement estimate: {signal['engagement_rate']:.2%}. Conversion proxy: {signal['conversion_rate']:.2%}. PII flag: {signal['contains_pii']}."
    except Exception as e:
        signal["summary"] = f"CSV could not be read: {e}"
    return signal, df

def score_layers(audience, campaign, channel, priority, sensitivity, external, review, signal, ambition, capacity):
    aud = AUD[audience]; camp = CAM[campaign]
    systems = 13
    sys_notes = []
    if priority in ["Engagement","Conversion","Retention","Partnership"]:
        systems += 4; sys_notes.append("Priority creates movement through the engagement system.")
    if channel in aud["channels"]:
        systems += 4; sys_notes.append("Channel fits the journey.")
    if signal["conversion_rate"] < 0.25:
        systems += 2; sys_notes.append("Conversion gap can be targeted.")
    systems += int((ambition-5)/3)
    systems = max(0, min(25, systems))

    marketing = 13
    mar_notes = []
    if audience in camp["best_for"]:
        marketing += 5; mar_notes.append("Campaign fits the selected audience.")
    if channel in aud["channels"]:
        marketing += 3; mar_notes.append("Channel-market fit is strong.")
    if priority in ["Conversion","Certification","Partnership"]:
        marketing += 2; mar_notes.append("CTA is action-oriented.")
    if camp["metric"] not in ["likes", "views"]:
        marketing += 2; mar_notes.append("Metric is outcome-oriented.")
    marketing += int((ambition-5)/4)
    marketing = max(0, min(25, marketing))

    association = 14
    ass_notes = []
    if any(w in camp["objective"].lower() for w in ["student","member","professional","certification","partnership"]):
        association += 4; ass_notes.append("Supports professional association growth logic.")
    if audience in ["University students","Academic and university partners","Emerging strategy professionals"]:
        association += 3; ass_notes.append("Builds pipeline, community or institutional reach.")
    if any(w in aud["value"].lower() for w in ["community","professional","certification","pathway"]):
        association += 2; ass_notes.append("Creates repeated value.")
    association = max(0, min(25, association))

    governance = 21
    gov_notes = []
    hard = False
    if sensitivity == "Personal/member-sensitive data":
        governance -= 7; gov_notes.append("Sensitive data requires approved routing.")
    if signal["contains_pii"]:
        governance -= 8; hard = True; gov_notes.append("Uploaded data appears to include identifiers.")
    if external and not review:
        governance = min(governance, 11); hard = True; gov_notes.append("External release without human review is blocked.")
    if external:
        governance -= 2; gov_notes.append("External output requires tone, claims and privacy review.")
    if "Certification" in campaign:
        governance -= 1; gov_notes.append("Certification language requires claims control.")
    if capacity < 4:
        governance -= 2; gov_notes.append("Low execution capacity increases delivery risk.")
    governance = max(0, min(25, governance))

    rows = [
        {"Layer":"Systems Intelligence","Score":systems,"Status":status(systems),"Rationale":" ".join(sys_notes) or "System pathway is acceptable.","Check":"Leverage, journey and bottlenecks"},
        {"Layer":"Marketing Strategy","Score":marketing,"Status":status(marketing),"Rationale":" ".join(mar_notes) or "Marketing fit is acceptable.","Check":"Audience, offer, channel and CTA"},
        {"Layer":"Association Growth","Score":association,"Status":status(association),"Rationale":" ".join(ass_notes) or "Association fit is acceptable.","Check":"Member value and repeatability"},
        {"Layer":"Governance and Trust","Score":governance,"Status":"Hard stop" if hard else status(governance),"Rationale":" ".join(gov_notes) or "Governance controls are adequate.","Check":"Privacy, claims and approval"}
    ]
    df = pd.DataFrame(rows)
    total = int(df["Score"].sum())
    if hard or governance < 14:
        verdict = "BLOCK EXTERNAL RELEASE"; decision = "Fix governance controls before external use."; kind = "bad"
    elif total >= 85:
        verdict = "APPROVE FOR HUMAN REVIEW"; decision = "Proceed to reviewer approval and controlled release."; kind = "good"
    elif total >= 75:
        verdict = "REVISE THEN REVIEW"; decision = "Viable, but improve the weakest layer before release."; kind = "warn"
    elif total >= 65:
        verdict = "REWORK STRATEGY"; decision = "Strengthen campaign fit before review."; kind = "warn"
    else:
        verdict = "REBUILD"; decision = "Campaign is not coherent enough to proceed."; kind = "bad"
    return df, {"score": total, "verdict": verdict, "decision": decision, "kind": kind, "weakest": df.sort_values("Score").iloc[0]["Layer"], "strongest": df.sort_values("Score", ascending=False).iloc[0]["Layer"]}

def status(score):
    if score >= 21: return "Strong"
    if score >= 17: return "Acceptable"
    if score >= 14: return "Needs control"
    return "Weak"

def scenario_battle(audience, channel, priority, sensitivity, external, review, signal, ambition, capacity):
    rows = []
    for c in CAM:
        df, v = score_layers(audience, c, channel, priority, sensitivity, external, review, signal, ambition, capacity)
        rows.append({"Scenario":c, "Score":v["score"], "Verdict":v["verdict"], "Fit":"Primary" if audience in CAM[c]["best_for"] else "Secondary", "Control focus":v["weakest"], "Strategic reason":CAM[c]["innovation"]})
    return pd.DataFrame(rows).sort_values("Score", ascending=False)

def build_brief(role, audience, campaign, channel, priority, start, timeframe):
    aud = AUD[audience]; camp = CAM[campaign]
    return {
        "Role": role,
        "Audience": audience,
        "Campaign": campaign,
        "Priority": priority,
        "Objective": camp["objective"],
        "Offer": camp["offer"],
        "Audience need": aud["need"],
        "Value": aud["value"],
        "Channel": channel,
        "CTA": camp["cta"],
        "Metric": camp["metric"],
        "Journey": " → ".join(aud["journey"]),
        "Impact": aud["impact"],
        "Risk": aud["risk"],
        "Tone": aud["tone"],
        "Start": start.isoformat(),
        "Timeframe": timeframe
    }

def drafts(brief):
    linkedin = f"""IASP Australia can strengthen its national strategy community by supporting {brief['Audience'].lower()} with a clearer pathway into strategic capability.

The need: {brief['Audience need']}

The campaign: {brief['Campaign']}

The value: {brief['Value']}

Journey:
{brief['Journey']}

Next step: {brief['CTA']}

#IASPAustralia #Strategy #StrategicThinking #ProfessionalDevelopment #AI"""
    email = f"""Subject: {brief['Offer']} | IASP Australia

Dear [First Name],

IASP Australia is developing a focused pathway for {brief['Audience'].lower()} through the {brief['Campaign']}.

Why this matters:
{brief['Audience need']}

What this provides:
{brief['Value']}

Next step:
{brief['CTA']}

Kind regards,
IASP Australia"""
    landing = {"Headline": brief["Offer"].title(), "Subheadline": f"A practical pathway for {brief['Audience'].lower()} to engage with IASP Australia's strategy community.", "CTA": brief["CTA"], "Trust message":"AI-assisted draft. Human review, claims control and privacy checks required before publication.", "Proof points":["Professional strategy community", "Clear next step", "Measurable engagement pathway"]}
    return linkedin, email, landing

def calendar(brief):
    s = date.fromisoformat(brief["Start"])
    return pd.DataFrame([
        {"Sprint":"1","Date":s.isoformat(),"Command":"Approve board memo, claims and message architecture","Output":"Approved decision"},
        {"Sprint":"2","Date":(s+timedelta(days=7)).isoformat(),"Command":f"Launch first {brief['Channel']} campaign","Output":"First-touch engagement"},
        {"Sprint":"3","Date":(s+timedelta(days=14)).isoformat(),"Command":"Run conversion event or follow-up pathway","Output":brief["CTA"]},
        {"Sprint":"4","Date":(s+timedelta(days=21)).isoformat(),"Command":"Review evidence, update scorecard and improve next cycle","Output":"Board dashboard narrative"}
    ])

def kpis(brief, signal, verdict):
    return pd.DataFrame([
        {"KPI":"Triangulation score","Current":f"{verdict['score']}/100","Target":"85+"},
        {"KPI":"Release verdict","Current":verdict["verdict"],"Target":"Approve for human review"},
        {"KPI":"Engagement quality","Current":f"{signal['engagement_rate']:.2%}","Target":"10–20% lift"},
        {"KPI":brief["Metric"],"Current":f"{signal['conversion_rate']:.2%} proxy","Target":"5–10% lift"},
        {"KPI":"Workflow speed","Current":"Manual baseline","Target":"40–60% faster"},
        {"KPI":"Pilot adoption","Current":"Pilot users","Target":"3–5 weekly active users"}
    ])

def radar_chart(score_df):
    fig = go.Figure()
    fig.add_trace(go.Scatterpolar(
        r=score_df["Score"].tolist(),
        theta=score_df["Layer"].tolist(),
        fill="toself",
        name="Expert-layer score"
    ))
    fig.update_layout(
        polar=dict(radialaxis=dict(visible=True, range=[0,25])),
        showlegend=False,
        height=360,
        margin=dict(l=30,r=30,t=30,b=30)
    )
    return fig

def impact_matrix(scenarios):
    plot = scenarios.copy()
    plot["Risk score"] = plot["Control focus"].apply(lambda x: 25 if "Governance" in x else 15)
    fig = px.scatter(plot, x="Risk score", y="Score", size="Score", color="Fit", hover_name="Scenario", text="Scenario")
    fig.update_traces(textposition="top center")
    fig.update_layout(height=380, xaxis_title="Risk/control intensity", yaxis_title="Strategic score", margin=dict(l=20,r=20,t=30,b=20))
    return fig

def funnel_chart(brief):
    stages = brief["Journey"].split(" → ")
    values = [100, 72, 48, 30, 18][:len(stages)]
    fig = go.Figure(go.Funnel(y=stages, x=values))
    fig.update_layout(height=330, margin=dict(l=20,r=20,t=30,b=20))
    return fig

def md_table(df):
    cols = list(df.columns)
    out = ["| " + " | ".join(cols) + " |", "| " + " | ".join(["---"]*len(cols)) + " |"]
    for _, r in df.iterrows():
        out.append("| " + " | ".join(str(r[c]).replace("|","\\|").replace("\n"," ") for c in cols) + " |")
    return "\n".join(out)

def report(brief, verdict, score_df, scenarios, kpi_df, cal_df, linkedin, email, landing):
    parts = ["# StrategicReach AI v3 Board Memo", ""]
    parts += [f"**Verdict:** {verdict['verdict']}", f"**Score:** {verdict['score']}/100", f"**Decision:** {verdict['decision']}", f"**Recommended campaign:** {brief['Campaign']}", ""]
    parts.append("## Executive summary")
    parts.append(f"IASP Australia should prioritise **{brief['Campaign']}** for **{brief['Audience']}** because it supports: {brief['Impact']}")
    parts.append("")
    parts.append("## Decision brief")
    for k,v in brief.items(): parts.append(f"**{k}:** {v}")
    parts.append("")
    parts.append("## Hidden expert checks")
    parts.append(md_table(score_df))
    parts.append("")
    parts.append("## Scenario battle")
    parts.append(md_table(scenarios))
    parts.append("")
    parts.append("## KPI dashboard")
    parts.append(md_table(kpi_df))
    parts.append("")
    parts.append("## Action calendar")
    parts.append(md_table(cal_df))
    parts.append("")
    parts.append("## LinkedIn draft")
    parts.append(linkedin)
    parts.append("")
    parts.append("## Email draft")
    parts.append(email)
    parts.append("")
    parts.append("## Landing page preview")
    parts.append(json.dumps(landing, indent=2))
    return "\n".join(parts)

st.markdown("""
<div class="os-hero">
<h1>🧭 StrategicReach AI v3</h1>
<p><strong>AI Strategy Operating System for IASP Australia.</strong> This version is not a landing page. It is a live decision cockpit that simulates scenarios, runs hidden expert checks, visualises strategic risk and produces a board memo.</p>
<span class="chip">Decision cockpit</span>
<span class="chip">Scenario simulator</span>
<span class="chip">Strategy radar</span>
<span class="chip">Board memo</span>
</div>
""", unsafe_allow_html=True)

with st.sidebar:
    st.header("Command Console")
    role = st.selectbox("Decision role", ROLES, index=1)
    audience = st.selectbox("Target audience", list(AUD.keys()), index=0)
    initial_campaign = st.selectbox("Initial campaign idea", list(CAM.keys()), index=0)
    channel = st.selectbox("Primary channel", CHANNELS, index=0)
    priority = st.selectbox("Strategic priority", PRIORITIES, index=2)
    start = st.date_input("Start date", date.today())
    timeframe = st.selectbox("Timeframe", ["4 weeks","8 weeks","12 weeks"], index=0)
    st.divider()
    st.header("Simulation Controls")
    ambition = st.slider("Growth ambition", 1, 10, 7)
    capacity = st.slider("Execution capacity", 1, 10, 6)
    st.divider()
    st.header("Governance Gate")
    sensitivity = st.selectbox("Data sensitivity", ["No personal data","Aggregated operational data","Personal/member-sensitive data"], index=1)
    external = st.checkbox("External-facing output", value=True)
    review = st.checkbox("Human approval confirmed", value=True)
    uploaded = st.file_uploader("Operational CSV", type=["csv"])
    run = st.button("Run Strategy OS", type="primary", use_container_width=True)

signal, data_df = analyse_csv(uploaded)

if not run:
    c1,c2,c3 = st.columns([1,1,1])
    with c1:
        st.markdown('<div class="command-card"><h3>1. Diagnose</h3><p>The OS reads the role, audience, channel, priority and data sensitivity.</p></div>', unsafe_allow_html=True)
    with c2:
        st.markdown('<div class="command-card"><h3>2. Simulate</h3><p>It battles campaign scenarios and visualises impact, risk and journey movement.</p></div>', unsafe_allow_html=True)
    with c3:
        st.markdown('<div class="command-card"><h3>3. Decide</h3><p>It produces a verdict, approval gate, board memo and export package.</p></div>', unsafe_allow_html=True)
    st.info("Demo: choose University students + Future Strategist Pathway + LinkedIn + Conversion, upload sample_operational_data.csv, then run Strategy OS.")
    st.subheader("Operating architecture")
    st.dataframe(pd.DataFrame([
        {"Layer":"Command Console","Role":"Decision intake and simulation controls"},
        {"Layer":"Scenario Simulator","Role":"Compares campaign options under the same conditions"},
        {"Layer":"Strategy Radar","Role":"Shows balance across expert layers"},
        {"Layer":"Impact Matrix","Role":"Shows strategic score versus risk/control intensity"},
        {"Layer":"Board Memo","Role":"Exports a structured executive decision report"}
    ]), use_container_width=True, hide_index=True)

else:
    scenarios = scenario_battle(audience, channel, priority, sensitivity, external, review, signal, ambition, capacity)
    winner = scenarios.iloc[0]["Scenario"]
    score_df, verdict = score_layers(audience, winner, channel, priority, sensitivity, external, review, signal, ambition, capacity)
    brief = build_brief(role, audience, winner, channel, priority, start, timeframe)
    linkedin, email, landing = drafts(brief)
    cal_df = calendar(brief)
    kpi_df = kpis(brief, signal, verdict)
    memo = report(brief, verdict, score_df, scenarios, kpi_df, cal_df, linkedin, email, landing)

    st.subheader("Decision cockpit")
    k1,k2,k3,k4 = st.columns(4)
    with k1: st.markdown(f'<div class="kpi"><div class="label">Recommended strategy</div><div class="value">{winner}</div></div>', unsafe_allow_html=True)
    with k2: st.markdown(f'<div class="kpi"><div class="label">Strategy score</div><div class="value">{verdict["score"]}/100</div></div>', unsafe_allow_html=True)
    with k3: st.markdown(f'<div class="kpi"><div class="label">Release verdict</div><div class="value">{verdict["verdict"]}</div></div>', unsafe_allow_html=True)
    with k4: st.markdown(f'<div class="kpi"><div class="label">Weakest layer</div><div class="value">{verdict["weakest"]}</div></div>', unsafe_allow_html=True)

    panel_class = "decision"
    if verdict["kind"] == "warn": panel_class += " warn"
    if verdict["kind"] == "bad": panel_class += " bad"
    st.markdown(f'<div class="{panel_class}"><h3>{verdict["verdict"]}</h3><p><strong>Decision:</strong> {verdict["decision"]}</p><p><strong>Strategic reason:</strong> {CAM[winner]["innovation"]}</p><p><strong>Operational signal:</strong> {signal["summary"]}</p></div>', unsafe_allow_html=True)

    st.subheader("Scenario simulator")
    st.dataframe(scenarios, use_container_width=True, hide_index=True, column_config={
        "Scenario": st.column_config.TextColumn("Scenario", width="medium"),
        "Score": st.column_config.NumberColumn("Score", width="small"),
        "Verdict": st.column_config.TextColumn("Verdict", width="medium"),
        "Strategic reason": st.column_config.TextColumn("Strategic reason", width="large")
    })

    v1, v2 = st.columns([1,1])
    with v1:
        st.markdown("#### Strategy radar")
        st.plotly_chart(radar_chart(score_df), use_container_width=True)
    with v2:
        st.markdown("#### Impact versus risk matrix")
        st.plotly_chart(impact_matrix(scenarios), use_container_width=True)

    st.subheader("Hidden expert checks")
    cols = st.columns(4)
    for i, (_, r) in enumerate(score_df.iterrows()):
        with cols[i]:
            st.markdown(f'<div class="layer-card"><h4>{r["Layer"]}</h4><div class="score">{r["Score"]}/25</div><p><strong>{r["Status"]}</strong></p><p>{r["Rationale"]}</p><p><em>{r["Check"]}</em></p></div>', unsafe_allow_html=True)

    st.subheader("Member journey simulator")
    j1, j2 = st.columns([1,1])
    with j1:
        st.plotly_chart(funnel_chart(brief), use_container_width=True)
    with j2:
        st.markdown('<div class="memo"><h3>AI Board Memo</h3>', unsafe_allow_html=True)
        st.markdown(f"**Recommendation:** Run **{winner}** for **{audience}**.")
        st.markdown(f"**Why now:** {brief['Impact']}")
        st.markdown(f"**Main risk:** {brief['Risk']}")
        st.markdown(f"**Control:** Human approval, claims check and privacy check before release.")
        st.markdown("</div>", unsafe_allow_html=True)

    st.subheader("Human approval gate")
    gates = ["AI draft only", "Human review", "Claims + privacy check", "Approved for release"]
    gc = st.columns(4)
    for i,g in enumerate(gates):
        with gc[i]:
            st.markdown(f'<div class="gate-step"><strong>{i+1}. {g}</strong><br><span>{"System output" if i==0 else "Reviewer control" if i<3 else "Release decision"}</span></div>', unsafe_allow_html=True)

    st.subheader("Board-ready outputs")
    left,right = st.columns([1,1])
    with left:
        st.markdown("#### Decision brief")
        st.dataframe(pd.DataFrame([{"Field":k,"Value":v} for k,v in brief.items()]), use_container_width=True, hide_index=True)
        st.markdown("#### Action calendar")
        st.dataframe(cal_df, use_container_width=True, hide_index=True)
    with right:
        st.markdown("#### LinkedIn draft")
        st.text_area("LinkedIn", linkedin, height=220)
        st.markdown("#### Email draft")
        st.text_area("Email", email, height=220)

    st.markdown("#### Landing page preview")
    proof = "".join(f"<li>{p}</li>" for p in landing["Proof points"])
    st.markdown(f'<div class="preview"><h3>{landing["Headline"]}</h3><p>{landing["Subheadline"]}</p><div class="cta">{landing["CTA"]}</div><p><strong>Trust message:</strong> {landing["Trust message"]}</p><ul>{proof}</ul></div>', unsafe_allow_html=True)

    st.subheader("Board KPI dashboard")
    st.dataframe(kpi_df, use_container_width=True, hide_index=True)

    if data_df is not None:
        with st.expander("Uploaded data preview"):
            st.dataframe(data_df.head(20), use_container_width=True)

    st.subheader("Export command")
    e1,e2,e3,e4 = st.columns(4)
    with e1: st.download_button("Board memo", memo, "strategicreach_v3_board_memo.md", "text/markdown", use_container_width=True)
    with e2: st.download_button("Scenario CSV", scenarios.to_csv(index=False), "strategicreach_v3_scenarios.csv", "text/csv", use_container_width=True)
    with e3: st.download_button("Scorecard CSV", score_df.to_csv(index=False), "strategicreach_v3_scorecard.csv", "text/csv", use_container_width=True)
    with e4:
        package = {"brief": brief, "verdict": verdict, "scenarios": scenarios.to_dict(orient="records"), "scorecard": score_df.to_dict(orient="records")}
        st.download_button("JSON package", json.dumps(package, indent=2), "strategicreach_v3_package.json", "application/json", use_container_width=True)

st.divider()
st.caption("StrategicReach AI v3 | AI Strategy Operating System")
