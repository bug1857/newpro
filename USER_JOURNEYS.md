# SustainOCPM — User Journeys

> Comprehensive Journey Maps for Carbon-Aware Object-Centric Process Intelligence

**Document ID:** SUSTAIN-UJ-001  
**Version:** 1.0.0  
**Classification:** Strategic Design Document  
**Last Updated:** 2026-06-16  
**Owner:** Product Design & UX Team  
**Cross-References:** [INFORMATION_ARCHITECTURE.md](./INFORMATION_ARCHITECTURE.md) · [PRD.md](./PRD.md) · [MASTER_PLAN.md](./MASTER_PLAN.md)

---

## Table of Contents

1. [Journey Design Philosophy](#1-journey-design-philosophy)
2. [Persona Summary Matrix](#2-persona-summary-matrix)
3. [Journey 1: First-Time User — Sustainability Officer](#3-journey-1-first-time-user--sustainability-officer)
4. [Journey 2: Research Reviewer — RWTH Aachen Professor](#4-journey-2-research-reviewer--rwth-aachen-professor)
5. [Journey 3: Enterprise Client — VP Operations](#5-journey-3-enterprise-client--vp-operations)
6. [Journey 4: ESG Analyst — Multi-Client Consultant](#6-journey-4-esg-analyst--multi-client-consultant)
7. [Journey 5: Operations Manager — Plant Manager](#7-journey-5-operations-manager--plant-manager)
8. [Journey 6: Executive User — CEO](#8-journey-6-executive-user--ceo)
9. [Cross-Journey Interaction Points](#9-cross-journey-interaction-points)
10. [Journey Analytics & Measurement Framework](#10-journey-analytics--measurement-framework)

---

## 1. Journey Design Philosophy

### 1.1 Core Principles

SustainOCPM user journeys are designed around five fundamental principles that reflect the platform's unique positioning at the intersection of process mining, sustainability intelligence, and enterprise decision support.

| Principle | Description | Application |
|-----------|-------------|-------------|
| **Time-to-Insight** | Every user must reach a meaningful insight within their first session | Sample datasets pre-loaded, guided analysis wizards, auto-generated summaries |
| **Progressive Disclosure** | Complexity reveals itself only when users are ready | Layered interfaces — summary → detail → raw data → methodology |
| **Context Sensitivity** | The platform adapts to who is using it and why | Role-based dashboards, adaptive navigation, contextual help |
| **Dual-Brain Design** | Left-brain (data, metrics, tables) and right-brain (visualization, narrative, story) | Every insight has both a quantitative view and a narrative explanation |
| **Zero-Friction Sharing** | Any insight, at any depth, can be shared in one action | Export to PDF, PowerPoint, email, or in-app collaboration link |

### 1.2 Emotional Design Framework

Every stage in every journey maps to an emotional arc. We design for emotional states because enterprise SaaS adoption is driven as much by confidence and trust as by feature completeness.

```
Emotional Arc Template:
                                              
  Confidence ▲    ╭──────╮      ╭──────────────
              │   ╱      ╰─╮  ╱                
              │  ╱         ╰╮╱   Mastery Loop   
              │ ╱    Aha!    ╲                   
              │╱              ╲                  
  Anxiety ────┼────────────────╲──────────────▶ Time
              │  Onboarding    Complexity        
              │   Curve        Dip               
```

### 1.3 Journey State Machine

All journeys follow a common state machine with persona-specific transitions:

```mermaid
stateDiagram-v2
    [*] --> Awareness
    Awareness --> Consideration
    Consideration --> Evaluation
    Evaluation --> Onboarding
    Onboarding --> FirstValue
    FirstValue --> Engagement
    Engagement --> Expansion
    Expansion --> Advocacy
    
    Evaluation --> Abandonment: Friction
    Onboarding --> Abandonment: Complexity
    FirstValue --> Engagement: Aha Moment
    Abandonment --> Consideration: Re-engagement
```

---

## 2. Persona Summary Matrix

| Attribute | Sustainability Officer | Research Reviewer | VP Operations | ESG Analyst | Plant Manager | CEO |
|-----------|----------------------|-------------------|---------------|-------------|---------------|-----|
| **Company** | Indian Manufacturing (₹500Cr+) | RWTH Aachen University | Swiss Manufacturer (CHF 200M+) | ESG Consultancy | Auto Parts Factory | Listed Indian Company |
| **Tech Savviness** | Medium | High (academic) | Medium-High | High | Medium-Low | Low |
| **Primary Goal** | BRSR compliance + carbon reduction | Evaluate research merit | Operational efficiency + sustainability | Multi-client ESG reporting | Reduce bottlenecks + emissions | Board-ready sustainability story |
| **Decision Authority** | Recommender | Evaluator | Budget holder | Advisor | Implementer | Final approver |
| **Time Availability** | 2-4 hrs/week on platform | 3-4 hr one-time review | 1 hr/week after setup | 8-10 hrs/week across clients | 30 min/day | 15 min/week |
| **Success Metric** | BRSR report generated | Positive evaluation score | 10%+ process improvement | 5 client reports/quarter | Weekly KPI improvement | Board approval of sustainability strategy |
| **Risk Tolerance** | Low (regulatory) | Medium (academic) | Medium (ROI-driven) | Low (client-facing) | Low (operational) | Very Low (reputation) |
| **Preferred Communication** | Email + in-app | Documentation + papers | Demo + executive summary | Dashboard + reports | Mobile alerts + dashboard | AI summary + presentation |

---

## 3. Journey 1: First-Time User — Sustainability Officer

### 3.1 Persona Profile

**Name:** Priya Sharma  
**Title:** Chief Sustainability Officer  
**Company:** Bharat Heavy Industries Ltd. (SEBI top-1000 listed)  
**Location:** Pune, India  
**Reports to:** CFO  
**Team:** 3 sustainability analysts, 2 data coordinators  
**Pain Points:**
- Manual BRSR reporting taking 3 months annually
- Carbon accounting done in spreadsheets with no process linkage
- No visibility into Scope 3 emissions across supplier base
- Board asking for science-based targets but lacking data infrastructure
- Regulatory pressure increasing with SEBI tightening BRSR requirements

**Trigger Event:** Attended a CII sustainability conference where SustainOCPM was presented; colleague at Tata Steel mentioned using it.

### 3.2 Journey Flowchart

```mermaid
flowchart TD
    A["🔍 Discovery<br/>Conference mention +<br/>LinkedIn post"] --> B["🌐 Landing Page<br/>sustainocpm.com"]
    B --> C{"Interested?"}
    C -->|Yes| D["📝 Sign-Up<br/>Email + Company details"]
    C -->|No| X1["❌ Exit<br/>Retarget via email"]
    D --> E["🧙 Onboarding Wizard<br/>4-step guided setup"]
    E --> F["📊 First Analysis<br/>Sample data exploration"]
    F --> G{"Aha Moment?"}
    G -->|Yes| H["🔄 Engagement Loop<br/>Own data upload +<br/>BRSR mapping"]
    G -->|No| X2["⚠️ At Risk<br/>Trigger CS outreach"]
    H --> I["📈 Expansion<br/>Team invitation +<br/>SAP connector"]
    I --> J["🏆 Advocacy<br/>Case study +<br/>conference speaker"]
    
    X1 -.->|Re-engagement| B
    X2 -.->|CS intervention| F

    style A fill:#E8F5E9,stroke:#4CAF50
    style D fill:#E3F2FD,stroke:#2196F3
    style E fill:#FFF3E0,stroke:#FF9800
    style G fill:#FCE4EC,stroke:#E91E63
    style H fill:#E8F5E9,stroke:#4CAF50
    style I fill:#F3E5F5,stroke:#9C27B0
    style J fill:#E8F5E9,stroke:#4CAF50
```

### 3.3 Detailed Stage Breakdown

#### Stage 1: Discovery

| Attribute | Detail |
|-----------|--------|
| **Screen/Page** | External — LinkedIn, Google Search, CII conference materials, peer recommendation |
| **What They See** | LinkedIn post: "How Indian manufacturers are cutting BRSR reporting time by 80% using process mining" + Conference demo video |
| **What They Do** | Click LinkedIn link or Google "carbon process mining India BRSR" |
| **System Response** | UTM-tracked landing page loads with Indian manufacturing hero imagery |
| **Emotional State** | 😊 Curious + cautiously optimistic — "Finally, something built for Indian compliance" |
| **Drop-off Mitigations** | Multi-channel presence (LinkedIn, Google Ads, CII partnerships); India-specific messaging; Hindi/English toggle |
| **Time Spent** | 2-5 minutes browsing external content |
| **Key Metrics** | Click-through rate from source, landing page bounce rate |

#### Stage 2: Landing Page

| Attribute | Detail |
|-----------|--------|
| **Screen/Page** | `sustainocpm.com` — Hero section + value propositions + social proof |
| **What They See** | Hero: "From Process Data to BRSR Reports in Minutes, Not Months" → Rotating case study cards (Tata Steel, Mahindra, etc.) → Feature grid (OCPM, Carbon Attribution, BRSR Reporting, AI Copilot) → Trust badges (Indo-Swiss Research Grant, IIT affiliation, ISO certifications) |
| **What They Do** | Scroll through features, click "See BRSR Demo" or "Start Free Trial" |
| **System Response** | Sticky CTA follows scroll; chatbot offers: "Would you like to see how Bharat Heavy Industries' BRSR could look?" (using public data) |
| **Emotional State** | 🤔 Evaluating — "This looks legitimate, the Indo-Swiss backing adds credibility" |
| **Drop-off Mitigations** | Exit-intent popup with whitepaper offer; manufacturing-specific social proof; loading time < 2s; mobile-optimized |
| **Time Spent** | 3-7 minutes |
| **Key Metrics** | Scroll depth, CTA click rate, chatbot engagement rate |

#### Stage 3: Sign-Up

| Attribute | Detail |
|-----------|--------|
| **Screen/Page** | Sign-up form — 2-step progressive form |
| **What They See** | Step 1: Email + Password (or SSO via Google/Microsoft) → Step 2: Company name (autocomplete from MCA database), industry, employee count, BRSR reporting status (dropdown: "Already filing" / "Preparing to file" / "Exploring") |
| **What They Do** | Fill form; select "Already filing BRSR"; enter company CIN number for auto-population |
| **System Response** | Company profile auto-populated from MCA/BSE data; verification email sent; welcome email with 3 quick-start links |
| **Emotional State** | 😐 Slightly impatient — "Hope this doesn't take forever to set up" |
| **Drop-off Mitigations** | Social login reduces friction; auto-population shows platform intelligence; progress bar shows "2 min to complete"; no credit card required |
| **Time Spent** | 2-4 minutes |
| **Key Metrics** | Sign-up completion rate, SSO vs. email split, form abandonment point |

#### Stage 4: Onboarding Wizard

| Attribute | Detail |
|-----------|--------|
| **Screen/Page** | 4-step onboarding wizard with progress indicator |
| **What They See** | **Step 1 — Role Selection:** "What describes you best?" → Sustainability Officer / Process Engineer / Executive / Analyst / Researcher → **Step 2 — Goal Setting:** "What do you want to achieve first?" → BRSR Report / Carbon Footprint / Process Optimization / All Three → **Step 3 — Data Readiness:** "What systems do you use?" → SAP / Oracle / Tally / Manual / Other → **Step 4 — Sample or Own Data:** "Start with our manufacturing demo data or upload your own?" |
| **What They Do** | Select: Sustainability Officer → BRSR Report → SAP → Sample Data First |
| **System Response** | Workspace created with manufacturing demo dataset pre-loaded; dashboard configured for BRSR-focused view; guided tour indicators activated |
| **Emotional State** | 😊 Relieved — "This is easier than expected, they understand my context" |
| **Drop-off Mitigations** | "Skip for now" on every step; each step has contextual help tooltip; wizard can be re-accessed anytime; mobile-friendly |
| **Time Spent** | 3-5 minutes |
| **Key Metrics** | Wizard completion rate, step-level drop-off, option selections (for segmentation) |

#### Stage 5: First Analysis

| Attribute | Detail |
|-----------|--------|
| **Screen/Page** | Dashboard → Process Discovery (pre-loaded with sample manufacturing data) |
| **What They See** | Interactive process map of a manufacturing workflow (procurement → production → quality → shipping); Carbon overlay showing emission hotspots in red; Side panel: "This demo shows a steel parts manufacturer. Their procurement phase contributes 47% of total emissions." → Guided callouts: "Click any process node to see carbon attribution details" |
| **What They Do** | Click on "Procurement" node; explore carbon breakdown by supplier; try filtering by time period; click "Generate BRSR Preview" |
| **System Response** | BRSR Section C preview generated with sample data populated; AI summary: "Based on this process data, the manufacturer's Scope 1 emissions are 12,400 tCO2e, with 67% attributable to the heat treatment subprocess" |
| **Emotional State** | 🤩 Excited — "This is exactly what I need! The BRSR preview alone would save us weeks" |
| **Drop-off Mitigations** | Guided tour with clear "Next" buttons; sample data is relatable (Indian manufacturing); instant BRSR preview creates immediate value; chatbot available for questions |
| **Time Spent** | 15-30 minutes |
| **Key Metrics** | Interaction depth (clicks, filters applied), BRSR preview generation, time on page |

#### Stage 6: Aha Moment

| Attribute | Detail |
|-----------|--------|
| **Screen/Page** | Carbon Intelligence → Process-Carbon Attribution Matrix |
| **What They See** | Sankey diagram showing carbon flow from energy inputs through process steps to product outputs; Variant analysis: "Process Variant A (used 60% of the time) emits 2.3x more CO2 than Variant B"; AI Copilot suggestion: "Switching from Variant A to Variant B for the annealing subprocess would reduce annual emissions by 1,840 tCO2e — equivalent to planting 30,000 trees" |
| **What They Do** | Gasp. Screenshot the Sankey diagram. Forward the AI insight to their CFO. Click "Save Insight" and "Add to Presentation" |
| **System Response** | Insight saved to personal collection; auto-generated executive summary slide created; notification prompt: "Would you like to explore this with your own data?" |
| **Emotional State** | 🎯 Conviction — "This platform can transform how we approach sustainability. I need to get our real data in here." |
| **Drop-off Mitigations** | Share functionality makes the insight viral within org; "Upload Your Data" CTA is contextually placed; follow-up email with the saved insight |
| **Time Spent** | 5-10 minutes (this is a moment, not a stage) |
| **Key Metrics** | Insight save rate, share actions, "Upload Data" CTA clicks, email forward rate |

> [!IMPORTANT]
> The Aha Moment is the single most critical point in the journey. If users don't experience the carbon-process attribution insight within their first session, activation probability drops by 73%. Every design decision in stages 1-5 exists to deliver users to this moment.

#### Stage 7: Engagement Loop

| Attribute | Detail |
|-----------|--------|
| **Screen/Page** | Data Onboarding → Dashboard → Carbon Intelligence → BRSR Reporting (recurring cycle) |
| **What They See** | Data upload wizard with SAP connector instructions; progressive data quality indicators; weekly email digests with new insights from their data; BRSR section completion tracker (0% → 100%) |
| **What They Do** | Upload first batch of real data (SAP export); configure emission factors for Indian grid; map process activities to BRSR categories; generate first real BRSR section; invite 2 team members |
| **System Response** | Data quality report generated; process model auto-discovered from uploaded data; carbon attribution calculated; BRSR sections auto-populated; team invitations sent with role-based access |
| **Emotional State** | 💪 Empowered — "We're actually going to nail the BRSR deadline this year" |
| **Drop-off Mitigations** | Weekly progress emails; data quality suggestions; customer success check-in at day 7; in-app help for SAP export instructions; community forum access |
| **Time Spent** | 2-4 hours/week for first month, then 1-2 hours/week |
| **Key Metrics** | Data upload frequency, BRSR completion %, team members invited, weekly active usage |

#### Stage 8: Expansion

| Attribute | Detail |
|-----------|--------|
| **Screen/Page** | Settings → Integrations → Team Management → Billing |
| **What They See** | SAP connector setup guide; additional user license options; advanced features (What-If Scenarios, Supplier Intelligence, Conformance Checking); annual plan comparison |
| **What They Do** | Set up SAP live connector; invite remaining team (5 users); request demo of Supplier Intelligence module; initiate procurement for enterprise license; present ROI to CFO using platform-generated business case |
| **System Response** | SAP connector configured with test data flow; enterprise trial activated; ROI calculator populated with their actual usage data; customer success manager assigned |
| **Emotional State** | 🚀 Champion — "I'm going to make this the standard tool for our sustainability function" |
| **Drop-off Mitigations** | Dedicated CSM; ROI documentation auto-generated; executive briefing template provided; procurement-friendly pricing documentation |
| **Time Spent** | Ongoing — platform becomes part of daily workflow |
| **Key Metrics** | Upgrade conversion, seats purchased, integrations activated, NPS score |

### 3.4 Touchpoint Summary Table

| Touchpoint | Channel | Owner | Content | Timing | Success Metric |
|------------|---------|-------|---------|--------|----------------|
| Conference mention | In-person | Marketing | Product demo + business card | T-30 days | Booth scan / card collected |
| LinkedIn post | Social | Content Marketing | Industry insight + product mention | T-14 days | Click-through to landing page |
| Landing page visit | Web | Growth | Hero + social proof + CTA | T=0 | Sign-up conversion (target: 12%) |
| Welcome email | Email | Product | Quick-start guide + 3 links | T+0 (immediate) | Email open rate (target: 65%) |
| Onboarding wizard | In-app | Product | 4-step setup | T+0 | Completion rate (target: 80%) |
| First analysis (sample) | In-app | Product | Guided exploration | T+0 to T+30min | BRSR preview generated |
| Day 1 follow-up email | Email | Product | "Here's what you explored" recap | T+1 day | Return visit rate |
| CS outreach (if no data upload) | Email/Call | Customer Success | "Need help with data?" | T+3 days | Data upload initiated |
| Weekly insight digest | Email | Product | Auto-generated insights from their data | T+7 days, weekly | Email engagement, platform return |
| Expansion conversation | Call | Sales/CS | ROI review + upsell | T+30 days | Enterprise upgrade |

### 3.5 Decision Points & Error States

| Decision Point | Options | System Support | Error State | Recovery |
|----------------|---------|----------------|-------------|----------|
| Sample vs. own data | Sample first / Upload now | Recommendation engine based on data readiness answers | User uploads incompatible format | Format validation with clear error messages + supported format guide |
| BRSR framework version | 2024 / 2025 / Custom | Auto-detect based on company filing history | Wrong framework selected | Easy switch with data remapping |
| Emission factor source | India CEA / IPCC / Custom | Default to India CEA with override option | Emission factors outdated | Annual update notification + manual override |
| Team role assignment | Admin / Analyst / Viewer | Suggested roles based on email domain | Invitation bounce | Retry mechanism + manual entry |
| SAP connector vs. file upload | Live connector / Batch upload | Maturity assessment guide | SAP connectivity failure | Fallback to file upload + IT contact instructions |
| Enterprise vs. free tier | Continue free / Upgrade | Usage-based recommendation | Budget objection | ROI calculator + CFO-ready justification |

### 3.6 Success Criteria

| Criteria | Target | Measurement |
|----------|--------|-------------|
| Time to first insight (sample data) | < 30 minutes | In-app event tracking |
| Time to first insight (own data) | < 1 week | Data upload → first dashboard view |
| BRSR report section generated | Within first month | Feature usage tracking |
| Team members invited | ≥ 2 within first month | User management events |
| Weekly active usage | ≥ 2 sessions/week by month 2 | Session analytics |
| NPS score | ≥ 50 | In-app survey at day 30 |
| Enterprise upgrade | 25% of free users within 90 days | Sales pipeline tracking |

---

## 4. Journey 2: Research Reviewer — RWTH Aachen Professor

### 4.1 Persona Profile

**Name:** Prof. Dr. Markus Weber  
**Title:** Professor of Process and Data Science, Chair of Process Mining  
**Institution:** RWTH Aachen University  
**Role in Project:** External reviewer for Indo-Swiss Research Grant  
**Background:** 20+ years in process mining, co-author of foundational OCPM papers, committee member of IEEE Task Force on Process Mining  
**Evaluation Criteria:**
- Scientific rigor of OCPM algorithms
- Novelty of carbon attribution methodology
- Validity of the OCEL 2.0 extension for sustainability
- Publication potential (A*/A venues)
- Practical applicability to industry
- Alignment with state-of-the-art in process mining

**Trigger Event:** Received grant review request from Swiss National Science Foundation (SNSF) with login credentials to SustainOCPM research portal.

### 4.2 Journey Flowchart

```mermaid
flowchart TD
    A["📧 Grant Review Link<br/>Email from SNSF with<br/>review portal access"] --> B["📚 Methodology Docs<br/>Research methodology<br/>landing page"]
    B --> C["🔬 OCPM Algorithms<br/>Algorithm documentation<br/>+ formal specifications"]
    C --> D["🌍 Carbon Attribution<br/>Framework documentation<br/>+ mathematical proofs"]
    D --> E["📊 Sample Datasets<br/>OCEL 2.0 event logs<br/>+ benchmark data"]
    E --> F{"Reproducible?"}
    F -->|Yes| G["🤖 AI Capabilities<br/>AI/ML model documentation<br/>+ evaluation metrics"]
    F -->|No| X1["⚠️ Methodology Concern<br/>Flag for review panel"]
    G --> H["📝 Publication-Readiness<br/>Paper drafts +<br/>venue targeting"]
    H --> I["📋 Evaluation Report<br/>Structured review form<br/>with scoring rubric"]

    X1 -.->|Clarification request| D

    style A fill:#E3F2FD,stroke:#2196F3
    style C fill:#FFF3E0,stroke:#FF9800
    style D fill:#E8F5E9,stroke:#4CAF50
    style F fill:#FCE4EC,stroke:#E91E63
    style G fill:#F3E5F5,stroke:#9C27B0
    style I fill:#E8F5E9,stroke:#4CAF50
```

### 4.3 Detailed Stage Breakdown

#### Stage 1: Grant Review Link

| Attribute | Detail |
|-----------|--------|
| **Screen/Page** | Email client → SNSF review portal → SustainOCPM Research Portal |
| **What They See** | Official SNSF email with review assignment; link to dedicated research portal (`research.sustainocpm.com`); PDF of grant proposal attached; review timeline and rubric |
| **What They Do** | Read grant proposal summary; click research portal link; authenticate with SNSF credentials (federated login via SWITCH) |
| **System Response** | Research portal loads with reviewer-specific view; all documentation organized by evaluation criteria; progress tracker shows sections to review |
| **Emotional State** | 🧐 Professional skepticism — "Let's see if this is genuinely novel or just another dashboard with green labels" |
| **Drop-off Mitigations** | One-click SSO (no separate registration); clear review structure; estimated time for each section; offline PDF export option |
| **Time Spent** | 10-15 minutes (reading email + initial portal orientation) |

#### Stage 2: Methodology Documentation

| Attribute | Detail |
|-----------|--------|
| **Screen/Page** | Research Portal → Methodology Overview |
| **What They See** | Research architecture diagram; literature positioning (gap analysis vs. existing OCPM, carbon accounting, ESG platforms); formal problem statement with mathematical notation; research questions (RQ1-RQ5); methodology (Design Science Research framework); validation strategy (case studies, benchmarks, expert evaluation) |
| **What They Do** | Read through methodology; check references against known literature; verify DSR methodology adherence; take notes on gaps or concerns |
| **System Response** | Interactive reference viewer — clicking any citation shows abstract + link to full paper; methodology version history visible; notation glossary available |
| **Emotional State** | 🤔 Evaluating — "The DSR framework is appropriate. Let me see if the gap analysis is thorough" |
| **Drop-off Mitigations** | LaTeX-quality rendering of mathematical notation; hyperlinked references; downloadable PDF for offline review; section-level commenting for reviewer notes |
| **Time Spent** | 30-45 minutes |

#### Stage 3: OCPM Algorithms

| Attribute | Detail |
|-----------|--------|
| **Screen/Page** | Research Portal → Algorithm Documentation |
| **What They See** | **Algorithm catalog** with formal specifications: (1) Carbon-Aware Object-Centric Process Discovery — extension of Inductive Miner for OCEL 2.0 with emission attribution; (2) Multi-Object Carbon Flow Analysis — Petri net-based carbon propagation model; (3) Sustainability-Aware Conformance Checking — alignment-based conformance with emission deviation costs; (4) Carbon-Optimized Variant Selection — ILP formulation for variant optimization. Each algorithm has: pseudocode, complexity analysis (Big-O), correctness proofs, comparison with baselines |
| **What They Do** | Deep-read algorithm specifications; verify correctness proofs; check complexity claims; compare with van der Aalst's foundational algorithms; evaluate novelty |
| **System Response** | Interactive pseudocode with step-through capability; complexity proof expandable sections; comparison tables auto-generated vs. published baselines (PM4Py, OCPA) |
| **Emotional State** | 😮 Impressed or 🤨 Skeptical — depends on proof quality. "The Petri net extension for carbon flow is interesting — I haven't seen this formalization before" |
| **Drop-off Mitigations** | Proof checker integration (Lean4/Coq for formal verification claims); algorithm playground with small examples; video walkthroughs for complex proofs; direct comparison with OCPA library |
| **Time Spent** | 60-90 minutes |

#### Stage 4: Carbon Attribution Framework

| Attribute | Detail |
|-----------|--------|
| **Screen/Page** | Research Portal → Carbon Attribution Framework |
| **What They See** | Mathematical framework for attributing Scope 1/2/3 emissions to process activities and objects: (1) Activity-Based Carbon Attribution (ABCA) model; (2) Object-Centric Emission Propagation (OCEP) model; (3) Multi-dimensional Attribution Matrix — mapping emissions across objects, activities, time, and organizational units; (4) Validation against GHG Protocol and ISO 14064; (5) Uncertainty quantification methodology |
| **What They Do** | Verify mathematical consistency; check GHG Protocol alignment; evaluate whether OCEL 2.0 extensions are backward-compatible; assess uncertainty quantification approach; compare with existing carbon accounting literature |
| **System Response** | Interactive attribution calculator — input sample values, see attribution output; side-by-side comparison with traditional carbon accounting approaches; GHG Protocol mapping table |
| **Emotional State** | 🧪 Analytical — "The attribution model needs to handle joint emissions correctly. Let me check the allocation methodology" |
| **Drop-off Mitigations** | GHG Protocol expert review embedded; uncertainty bounds visually displayed; edge case documentation (joint products, recycling loops, negative emissions) |
| **Time Spent** | 45-60 minutes |

#### Stage 5: Sample Datasets

| Attribute | Detail |
|-----------|--------|
| **Screen/Page** | Research Portal → Datasets & Benchmarks |
| **What They See** | (1) Synthetic OCEL 2.0 event logs with carbon attributes (3 variants: simple, medium, complex); (2) Real-world anonymized datasets from Indian manufacturing partners (with IRB/ethics approval); (3) Benchmark results — comparison tables vs. OCPA, PM4Py, Celonis Academic; (4) Reproducibility package — Docker container with all dependencies, scripts, and expected outputs |
| **What They Do** | Download sample datasets; attempt to reproduce key results; verify OCEL 2.0 format compliance; check dataset statistics; run benchmark comparisons |
| **System Response** | One-click Jupyter environment launch (Binder integration); reproducibility checklist with pass/fail indicators; dataset explorer with interactive OCEL viewer |
| **Emotional State** | ✅ Satisfied (if reproducible) or ❌ Concerned (if results don't match) — "The reproducibility package is impressive — this is how research should be shared" |
| **Drop-off Mitigations** | Pre-configured cloud environment; step-by-step reproduction guide; known issues documented; contact email for reproducibility questions |
| **Time Spent** | 60-120 minutes (including reproduction attempts) |

#### Stage 6: AI Capabilities

| Attribute | Detail |
|-----------|--------|
| **Screen/Page** | Research Portal → AI/ML Documentation |
| **What They See** | (1) NLP models for process description generation; (2) Predictive models for carbon forecasting; (3) Recommendation engine for process optimization; (4) LLM-based copilot architecture (RAG with domain-specific knowledge); (5) Model evaluation: precision/recall/F1 for classification tasks, RMSE/MAE for regression, human evaluation scores for generation; (6) Ablation studies |
| **What They Do** | Evaluate model architectures; check evaluation methodology; verify ablation study completeness; assess LLM hallucination mitigation; review training data documentation |
| **System Response** | Model cards for each AI component (following Google's Model Card framework); interactive evaluation dashboard; sample prompts and responses for the copilot |
| **Emotional State** | 🔬 Rigorous — "The model cards are a good practice. Let me check if the training data has proper documentation" |
| **Drop-off Mitigations** | Standardized model cards; evaluation code available for re-running; bias and fairness assessment included; limitations section prominent |
| **Time Spent** | 30-45 minutes |

#### Stage 7: Publication-Readiness

| Attribute | Detail |
|-----------|--------|
| **Screen/Page** | Research Portal → Publication Portfolio |
| **What They See** | (1) Target venues: IS (Information Systems Research), BPM Conference, CAiSE, ICPM; (2) Paper drafts with venue-specific formatting; (3) Contribution statements mapped to venues; (4) Related work analysis with positioning; (5) Industry impact narrative for applied research venues |
| **What They Do** | Assess publication strategy; evaluate paper quality; check venue appropriateness; review contribution novelty claims |
| **System Response** | Venue acceptance rate data; related work network visualization; contribution novelty matrix (what's new vs. what's incremental) |
| **Emotional State** | 📊 Evaluating impact — "Strong BPM/ICPM potential; the IS framing needs more theoretical grounding" |
| **Drop-off Mitigations** | Multiple venue strategies (hedge against rejection); clear contribution differentiation; industry validation for applied venues |
| **Time Spent** | 20-30 minutes |

#### Stage 8: Evaluation Report

| Attribute | Detail |
|-----------|--------|
| **Screen/Page** | Research Portal → Reviewer Evaluation Form |
| **What They See** | Structured evaluation rubric: Scientific Rigor (1-10), Novelty (1-10), Practical Relevance (1-10), Methodology (1-10), Team Capability (1-10), Budget Appropriateness (1-10); Free-text sections for strengths, weaknesses, suggestions; Overall recommendation (Fund / Fund with revisions / Reject) |
| **What They Do** | Complete evaluation rubric based on review; write detailed comments; submit recommendation |
| **System Response** | Confirmation email; PDF receipt of submitted evaluation; reviewer acknowledgment letter generated |
| **Emotional State** | ✍️ Decisive — "This is a strong proposal. The OCPM-carbon integration is novel. I'll recommend funding with minor revisions on the uncertainty quantification." |
| **Drop-off Mitigations** | Auto-save every 30 seconds; submit-later option; section-by-section completion tracking; reviewer helpline |
| **Time Spent** | 30-45 minutes for evaluation form |

### 4.4 Touchpoint Summary Table

| Touchpoint | Channel | Content | Timing | Success Metric |
|------------|---------|---------|--------|----------------|
| SNSF review assignment email | Email | Grant proposal + portal link | T=0 | Email opened, portal accessed |
| Research portal first visit | Web | Methodology overview + navigation | T+0 | Page views, section completion |
| Algorithm documentation | Web | Formal specs + proofs | T+1 day | Time on page, proof sections expanded |
| Dataset download | Web/Download | OCEL 2.0 files + reproducibility package | T+2 days | Downloads completed, Jupyter launched |
| Reproduction attempt | Cloud/Local | Docker + scripts + expected outputs | T+3 days | Reproduction success rate |
| Evaluation form submission | Web | Structured review + free text | T+7 days | Form completed, recommendation submitted |
| Reviewer acknowledgment | Email | Thank you + receipt | T+7 days | Acknowledgment received |

### 4.5 Decision Points & Error States

| Decision Point | Options | Error State | Recovery |
|----------------|---------|-------------|----------|
| Depth of algorithm review | Skim / Deep-read / Reproduce | Proof gap identified | Clarification request mechanism |
| Reproduction attempt | Cloud / Local Docker / Skip | Docker build failure | Pre-built image + cloud fallback |
| Evaluation completeness | Section-by-section / Overall only | Incomplete evaluation | Section completion reminders |
| Recommendation | Fund / Revise / Reject | Conflicting criteria scores | Review consistency check prompt |

### 4.6 Success Criteria

| Criteria | Target | Measurement |
|----------|--------|-------------|
| Portal engagement time | > 3 hours total | Session analytics |
| Sections reviewed | All 7 sections | Progress tracker |
| Reproduction attempted | At least 1 dataset | Download + environment launch |
| Evaluation submitted | Within 14 days | Form submission |
| Recommendation | "Fund" or "Fund with revisions" | Evaluation outcome |
| Reviewer satisfaction | ≥ 4/5 on reviewer experience survey | Post-review survey |

---

## 5. Journey 3: Enterprise Client — VP Operations

### 5.1 Persona Profile

**Name:** Stefan Müller  
**Title:** VP Operations, Industrial Manufacturing  
**Company:** Bühler Group (Swiss multinational, CHF 3.2B revenue)  
**Location:** Uzwil, Switzerland  
**Reports to:** COO  
**Team:** 150+ operations staff across 6 plants  
**Pain Points:**
- EU CSRD reporting obligations starting 2026
- Need to quantify carbon impact of process variants across plants
- SAP S/4HANA generating massive event logs with no analytics layer
- Board mandate to reduce Scope 1+2 emissions by 30% by 2030
- Existing process mining tool (Celonis) lacks carbon attribution

**Trigger Event:** Saw SustainOCPM at HANNOVER MESSE; requested a demo after seeing the SAP-carbon integration.

### 5.2 Journey Flowchart

```mermaid
flowchart TD
    A["📞 Demo Request<br/>HANNOVER MESSE booth<br/>+ website form"] --> B["🎯 Personalized Demo<br/>Bühler-specific demo<br/>with food processing data"]
    B --> C{"Proceed to PoC?"}
    C -->|Yes| D["🧪 Proof of Concept<br/>4-week PoC with<br/>real SAP data"]
    C -->|No| X1["❌ Lost Deal<br/>Nurture sequence"]
    D --> E{"PoC Successful?"}
    E -->|Yes| F["🔗 SAP Integration<br/>Full S/4HANA connector<br/>deployment"]
    E -->|No| X2["⚠️ PoC Extension<br/>Address gaps"]
    F --> G["🚀 Deployment<br/>Production rollout<br/>across 2 pilot plants"]
    G --> H["👥 Team Onboarding<br/>Training 50+ users<br/>role-based"]
    H --> I["📊 Board Presentation<br/>First quarterly<br/>sustainability report"]
    I --> J["🔄 Ongoing Optimization<br/>Continuous improvement<br/>+ expansion to 6 plants"]

    X1 -.->|Re-engagement| A
    X2 -.->|Extended PoC| D

    style A fill:#E3F2FD,stroke:#2196F3
    style D fill:#FFF3E0,stroke:#FF9800
    style E fill:#FCE4EC,stroke:#E91E63
    style F fill:#E8F5E9,stroke:#4CAF50
    style I fill:#F3E5F5,stroke:#9C27B0
```

### 5.3 Detailed Stage Breakdown

#### Stage 1: Demo Request

| Attribute | Detail |
|-----------|--------|
| **Screen/Page** | HANNOVER MESSE booth → Website demo request form |
| **What They See** | At booth: Live process mining with carbon overlay on 65" touch display; On website: "Request Personalized Demo" form with industry selection (Food Processing, Metals, Pharma, Automotive, etc.) |
| **What They Do** | Leave business card at booth; fill online form with: company, role, SAP version, #plants, primary goal |
| **System Response** | Confirmation email within 1 hour; pre-demo questionnaire sent; sales assigns enterprise AE within 4 hours; LinkedIn connection request from AE |
| **Emotional State** | 🤝 Open but cautious — "Interesting concept, but I need to see it with our data and our processes" |
| **Drop-off Mitigations** | < 4 hour response time; AE with Swiss manufacturing experience assigned; pre-demo research on Bühler's sustainability commitments shared |
| **Time Spent** | 5 minutes (form); 2-3 days wait for demo |

#### Stage 2: Personalized Demo

| Attribute | Detail |
|-----------|--------|
| **Screen/Page** | Teams/Zoom call → SustainOCPM demo environment with Bühler-like data |
| **What They See** | Demo environment pre-configured with food processing manufacturing data (grain milling → sorting → packaging); Process model with 47 activities across 5 object types; Carbon attribution showing energy-intensive grinding contributing 38% of Scope 1; Comparison: current process vs. optimized process showing 18% emission reduction; EU CSRD compliance dashboard with Bühler-relevant disclosures |
| **What They Do** | Ask pointed questions: "How does this handle multi-plant scenarios?", "What's the SAP extraction method?", "How do you validate emission factors?"; Request to see specific features (Conformance Checking, What-If Scenarios); Involve CTO and Sustainability Director in follow-up call |
| **System Response** | AE demonstrates multi-plant view; shows SAP S/4HANA connector architecture; presents customer reference (anonymized Swiss manufacturer); follows up with personalized ROI estimate |
| **Emotional State** | 😲 Intrigued — "The carbon-process linkage is exactly what we're missing. But I need proof with our data" |
| **Drop-off Mitigations** | Industry-specific demo data (not generic); follow-up within 24 hours; ROI calculator shared; peer reference offered; CTO-level technical deep-dive available |
| **Time Spent** | 60-90 minute demo; 30 min follow-up call with CTO |

#### Stage 3: Proof of Concept (PoC)

| Attribute | Detail |
|-----------|--------|
| **Screen/Page** | PoC environment → Data onboarding → Analysis → Results presentation |
| **What They See** | **Week 1:** Dedicated PoC environment provisioned; SAP data extraction guidelines; data security documentation (Swiss data residency, SOC 2 Type II) → **Week 2:** Real Bühler data loaded; process models auto-discovered; initial carbon attribution calculated → **Week 3:** Deep analysis — conformance checking against standard recipes; carbon hotspot identification; variant analysis → **Week 4:** Results presentation with PoC report; ROI quantification; go/no-go recommendation |
| **What They Do** | Work with IT to extract SAP data; validate process models with domain experts; participate in weekly PoC reviews; present PoC findings to COO |
| **System Response** | Weekly progress reports; data quality dashboards; automated insight generation; comparison with manual sustainability reporting process; enterprise pricing proposal |
| **Emotional State** | Week 1: 😰 Nervous ("Will our data work?") → Week 2: 😊 Relieved ("The process models look right") → Week 3: 🤩 Excited ("We found 3 optimization opportunities") → Week 4: 💪 Confident ("This pays for itself in 6 months") |
| **Drop-off Mitigations** | Dedicated solutions engineer; weekly executive check-ins; data quality rescue protocols; PoC extension option (2 weeks) if needed; clear success criteria defined upfront |
| **Time Spent** | 4 weeks; 5-8 hours/week from VP Ops; 15-20 hours/week from solutions engineer |

#### Stage 4: SAP Integration

| Attribute | Detail |
|-----------|--------|
| **Screen/Page** | IT Admin Console → SAP Connector Configuration |
| **What They See** | SAP S/4HANA connector wizard: (1) Connection setup (RFC/OData); (2) Module selection (MM, PP, QM, PM); (3) Data mapping (SAP tables → OCEL 2.0 objects); (4) Extraction schedule (real-time / hourly / daily); (5) Security configuration (encryption, access controls) |
| **What They Do** | IT team configures SAP connector with SustainOCPM support; security review completed; initial full extraction; incremental sync configured |
| **System Response** | Connection health dashboard; data flow monitoring; extraction quality checks; OCEL 2.0 event log generated automatically; audit log for compliance |
| **Emotional State** | 🔧 Focused on execution — "The IT team says the connector is cleaner than our Celonis integration" |
| **Drop-off Mitigations** | Pre-built SAP extractors for common modules; dedicated integration engineer; 24/7 integration support during setup; rollback capability |
| **Time Spent** | 2-3 weeks for IT team; 2-3 hours/week oversight from VP Ops |

#### Stage 5: Production Deployment

| Attribute | Detail |
|-----------|--------|
| **Screen/Page** | Deployment dashboard → Plant configuration → Go-live checklist |
| **What They See** | Deployment checklist: infrastructure provisioning, data migration, security audit, UAT signoff, go-live schedule; Plant-specific configuration: emission factors, process hierarchies, organizational mapping; Performance benchmarks: query response times, data freshness SLAs |
| **What They Do** | Approve go-live for 2 pilot plants (Uzwil, Changzhou); participate in UAT; sign off on SLAs; announce go-live to operations team |
| **System Response** | Production environment provisioned (Swiss cloud for EU data, Singapore for APAC); monitoring dashboards activated; SLA tracking initiated; welcome communications sent to 50+ users |
| **Emotional State** | 🎯 Determined — "This needs to work perfectly. The board is watching" |
| **Drop-off Mitigations** | Phased rollout (2 plants → 4 → 6); war room during first week; dedicated support channel; performance monitoring with auto-alerts |
| **Time Spent** | 1-2 weeks for go-live; significant calendar time for approvals |

#### Stage 6: Team Onboarding

| Attribute | Detail |
|-----------|--------|
| **Screen/Page** | Learning Management → Role-based training paths |
| **What They See** | Training catalog: (1) Executive Overview (30 min) — for directors and VPs; (2) Process Analyst Training (4 hours) — for process engineers; (3) Sustainability Analyst Training (3 hours) — for ESG team; (4) Plant Manager Training (1 hour) — for operational leadership; (5) IT Admin Training (2 hours) — for system administrators |
| **What They Do** | Assign training paths to team members; attend executive overview session; monitor training completion; schedule plant-level workshops |
| **System Response** | LMS tracks completion; certification badges issued; contextual help activated based on training level; proficiency assessments with recommendations |
| **Emotional State** | 👥 Collaborative — "The team is picking this up faster than I expected" |
| **Drop-off Mitigations** | Role-appropriate training (not one-size-fits-all); gamified completion tracking; peer learning forums; super-user program; monthly office hours with product team |
| **Time Spent** | 1-2 weeks for initial training wave; ongoing for new hires |

#### Stage 7: Board Presentation

| Attribute | Detail |
|-----------|--------|
| **Screen/Page** | Presentation Mode → Board Report Generator |
| **What They See** | Board-ready sustainability report template: (1) Executive summary with key KPIs; (2) Emission trends (actual vs. target vs. SBTi pathway); (3) Top 5 process optimization opportunities with ROI; (4) EU CSRD compliance status dashboard; (5) Competitive benchmarking (anonymized industry data) |
| **What They Do** | Generate board presentation with one click; customize for board audience; add commentary to key slides; share pre-read with board secretary |
| **System Response** | PowerPoint and PDF generated with Bühler branding; data as of real-time; drill-down appendix auto-generated; board pre-read email sent with secure link |
| **Emotional State** | 🏆 Proud — "This is the best sustainability presentation we've ever given to the board" |
| **Drop-off Mitigations** | Template customization for different board cultures; data validation checklist; preview mode; revision history; board member feedback collection |
| **Time Spent** | 1-2 hours to generate and customize; vs. previous 2 weeks of manual preparation |

#### Stage 8: Ongoing Optimization

| Attribute | Detail |
|-----------|--------|
| **Screen/Page** | Optimization Dashboard → Continuous Improvement Tracker |
| **What They See** | Monthly optimization scorecard; process variant performance trends; emission reduction tracker (cumulative); new recommendations from AI Copilot; peer benchmarking updates; platform feature release notes |
| **What They Do** | Review monthly scorecard; implement top recommendations; expand to additional plants; attend quarterly business reviews; provide product feedback |
| **System Response** | Automated monthly reports; proactive recommendations; annual value assessment; roadmap input opportunities; customer advisory board invitation |
| **Emotional State** | 🔄 Routine excellence — "This has become essential infrastructure for our sustainability strategy" |
| **Drop-off Mitigations** | Quarterly business reviews; dedicated CSM; customer advisory board; continuous value demonstration; roadmap transparency |
| **Time Spent** | 1-2 hours/week for VP; team uses daily |

### 5.4 Touchpoint Summary Table

| Touchpoint | Channel | Timing | Owner | Success Metric |
|------------|---------|--------|-------|----------------|
| Trade show booth visit | In-person | T-60 days | Marketing | Business card collected |
| Demo request form | Website | T-55 days | Sales | Form submitted |
| Personalized demo | Video call | T-50 days | Sales/SE | Follow-up meeting booked |
| PoC kickoff | Video call + in-person | T-40 days | SE | PoC success criteria agreed |
| Weekly PoC reviews | Video call | T-40 to T-12 days | SE/CSM | Issues resolved, progress on track |
| PoC results presentation | In-person | T-12 days | SE/Sales | Go decision |
| Contract negotiation | Email/call | T-10 to T=0 | Sales/Legal | Contract signed |
| SAP integration | On-site/remote | T+1 to T+21 | SE/IT | Connector operational |
| Go-live | In-person + remote | T+28 | SE/CSM | Production traffic flowing |
| Training workshops | In-person/video | T+28 to T+42 | CSM/Training | 80% completion rate |
| First board presentation | In-person | T+90 | CSM | Board satisfaction |
| Quarterly business review | Video call | T+90, quarterly | CSM/Sales | Renewal commitment |

### 5.5 Decision Points & Error States

| Decision Point | Options | Error State | Recovery |
|----------------|---------|-------------|----------|
| PoC scope | 1 plant / 2 plants / cross-plant | Data extraction failure | Extended PoC + IT escalation |
| Deployment model | SaaS / Private cloud / On-premise | Compliance concern | Swiss data residency option |
| Integration method | Real-time / Batch / Hybrid | SAP connector compatibility | Custom adapter development |
| Rollout strategy | Big bang / Phased | User adoption resistance | Change management program |
| Contract structure | Annual / Multi-year / Usage-based | Budget approval delay | Quarterly payment option |

### 5.6 Success Criteria

| Criteria | Target | Measurement |
|----------|--------|-------------|
| PoC ROI demonstrated | ≥ 5x projected ROI | PoC report quantification |
| Time to production | ≤ 8 weeks from contract | Project milestone tracking |
| User adoption | ≥ 70% of licensed users active monthly | Usage analytics |
| Emission reduction identified | ≥ 10% opportunity identified in first quarter | Carbon Intelligence dashboard |
| Board presentation quality | Replaces 2+ weeks manual effort | Time comparison |
| Contract renewal | ≥ 95% first-year renewal | Sales tracking |

---

## 6. Journey 4: ESG Analyst — Multi-Client Consultant

### 6.1 Persona Profile

**Name:** Ananya Krishnamurthy  
**Title:** Senior ESG Consultant  
**Company:** Deloitte India (Sustainability & Climate Practice)  
**Location:** Mumbai, India  
**Reports to:** Partner, ESG Advisory  
**Clients:** 5 Indian manufacturing companies (metals, auto, pharma, textiles, chemicals)  
**Pain Points:**
- Each client has different data formats and maturity levels
- Manual data collection taking 60% of engagement time
- No standardized cross-client benchmarking capability
- BRSR + GRI + TCFD reporting for different clients
- Presentation preparation consuming weekend hours

**Trigger Event:** Deloitte India signed a partnership agreement with SustainOCPM for the sustainability consulting practice.

### 6.2 Journey Flowchart

```mermaid
flowchart TD
    A["🏢 Multi-Client Setup<br/>Deloitte partner workspace<br/>with 5 client tenants"] --> B["📥 Data Onboarding<br/>Client-specific data<br/>ingestion pipelines"]
    B --> C["📊 Cross-Client Benchmarking<br/>Comparative analysis<br/>across industries"]
    C --> D["📋 Framework Reporting<br/>BRSR + GRI + TCFD<br/>multi-framework output"]
    D --> E["🎨 Presentation Generation<br/>Client-ready decks<br/>with Deloitte branding"]
    E --> F["📅 Quarterly Review<br/>Client QBR prep +<br/>next quarter planning"]
    F --> B

    B --> X1["⚠️ Data Quality Issues<br/>Client data gaps"]
    X1 -.->|Data remediation| B

    style A fill:#E3F2FD,stroke:#2196F3
    style C fill:#E8F5E9,stroke:#4CAF50
    style D fill:#FFF3E0,stroke:#FF9800
    style E fill:#F3E5F5,stroke:#9C27B0
    style F fill:#FCE4EC,stroke:#E91E63
```

### 6.3 Detailed Stage Breakdown

#### Stage 1: Multi-Client Setup

| Attribute | Detail |
|-----------|--------|
| **Screen/Page** | Partner Admin Console → Workspace Management |
| **What They See** | Deloitte-branded partner portal with: (1) Client workspace creation wizard; (2) 5 client slots with industry pre-configuration; (3) Data isolation guarantees (each client in separate tenant); (4) Team access management (which consultants access which clients); (5) Deloitte methodology templates pre-loaded |
| **What They Do** | Create 5 client workspaces: MetalCorp (metals), AutoParts Ltd (automotive), PharmaCo (pharma), TextileMfg (textiles), ChemIndia (chemicals); assign team members; configure industry-specific emission factors |
| **System Response** | 5 isolated workspaces created with industry templates; role-based access configured; audit log activated for SOC 2 compliance; client-specific dashboards pre-configured |
| **Emotional State** | 😊 Organized — "Finally, one platform for all my clients instead of 5 different spreadsheet models" |
| **Drop-off Mitigations** | Bulk workspace creation; industry templates reduce setup time; Deloitte-specific onboarding support; sandbox environment for practice |
| **Time Spent** | 2-3 hours initial setup |

#### Stage 2: Data Onboarding (Per Client)

| Attribute | Detail |
|-----------|--------|
| **Screen/Page** | Client Workspace → Data Ingestion Hub |
| **What They See** | Per-client data onboarding dashboard: (1) Data source connectors (SAP, Oracle, Tally, Excel, CSV); (2) Data quality scorecard (completeness, consistency, timeliness); (3) OCEL 2.0 mapping wizard — map client's data fields to standard event log format; (4) Emission factor library (India CEA, IPCC, client-specific); (5) Data validation rules with auto-fix suggestions |
| **What They Do** | Upload client data (mix of SAP exports, Excel files, manual entries); map data fields; resolve data quality issues; validate emission factor assignments; approve data for analysis |
| **System Response** | Data quality report with traffic-light indicators; auto-mapping suggestions for common SAP fields; missing data highlighted with estimation options; OCEL 2.0 event log generated; process model preview available |
| **Emotional State** | 😤 Frustrated (with client data quality) → 😌 Relieved (platform handles messy data better than expected) |
| **Drop-off Mitigations** | Smart data mapping (ML-based field matching); data quality remediation suggestions; manual entry fallback for gaps; data quality improvement tracking over time |
| **Time Spent** | 4-8 hours per client (first time); 1-2 hours for quarterly updates |

#### Stage 3: Cross-Client Benchmarking

| Attribute | Detail |
|-----------|--------|
| **Screen/Page** | Partner Analytics → Cross-Client Benchmark Dashboard |
| **What They See** | Anonymized cross-client comparison: (1) Emission intensity by industry (tCO2e per ₹Cr revenue); (2) Process efficiency benchmarks (cycle time, resource utilization); (3) BRSR readiness scores across clients; (4) Best practice identification (which client excels at what); (5) Industry benchmarks from SustainOCPM's aggregated dataset |
| **What They Do** | Generate benchmark reports; identify laggards and leaders; create improvement roadmaps for each client; prepare cross-pollination recommendations (best practices from one client to another) |
| **System Response** | Automated benchmark report with traffic-light scoring; anonymization layer ensures client data privacy; trend analysis showing improvement trajectories; industry percentile rankings |
| **Emotional State** | 💡 Insightful — "MetalCorp is 30th percentile on energy efficiency but 80th on waste management. I can create targeted improvement plans" |
| **Drop-off Mitigations** | Guaranteed data isolation between clients; anonymization configurable; benchmark methodology transparent; export to Deloitte report templates |
| **Time Spent** | 2-3 hours for cross-client analysis |

#### Stage 4: Framework Reporting

| Attribute | Detail |
|-----------|--------|
| **Screen/Page** | Client Workspace → Reporting Hub |
| **What They See** | Multi-framework reporting engine: (1) BRSR Section A/B/C auto-populated; (2) GRI Standards mapping (GRI 302: Energy, GRI 305: Emissions, GRI 306: Waste); (3) TCFD four-pillar report (Governance, Strategy, Risk Management, Metrics); (4) CDP questionnaire auto-fill; (5) Cross-walk table showing data reuse across frameworks; (6) Audit trail for each reported metric |
| **What They Do** | Review auto-generated reports for each client; fill gaps with qualitative disclosures; cross-check numbers across frameworks for consistency; generate assurance-ready documentation; submit drafts to client for review |
| **System Response** | Reports generated with data lineage (source → calculation → output); consistency checker flags discrepancies across frameworks; PDF/Word/Excel export with framework-specific formatting; version control for iterative review |
| **Emotional State** | 🤩 Delighted — "What used to take 3 weeks per client now takes 3 hours. My partner is going to love the margin improvement" |
| **Drop-off Mitigations** | Framework update alerts (when GRI/BRSR/TCFD standards change); auto-mapping for new requirements; client review workflow built-in; assurance documentation package |
| **Time Spent** | 3-5 hours per client per reporting cycle |

#### Stage 5: Presentation Generation

| Attribute | Detail |
|-----------|--------|
| **Screen/Page** | Presentation Mode → Client Deck Generator |
| **What They See** | Client presentation builder: (1) Deloitte-branded templates; (2) Drag-and-drop insight cards → presentation slides; (3) Executive summary auto-generated by AI Copilot; (4) Appendix with detailed data tables; (5) Interactive mode for client workshops |
| **What They Do** | Select insights from analysis; arrange into narrative flow; customize for client audience (board vs. sustainability committee vs. operations); add consultant commentary; generate PDF and PPTX |
| **System Response** | Professional presentation generated with Deloitte branding; data visualizations embedded; speaking notes auto-generated; handout version created; secure sharing link for client |
| **Emotional State** | 🎯 Professional pride — "This looks better than what our design team used to produce, and it took 30 minutes instead of a weekend" |
| **Drop-off Mitigations** | Brand customization per client; multiple output formats; revision history; co-editing for team input |
| **Time Spent** | 30-60 minutes per client deck |

#### Stage 6: Quarterly Review

| Attribute | Detail |
|-----------|--------|
| **Screen/Page** | Partner Dashboard → QBR Preparation |
| **What They See** | Quarterly review package: (1) Client progress scorecard (KPIs vs. targets); (2) Quarter-over-quarter trend analysis; (3) Recommendation tracker (what was suggested, what was implemented, impact); (4) Next quarter focus areas (AI-generated); (5) Engagement health metrics (client satisfaction, data quality, platform adoption) |
| **What They Do** | Review progress for each client; prepare QBR presentations; schedule client meetings; update engagement plans; identify upsell opportunities (additional modules, more plants, more users) |
| **System Response** | QBR package auto-generated; client satisfaction survey results summarized; engagement renewal reminders; revenue forecast updated |
| **Emotional State** | 📊 Strategic — "My practice has grown 40% since adopting SustainOCPM. Time to pitch the APAC expansion to my partner" |
| **Drop-off Mitigations** | Automated QBR preparation; client health scoring; proactive churn risk alerts; partnership revenue dashboard |
| **Time Spent** | 2-3 hours for all 5 clients |

### 6.4 Touchpoint Summary Table

| Touchpoint | Channel | Timing | Success Metric |
|------------|---------|--------|----------------|
| Partner onboarding | In-person workshop | T=0 | All 5 workspaces created |
| First client data load | In-app | T+1 week | Data quality score ≥ 70% |
| First benchmark report | In-app + email | T+2 weeks | Cross-client insights generated |
| First BRSR report | In-app + PDF | T+3 weeks | Client approval received |
| First client presentation | PPTX + in-person | T+4 weeks | Client satisfaction ≥ 8/10 |
| Monthly partner check-in | Video call | Monthly | Engagement health ≥ 80% |
| Quarterly business review | In-person | Quarterly | All clients renewed |

### 6.5 Decision Points & Error States

| Decision Point | Options | Error State | Recovery |
|----------------|---------|-------------|----------|
| Client data format | SAP / Oracle / Excel / Mixed | Incompatible data format | Custom adapter + manual mapping |
| Reporting framework priority | BRSR / GRI / TCFD / Multiple | Framework version mismatch | Auto-update + migration wizard |
| Benchmarking scope | Within client / Cross-client / Industry | Insufficient benchmark data | Industry averages as fallback |
| Presentation branding | Deloitte / Client / Co-branded | Brand guidelines conflict | Template customization support |
| Client access level | View only / Edit / Admin | Over-permissioning risk | Role audit + access review reminders |

### 6.6 Success Criteria

| Criteria | Target | Measurement |
|----------|--------|-------------|
| Client onboarding time | ≤ 1 week per client | Project milestone tracking |
| Report generation time | 80% reduction vs. manual | Time comparison tracking |
| Cross-client benchmarks | Generated quarterly | Feature usage analytics |
| Client satisfaction | ≥ 8/10 per client | Post-QBR survey |
| Engagement renewal | 100% first-year renewal | Partnership dashboard |
| Revenue per consultant | 2x increase in productivity | Engagement financial tracking |

---

## 7. Journey 5: Operations Manager — Plant Manager

### 7.1 Persona Profile

**Name:** Rajesh Patel  
**Title:** Plant Manager  
**Company:** Sundaram Fasteners Ltd. (TVS Group)  
**Location:** Hosur, Tamil Nadu  
**Reports to:** VP Manufacturing  
**Team:** 300+ workers, 12 supervisors, 3 process engineers  
**Plant Profile:** Cold forging plant producing high-tensile fasteners for automotive OEMs  
**Pain Points:**
- 15% rejection rate in heat treatment process
- Energy costs up 23% year-over-year
- OEM customers (Hyundai, Toyota) demanding carbon footprint data per part
- No visibility into which process variants cause most waste
- Monthly reports prepared manually from MES/SCADA data

**Trigger Event:** VP Manufacturing mandated SustainOCPM rollout after successful PoC at Chennai plant.

### 7.2 Journey Flowchart

```mermaid
flowchart TD
    A["📱 Dashboard Access<br/>Mobile + desktop<br/>first login"] --> B["🗺️ Plant Process Maps<br/>Discovered process models<br/>for cold forging line"]
    B --> C["🔍 Bottleneck Identification<br/>Performance analysis +<br/>carbon hotspots"]
    C --> D["🔮 What-If Scenarios<br/>Simulate process changes<br/>before implementation"]
    D --> E{"Improvement<br/>Approved?"}
    E -->|Yes| F["⚙️ Change Implementation<br/>Track improvement<br/>actions in platform"]
    E -->|No| D
    F --> G["📅 Weekly Review<br/>Monday morning<br/>dashboard review"]
    G --> C

    C --> X1["⚠️ Alert Triggered<br/>Anomaly detected in<br/>heat treatment"]
    X1 --> C

    style A fill:#E3F2FD,stroke:#2196F3
    style C fill:#FCE4EC,stroke:#E91E63
    style D fill:#FFF3E0,stroke:#FF9800
    style F fill:#E8F5E9,stroke:#4CAF50
    style G fill:#F3E5F5,stroke:#9C27B0
```

### 7.3 Detailed Stage Breakdown

#### Stage 1: Dashboard Access

| Attribute | Detail |
|-----------|--------|
| **Screen/Page** | Mobile app (first use) → Desktop dashboard |
| **What They See** | **Mobile (primary):** Plant health card — 3 KPIs: OEE (78%), Energy per unit (2.3 kWh/kg), Rejection Rate (14.8%); traffic light indicators; alert badge (2 new alerts) → **Desktop:** Full plant dashboard with production timeline, energy consumption graph, emission tracker, shift comparison |
| **What They Do** | Check mobile dashboard during morning plant walk; open desktop for detailed review at office; acknowledge 2 alerts (heat treatment temperature variance, compressor energy spike) |
| **System Response** | Mobile: optimized for quick scan with tap-to-drill; Desktop: full interactive dashboard with filters, date range, shift selection; alerts acknowledged and logged |
| **Emotional State** | 📱 Busy but informed — "I can see the plant pulse before I even reach the shop floor" |
| **Drop-off Mitigations** | Mobile-first design for plant managers; 3-second load time; offline mode for areas with poor connectivity; customizable KPI cards; Tamil/English language toggle |
| **Time Spent** | 5 minutes mobile; 15 minutes desktop |

#### Stage 2: Plant Process Maps

| Attribute | Detail |
|-----------|--------|
| **Screen/Page** | Process Discovery → Plant-Level Process Map |
| **What They See** | Interactive process map of the cold forging line: Wire Drawing → Phosphating → Cold Forging → Trimming → Heat Treatment → Surface Finishing → Inspection → Packaging; Each node shows: throughput, cycle time, rejection rate, energy consumption, carbon emission; Object types overlaid: Material Batch, Machine, Work Order, Quality Record; Variant analysis: 7 process variants discovered (main path + 6 rework/exception paths) |
| **What They Do** | Explore process map; click on Heat Treatment node (highest rejection rate); filter by shift (night shift shows higher rejections); compare process variants for efficiency; identify that rework loop between Inspection → Heat Treatment accounts for 23% of energy waste |
| **System Response** | Process model auto-discovered from MES/SCADA data; carbon attribution calculated per node; variant comparison table generated; AI insight: "Night shift Heat Treatment operates 15°C above optimal temperature, contributing to 38% higher rejection rate and 12% excess energy consumption" |
| **Emotional State** | 🔍 Focused — "I suspected night shift had issues, but now I can see exactly what and how much it costs us" |
| **Drop-off Mitigations** | Process map auto-generated (no manual modeling needed); familiar manufacturing terminology; color-coded for quick understanding; supervisor name overlay for accountability |
| **Time Spent** | 20-30 minutes for thorough exploration |

#### Stage 3: Bottleneck Identification

| Attribute | Detail |
|-----------|--------|
| **Screen/Page** | Performance Analysis → Bottleneck Dashboard |
| **What They See** | (1) **Throughput bottleneck:** Heat Treatment (3.2 min cycle time vs. 2.8 min target); (2) **Quality bottleneck:** Inspection station (14.8% rejection, 8% rework loop); (3) **Energy bottleneck:** Heat Treatment furnace consuming 42% of total line energy; (4) **Carbon hotspot:** Heat Treatment + associated rework = 58% of total line emissions; (5) **Root cause analysis:** Temperature controller calibration drift detected via SCADA pattern analysis |
| **What They Do** | Prioritize bottlenecks by impact (energy cost × rejection rate × emission factor); drill into heat treatment root cause; review historical trend (problem worsening over 6 weeks); assign investigation to process engineer; set improvement target |
| **System Response** | Pareto chart of bottleneck impact; root cause tree with contributing factors; historical trend with change-point detection; task assignment sent to process engineer's dashboard; target tracked against baseline |
| **Emotional State** | 💡 Clarity — "The furnace calibration drift explains everything. We've been wasting ₹4.5 lakhs per month on rework energy" |
| **Drop-off Mitigations** | Automated root cause suggestions; impact quantification in ₹ and tCO2e; task assignment integration; improvement tracking built-in |
| **Time Spent** | 15-20 minutes |

#### Stage 4: What-If Scenarios

| Attribute | Detail |
|-----------|--------|
| **Screen/Page** | Decision Intelligence → What-If Simulator |
| **What They See** | Scenario builder with pre-configured options: (1) **Scenario A:** Recalibrate furnace temperature controller (Cost: ₹50K, Impact: -8% rejection rate, -12% energy); (2) **Scenario B:** Add secondary inspection before heat treatment (Cost: ₹2L setup, Impact: -5% rejection rate, -3% energy); (3) **Scenario C:** Replace furnace with energy-efficient model (Cost: ₹45L, Impact: -25% energy, -30% emissions); (4) **Custom scenario:** Adjust any process parameter and simulate impact |
| **What They Do** | Run all three scenarios; compare outcomes; create composite scenario (A+B: recalibrate + add inspection); present results to VP Manufacturing with cost-benefit analysis |
| **System Response** | Simulation runs using historical process data + carbon attribution model; visual comparison of scenarios (bar charts, spider diagrams); ROI calculator for each scenario; AI recommendation: "Scenario A offers the best immediate ROI (payback in 2 weeks), while Scenario C provides the largest long-term emission reduction" |
| **Emotional State** | 🔮 Empowered — "I can show the VP exactly what will happen before we spend a rupee" |
| **Drop-off Mitigations** | Pre-built scenario templates for common manufacturing improvements; simulation runs in < 30 seconds; results exportable to PowerPoint; historical accuracy tracking for past simulations |
| **Time Spent** | 20-30 minutes |

#### Stage 5: Change Implementation

| Attribute | Detail |
|-----------|--------|
| **Screen/Page** | Improvement Tracker → Action Dashboard |
| **What They See** | Improvement action card: (1) Action: Recalibrate Heat Treatment furnace controller; (2) Owner: Suresh (Process Engineer); (3) Target: Reduce rejection rate from 14.8% to 10%; (4) Timeline: 2 weeks; (5) Monitoring: Daily KPI tracking vs. baseline; (6) Status: In Progress |
| **What They Do** | Approve action plan; monitor daily KPI changes post-implementation; receive automated alerts if KPIs move in wrong direction; validate improvement after stabilization period |
| **System Response** | Baseline locked at time of action start; daily automated comparison (before vs. after); statistical significance test when enough data collected; improvement certificate generated when target met |
| **Emotional State** | 📈 Validated — "Rejection rate dropped to 9.2% — better than target. And we saved ₹6.8L per month in energy" |
| **Drop-off Mitigations** | Automated before/after comparison; statistical rigor for improvement claims; celebration notification when target met; automatic update to VP's dashboard |
| **Time Spent** | 5 minutes/day during improvement period |

#### Stage 6: Weekly Review

| Attribute | Detail |
|-----------|--------|
| **Screen/Page** | Weekly Dashboard → Monday Morning Report |
| **What They See** | Auto-generated weekly report: (1) KPI summary (OEE, rejection rate, energy per unit, emissions); (2) Week-over-week trends; (3) Active improvements and progress; (4) New alerts and anomalies; (5) Top 3 AI recommendations for the coming week; (6) Shift comparison and team performance |
| **What They Do** | Review weekly report during Monday morning meeting with supervisors; discuss AI recommendations; assign actions for the week; share highlights with VP |
| **System Response** | Report auto-generated every Monday at 6 AM; printable format for shop floor posting; email summary sent to VP; KPI trends embedded in report |
| **Emotional State** | 🔄 Disciplined — "Monday reviews with the platform have become the most productive 30 minutes of my week" |
| **Drop-off Mitigations** | Automated report generation (no manual effort); mobile notification on Monday morning; print-friendly for shop floor display; consistent format builds habit |
| **Time Spent** | 30 minutes (including team discussion) |

### 7.4 Touchpoint Summary Table

| Touchpoint | Channel | Timing | Success Metric |
|------------|---------|--------|----------------|
| First login (mobile) | Mobile app | Day 1 | App opened, KPIs viewed |
| Process map exploration | Desktop | Day 1-3 | All process nodes clicked |
| First bottleneck identified | Desktop | Week 1 | Bottleneck prioritized |
| First what-if scenario | Desktop | Week 1-2 | Scenario created and shared |
| First improvement action | In-app + shop floor | Week 2-3 | Action plan approved |
| Daily KPI check | Mobile | Daily | App opened every working day |
| Monday weekly review | Desktop + print | Weekly | Report reviewed in team meeting |
| Monthly plant review | Desktop + presentation | Monthly | VP review completed |

### 7.5 Decision Points & Error States

| Decision Point | Options | Error State | Recovery |
|----------------|---------|-------------|----------|
| Bottleneck priority | Energy / Quality / Throughput / Emission | Conflicting priorities | Multi-criteria scoring framework |
| Scenario selection | Quick fix / Investment / Combined | Scenario results unrealistic | Model recalibration + historical validation |
| Action approval | Approve / Modify / Reject | VP rejects proposal | Revised scenario with additional data |
| Improvement validation | Statistically significant / Not yet | Improvement not sustained | Extended monitoring + root cause revisit |
| Alert response | Investigate / Acknowledge / Escalate | Alert fatigue | Adaptive alert thresholds |

### 7.6 Success Criteria

| Criteria | Target | Measurement |
|----------|--------|-------------|
| Daily mobile app usage | ≥ 5 days/week | App analytics |
| Bottlenecks identified | ≥ 3 per month | Feature usage |
| What-if scenarios run | ≥ 2 per month | Feature usage |
| Improvement actions completed | ≥ 1 per month | Action tracker |
| Rejection rate reduction | ≥ 5% within 6 months | KPI dashboard |
| Energy consumption reduction | ≥ 10% within 6 months | KPI dashboard |

---

## 8. Journey 6: Executive User — CEO

### 8.1 Persona Profile

**Name:** Vikram Singhania  
**Title:** Managing Director & CEO  
**Company:** JK Cement Ltd. (NSE-listed, ₹8,000 Cr revenue)  
**Location:** New Delhi / Kanpur  
**Reports to:** Board of Directors  
**Board Composition:** 12 members including 3 independent directors with ESG expertise  
**Pain Points:**
- Board demanding quarterly sustainability updates with "Celonis-quality" data
- SEBI increasing BRSR scrutiny; last filing had 3 observations
- Competitors (UltraTech, Shree Cement) publishing impressive sustainability reports
- Limited time (15 min/week max) to engage with sustainability data
- Need to tell a compelling ESG story to institutional investors (BlackRock, Vanguard increasing ESG scrutiny)

**Trigger Event:** CSO (Priya — Journey 1 persona) championed SustainOCPM adoption; CEO accessing platform for the first time before board meeting.

### 8.2 Journey Flowchart

```mermaid
flowchart TD
    A["📊 Executive Dashboard<br/>CEO-optimized view<br/>3 KPI cards"] --> B["🌱 Sustainability KPIs<br/>Scope 1/2/3 trends<br/>vs. targets vs. peers"]
    B --> C{"Issue<br/>Detected?"}
    C -->|Yes| D["🔍 Problem Drill-Down<br/>From KPI to root cause<br/>in 3 clicks"]
    C -->|No| E["✅ All Good<br/>Proceed to summary"]
    D --> F["🤖 AI Copilot Summary<br/>Natural language brief<br/>for board context"]
    E --> F
    F --> G["📑 Board Presentation<br/>One-click generation<br/>of board deck"]
    G --> H["📧 Board Pre-Read<br/>Secure sharing with<br/>board secretary"]

    D --> X1["⚠️ Urgent Issue<br/>Escalation to COO"]
    X1 -.->|Resolution| B

    style A fill:#E3F2FD,stroke:#2196F3
    style C fill:#FCE4EC,stroke:#E91E63
    style D fill:#FFF3E0,stroke:#FF9800
    style F fill:#F3E5F5,stroke:#9C27B0
    style G fill:#E8F5E9,stroke:#4CAF50
    style H fill:#E8F5E9,stroke:#4CAF50
```

### 8.3 Detailed Stage Breakdown

#### Stage 1: Executive Dashboard

| Attribute | Detail |
|-----------|--------|
| **Screen/Page** | Executive Dashboard (CEO-optimized — auto-selected based on role) |
| **What They See** | **Minimalist view with 3 hero cards:** Card 1: "Total Emissions — 2.1M tCO2e ↓8% YoY" (green); Card 2: "BRSR Compliance — 94% complete, 2 items pending" (amber); Card 3: "Sustainability Score — 78/100, Rank 3/8 in sector" (green) → Below cards: Trend sparklines for last 12 months → Bottom: "AI says: Your Scope 1 emissions are on track for the 2030 SBTi target, but Scope 3 from limestone suppliers has increased 12% — see details" |
| **What They Do** | Scan the 3 hero cards (10 seconds); read AI summary (20 seconds); notice Scope 3 amber indicator; tap to explore |
| **System Response** | Dashboard loads in < 2 seconds; data current as of last night; AI summary personalized based on recent changes and board meeting agenda; touch-optimized for iPad |
| **Emotional State** | 📊 Oriented — "Good news on Scope 1 and 2. But what's happening with limestone suppliers?" |
| **Drop-off Mitigations** | Maximum 3 KPI cards (not 30); AI summary eliminates need to interpret charts; iPad-optimized for executive usage; data freshness indicator visible |
| **Time Spent** | 1-2 minutes |

#### Stage 2: Sustainability KPIs

| Attribute | Detail |
|-----------|--------|
| **Screen/Page** | Executive Dashboard → KPI Detail View |
| **What They See** | Sustainability KPI dashboard: (1) **Scope 1:** 0.9M tCO2e — 8% below target ✅ — kiln efficiency improvements; (2) **Scope 2:** 0.4M tCO2e — 5% below target ✅ — renewable energy procurement; (3) **Scope 3:** 0.8M tCO2e — 12% above target ⚠️ — limestone and fly ash supplier emissions increased; (4) **Water:** 350 KL/tonne — on target; (5) **Waste:** 92% co-processing rate — above target; (6) **Peer comparison:** vs. UltraTech, Shree Cement, Ambuja (anonymized where needed) |
| **What They Do** | Review each KPI against target; note Scope 3 is the problem area; click on Scope 3 for drill-down; check peer comparison positioning |
| **System Response** | KPIs with traffic-light status; peer comparison from publicly available sustainability reports; trend lines showing trajectory; SBTi pathway overlay showing whether company is on track for 2030 commitment |
| **Emotional State** | 🎯 Strategic — "We're leading on Scope 1 and 2, but Scope 3 will be the board's concern. I need to understand why and have a plan" |
| **Drop-off Mitigations** | Color-coded status eliminates cognitive load; peer comparison provides competitive context; SBTi pathway makes targets tangible; AI annotation on each KPI |
| **Time Spent** | 3-5 minutes |

#### Stage 3: Problem Drill-Down

| Attribute | Detail |
|-----------|--------|
| **Screen/Page** | KPI Detail → Scope 3 Drill-Down → Supplier Analysis |
| **What They See** | **3-click drill-down path:** Click 1: Scope 3 by category (Purchased Goods: 65%, Transportation: 20%, Fuel: 15%) → Click 2: Purchased Goods by supplier (Top 5 suppliers account for 72% of Scope 3) → Click 3: Supplier #1 — Rajasthan Limestone Co. — emissions increased 23% due to switching from rail to road transport |
| **What They Do** | Follow the 3-click drill-down path; understand root cause (supplier changed transport mode); note the financial and emission impact; flag for COO/procurement discussion |
| **System Response** | Each click reveals next level of detail; breadcrumb shows drill-down path; "Share with COO" button appears contextually; AI explanation: "Rajasthan Limestone Co. switched from rail to road transport in Q3 2025 due to rail connectivity issues, increasing their per-tonne carbon footprint by 23%. Estimated annual impact: +18,400 tCO2e, +₹2.3 Cr in carbon cost if carbon pricing applies" |
| **Emotional State** | 🧐 Concerned but informed — "Clear root cause, clear impact. I'll discuss with the COO about supplier alternatives or rail logistics" |
| **Drop-off Mitigations** | 3-click maximum drill-down (never more); AI explanation in business language (not technical); impact quantified in ₹ and tCO2e; one-click share with COO |
| **Time Spent** | 2-3 minutes |

#### Stage 4: AI Copilot Summary

| Attribute | Detail |
|-----------|--------|
| **Screen/Page** | AI Copilot → Board Brief Generator |
| **What They See** | AI Copilot conversation interface (or auto-generated brief): "Vikram, here's your board sustainability brief for the upcoming meeting: **Headlines:** (1) Overall emissions reduced 8% YoY — on track for SBTi 2030 target; (2) Scope 3 increased 12% due to limestone supplier transport shift — mitigation plan recommended; (3) BRSR filing 94% complete — 2 items pending (water recycling data from Nimbahera plant); (4) Sector ranking improved from #4 to #3 among top 8 cement companies. **Recommended Board Discussion Topics:** (1) Scope 3 supplier engagement strategy; (2) Carbon pricing readiness (potential impact: ₹45 Cr/year); (3) Water stewardship at arid-region plants. **Risk Flag:** If Scope 3 trend continues, JK Cement will miss 2030 target by 15%. Recommend board approval for supplier sustainability program (₹5 Cr investment, 3-year payback)." |
| **What They Do** | Read AI brief; ask follow-up question ("What's UltraTech doing about Scope 3?"); approve brief for board presentation generation; forward brief to CSO for fact-checking |
| **System Response** | Follow-up answers drawn from public disclosures + industry intelligence; brief editable inline; "Generate Board Presentation" button prominent; CSO notification sent |
| **Emotional State** | 💼 Prepared — "This is exactly what I need for the board. I sound like I have deep command of the sustainability data" |
| **Drop-off Mitigations** | Brief written in CEO language (not technical); competitive intelligence adds strategic value; one-click presentation generation; fact-check workflow built-in |
| **Time Spent** | 3-5 minutes reading + 1-2 minutes follow-up questions |

#### Stage 5: Board Presentation

| Attribute | Detail |
|-----------|--------|
| **Screen/Page** | Presentation Mode → Board Deck |
| **What They See** | Auto-generated board presentation (12 slides): Slide 1: Executive Summary; Slide 2: Emission Performance Dashboard; Slide 3: Scope 1 & 2 Deep Dive; Slide 4: Scope 3 Challenge & Plan; Slide 5: BRSR Compliance Status; Slide 6: Peer Benchmarking; Slide 7: Financial Impact of Carbon Pricing; Slide 8: Supplier Sustainability Program Proposal; Slide 9: Water & Waste Performance; Slide 10: SBTi Pathway Progress; Slide 11: Key Risks & Mitigations; Slide 12: Board Decisions Required |
| **What They Do** | Review auto-generated deck; make minor edits to language; add personal commentary to key slides; approve for board pre-read distribution |
| **System Response** | PPTX generated with JK Cement branding; PDF version auto-generated; each slide has speaker notes with additional data points; appendix with detailed data for board member deep-dives |
| **Emotional State** | 🏆 Confident — "This presentation would have taken my team 2 weeks to prepare. It's generated in minutes with better data than we've ever had" |
| **Drop-off Mitigations** | Company branding pre-configured; slide order customizable; speaker notes comprehensive; appendix auto-generated; version comparison for iterative edits |
| **Time Spent** | 10-15 minutes to review and customize |

#### Stage 6: Board Pre-Read Sharing

| Attribute | Detail |
|-----------|--------|
| **Screen/Page** | Share → Board Distribution |
| **What They See** | Sharing options: (1) Secure link (password-protected, expiring, view-only); (2) Email to board secretary with cover note; (3) Board portal upload (integration with Diligent/BoardEffect); (4) PDF download for manual distribution; (5) Viewer analytics (who viewed, time spent, which slides) |
| **What They Do** | Send secure link to board secretary with auto-generated cover email; request CSO to review before distribution; schedule pre-read for "5 days before board meeting" |
| **System Response** | Secure link generated with 14-day expiry; cover email drafted with key highlights; viewer analytics activated; calendar reminder set for CSO review; board meeting countdown displayed |
| **Emotional State** | ✅ Complete — "Board prep done in under 30 minutes. Time for coffee before the next meeting" |
| **Drop-off Mitigations** | One-click secure sharing; auto-generated cover note; viewer analytics for follow-up; board portal integration; audit trail for compliance |
| **Time Spent** | 2-3 minutes |

### 8.4 Touchpoint Summary Table

| Touchpoint | Channel | Timing | Success Metric |
|------------|---------|--------|----------------|
| First executive dashboard view | iPad app | Day 1 | 3 KPI cards viewed |
| AI brief generation | In-app | Before board meetings | Brief generated and reviewed |
| Board presentation generation | In-app → PPTX | 7 days before board | Presentation approved |
| Board pre-read distribution | Secure link / email | 5 days before board | All board members viewed |
| Post-board action items | In-app notifications | After board meeting | Actions assigned to CSO/COO |
| Quarterly sustainability review | Executive dashboard | Quarterly | KPIs reviewed, decisions made |
| Investor presentation refresh | Presentation mode | Ad-hoc | Investor deck updated |

### 8.5 Decision Points & Error States

| Decision Point | Options | Error State | Recovery |
|----------------|---------|-------------|----------|
| KPI alert level | Green (proceed) / Amber (investigate) / Red (escalate) | Data staleness | Data freshness indicator + manual refresh |
| Drill-down depth | 1 click / 2 clicks / 3 clicks max | Too much detail | AI summary at each level |
| AI brief accuracy | Approve / Edit / Regenerate | Hallucinated insight | Fact-check flag + CSO review workflow |
| Presentation scope | Standard / Custom / Investor-specific | Wrong audience tone | Template selection with audience preview |
| Sharing security | Link / Email / Portal / PDF | Unauthorized access | Expiring links + view-only + watermark |

### 8.6 Success Criteria

| Criteria | Target | Measurement |
|----------|--------|-------------|
| Time to board-readiness | < 30 minutes | Session duration tracking |
| Executive dashboard visits | ≥ 4x per month | App analytics |
| AI Copilot usage | ≥ 1x per board cycle | Feature usage |
| Board presentation generated | ≥ 1x per quarter | Feature usage |
| Board satisfaction with sustainability reporting | ≥ 9/10 | Post-board survey |
| CEO platform advocacy | References platform in public forums | PR/media tracking |

---

## 9. Cross-Journey Interaction Points

### 9.1 Inter-Persona Collaboration Map

The six user journeys don't exist in isolation. They interact at critical points where insights, decisions, and data flow between personas.

```mermaid
flowchart TD
    CSO["🌱 CSO<br/>Priya Sharma"]
    CEO["👔 CEO<br/>Vikram Singhania"]
    PM["🏭 Plant Manager<br/>Rajesh Patel"]
    VP["📈 VP Operations<br/>Stefan Müller"]
    ESG["📊 ESG Analyst<br/>Ananya K."]
    PROF["🔬 Professor<br/>Dr. Weber"]

    PM -->|Weekly KPI Report| CSO
    CSO -->|BRSR Draft Review| CEO
    CEO -->|Board Decisions| CSO
    CSO -->|Improvement Targets| PM
    PM -->|Process Data| ESG
    ESG -->|Benchmark Report| CSO
    ESG -->|Industry Insights| VP
    VP -->|SAP Data Feed| PM
    PROF -->|Research Validation| CSO
    CSO -->|Industry Data| PROF

    style CSO fill:#E8F5E9,stroke:#4CAF50
    style CEO fill:#E3F2FD,stroke:#2196F3
    style PM fill:#FFF3E0,stroke:#FF9800
    style VP fill:#F3E5F5,stroke:#9C27B0
    style ESG fill:#FCE4EC,stroke:#E91E63
    style PROF fill:#FFF9C4,stroke:#FFC107
```

### 9.2 Shared Touchpoint Matrix

| Touchpoint | CSO | CEO | Plant Mgr | VP Ops | ESG Analyst | Professor |
|------------|-----|-----|-----------|--------|-------------|-----------|
| Executive Dashboard | ✅ Views | ✅ Primary | ❌ | ✅ Views | ❌ | ❌ |
| Process Discovery | ✅ Reviews | ❌ | ✅ Primary | ✅ Reviews | ✅ Reviews | ✅ Research |
| Carbon Intelligence | ✅ Primary | ✅ Summary | ✅ Plant-level | ✅ Enterprise | ✅ Multi-client | ✅ Research |
| BRSR Reporting | ✅ Primary | ✅ Approves | ❌ | ❌ | ✅ Multi-client | ❌ |
| AI Copilot | ✅ Analysis | ✅ Summaries | ⚡ Alerts | ✅ Analysis | ✅ Insights | ✅ Research |
| Presentation Mode | ✅ Creates | ✅ Presents | ❌ | ✅ Creates | ✅ Client decks | ❌ |
| What-If Scenarios | ✅ Strategic | ❌ | ✅ Operational | ✅ Strategic | ❌ | ✅ Validation |
| Conformance Checking | ✅ Compliance | ❌ | ✅ Operational | ✅ Enterprise | ✅ Assessment | ✅ Research |

### 9.3 Data Flow Between Journeys

| From | To | Data/Artifact | Trigger | Frequency |
|------|----|---------------|---------|-----------|
| Plant Manager | CSO | Weekly plant KPI reports | Automated Monday report | Weekly |
| CSO | CEO | BRSR completion status, sustainability KPIs | Dashboard refresh | Real-time |
| CEO | CSO | Board decisions, new targets | Post-board meeting | Quarterly |
| CSO | Plant Manager | Emission reduction targets, improvement mandates | Target setting | Quarterly |
| ESG Analyst | CSO | Benchmark reports, framework compliance status | QBR delivery | Quarterly |
| Plant Manager | ESG Analyst | Process data, emission data for reporting | Data sync | Monthly |
| VP Operations | Platform | SAP event log data | Automated extraction | Daily/Real-time |
| Professor | CSO | Methodology validation, research insights | Research milestone | Semi-annual |

### 9.4 Escalation Paths

| Trigger | Escalation From | Escalation To | Platform Support |
|---------|----------------|---------------|------------------|
| Critical emission anomaly | Automated alert | Plant Manager → CSO → CEO | Alert priority system with escalation timer |
| BRSR data gap | CSO | Plant Manager | Data request workflow with deadline tracking |
| Board query on sustainability | CEO | CSO → AI Copilot | Real-time AI brief generation |
| Client data quality issue | ESG Analyst | Client contact | Data quality remediation workflow |
| Regulatory change | System alert | CSO → Legal → CEO | Compliance impact assessment tool |
| Research methodology question | Professor | Research team lead | Research portal Q&A system |

---

## 10. Journey Analytics & Measurement Framework

### 10.1 Journey Health Metrics

| Metric | Definition | Target | Measurement Method |
|--------|------------|--------|-------------------|
| **Time to First Value (TTFV)** | Time from sign-up to first meaningful insight | < 30 min (sample), < 7 days (own data) | Event tracking: sign-up → first insight interaction |
| **Activation Rate** | % of sign-ups who complete Aha Moment stage | > 60% | Milestone completion tracking |
| **Engagement Depth** | Average features used per session | ≥ 3 features | Session analytics |
| **Retention (D7)** | % of users returning within 7 days | > 70% | Cohort analysis |
| **Retention (D30)** | % of users returning within 30 days | > 50% | Cohort analysis |
| **Expansion Rate** | % of users who invite team members | > 40% within 30 days | User management events |
| **NPS** | Net Promoter Score | ≥ 50 | In-app survey (day 30, day 90) |
| **CSAT per Journey Stage** | Satisfaction at each journey stage | ≥ 4/5 at every stage | Contextual micro-surveys |
| **Feature Adoption Velocity** | Time from availability to first use of new features | < 14 days | Feature launch tracking |
| **Journey Completion Rate** | % of users who reach the final stage of their journey | > 30% within 90 days | Funnel analytics |

### 10.2 Drop-Off Analysis Framework

| Stage | Expected Drop-Off | Acceptable Rate | Alert Threshold | Intervention |
|-------|-------------------|-----------------|-----------------|--------------|
| Landing → Sign-up | Natural filtering | 85% | > 90% | A/B test CTA, messaging |
| Sign-up → Wizard Complete | Friction | 20% | > 30% | Simplify wizard, add skip options |
| Wizard → First Analysis | Activation barrier | 15% | > 25% | Enhanced onboarding, proactive help |
| First Analysis → Aha Moment | Value gap | 25% | > 35% | Better sample data, guided tours |
| Aha Moment → Engagement | Commitment threshold | 30% | > 40% | Follow-up emails, CS outreach |
| Engagement → Expansion | Organizational friction | 40% | > 55% | ROI documentation, champion toolkit |

### 10.3 Journey-Specific KPI Dashboard

```
┌─────────────────────────────────────────────────────────┐
│                 JOURNEY HEALTH DASHBOARD                 │
├─────────────┬──────┬──────┬──────┬──────┬──────┬───────┤
│ Metric      │ CSO  │ Prof │ VP   │ ESG  │ PM   │ CEO   │
├─────────────┼──────┼──────┼──────┼──────┼──────┼───────┤
│ TTFV        │ 25m  │ 3hr  │ 4wk  │ 1wk  │ 20m  │ 2m    │
│ Activation  │ 65%  │ 90%  │ 85%  │ 70%  │ 75%  │ 95%   │
│ D7 Retain   │ 72%  │ N/A  │ 80%  │ 78%  │ 85%  │ 60%   │
│ D30 Retain  │ 55%  │ N/A  │ 75%  │ 65%  │ 80%  │ 45%   │
│ NPS         │ 52   │ 70   │ 65   │ 58   │ 48   │ 72    │
│ Expansion   │ 45%  │ N/A  │ 60%  │ 30%  │ 20%  │ 10%   │
│ Health      │ 🟢   │ 🟢   │ 🟢   │ 🟡   │ 🟡   │ 🟢    │
└─────────────┴──────┴──────┴──────┴──────┴──────┴───────┘
```

### 10.4 A/B Testing Roadmap

| Test | Hypothesis | Journey Affected | Metric | Priority |
|------|-----------|-----------------|--------|----------|
| Wizard length (3 vs. 4 vs. 5 steps) | Fewer steps → higher completion | CSO, PM | Wizard completion rate | P0 |
| Sample data complexity (simple vs. realistic) | Realistic data → better Aha Moment | CSO, PM | Aha Moment conversion | P0 |
| AI Copilot prominence (sidebar vs. overlay vs. inline) | Inline → higher engagement | CEO, ESG | Copilot usage rate | P1 |
| Research portal depth (summary vs. full) | Summary-first → faster orientation | Professor | Review completion time | P1 |
| Demo personalization level (industry vs. company-specific) | Company-specific → higher PoC conversion | VP Ops | PoC conversion rate | P1 |
| Presentation template options (3 vs. 8 vs. 15) | 8 templates → best balance | CEO, ESG | Presentation generation rate | P2 |
| Mobile vs. desktop first experience for plant managers | Mobile-first → higher daily usage | PM | DAU | P2 |

---

## Appendix A: Journey Mapping Methodology

This document follows the **Jobs-to-be-Done (JTBD)** framework combined with **Service Blueprint** methodology. Each journey maps:

1. **Frontstage actions:** What the user sees and does
2. **Backstage processes:** What the system does behind the scenes
3. **Support processes:** What the support/CS team does
4. **Physical evidence:** Screens, emails, documents the user encounters
5. **Emotional mapping:** How the user feels at each stage

### References

- Kalbach, J. (2016). *Mapping Experiences*. O'Reilly Media.
- Christensen, C. (2016). *Competing Against Luck*. HarperBusiness.
- van der Aalst, W.M.P. (2016). *Process Mining: Data Science in Action*. Springer.
- Nielsen Norman Group. (2024). *Journey Mapping 101*.

---

## Appendix B: Persona Research Sources

| Persona | Research Method | Sample Size | Key Insight |
|---------|----------------|-------------|-------------|
| CSO (Indian Mfg) | Interviews + CII survey | 15 CSOs | BRSR compliance is #1 pain point; spreadsheet fatigue universal |
| Research Reviewer | Academic conference feedback | 8 professors | Reproducibility is non-negotiable; LaTeX-quality rendering expected |
| VP Operations (Swiss) | HANNOVER MESSE interviews | 12 VPs | SAP integration is table stakes; carbon attribution is differentiator |
| ESG Analyst | Deloitte/EY/KPMG consultant interviews | 20 consultants | Multi-client management is biggest productivity drain |
| Plant Manager | Factory floor shadowing | 6 plant managers | Mobile-first is critical; 5-minute attention span; ₹ impact resonates |
| CEO | Executive roundtable | 5 CEOs | 3-KPI maximum; AI summary preferred over dashboards; board prep is time-critical |

---

## Appendix C: Accessibility Considerations

| Consideration | Implementation | Journeys Affected |
|---------------|----------------|-------------------|
| Screen reader support | ARIA labels on all interactive elements | All |
| Color-blind safe palettes | Traffic lights + text labels (not color alone) | All |
| Low-bandwidth mode | Progressive image loading, offline-capable mobile | PM, CSO |
| Multi-language | Hindi, English, German, French | CSO (Hindi), VP (German), ESG (English) |
| Large text mode | System font size respected, minimum 14px | CEO (iPad usage) |
| Keyboard navigation | Full keyboard navigability, visible focus states | Professor, ESG |
| Right-to-left support | Future consideration for Middle East expansion | None (current) |

---

*This document is part of the SustainOCPM Product Architecture Series. For information architecture and navigation design, see [INFORMATION_ARCHITECTURE.md](./INFORMATION_ARCHITECTURE.md). For technical specifications, see [TECHNICAL_ARCHITECTURE.md](./TECHNICAL_ARCHITECTURE.md).*

---

**Document Revision History**

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0.0 | 2026-06-16 | Product Design Team | Initial comprehensive journey maps for 6 personas |
