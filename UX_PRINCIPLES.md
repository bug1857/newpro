# SustainOCPM UX Principles

This document defines the core user experience (UX) and user interface (UI) principles for the SustainOCPM platform. These principles ensure that complex object-centric process mining and sustainability calculations are communicated with maximum clarity, high accessibility, and zero ambiguity.

Cross-References:
- Functional Requirements: [PRODUCT_REQUIREMENTS_DOCUMENT.md](./PRODUCT_REQUIREMENTS_DOCUMENT.md)
- User Flows & Persona Journeys: [USER_JOURNEYS.md](./USER_JOURNEYS.md)
- Navigational Hierarchy: [INFORMATION_ARCHITECTURE.md](./INFORMATION_ARCHITECTURE.md)
- Styling Guidelines: [DESIGN_SYSTEM.md](./DESIGN_SYSTEM.md)

---

## 1. Navigation Principles

SustainOCPM must support dense workspaces while allowing users to transition between organizational boundaries smoothly.

*   **Persistent Context Header**:
    *   **Organization & Workspace Selector**: Placed at the top-left of the persistent global navigation bar.
    *   **Hierarchy Pattern**: Selection flows from Organization (Tenant) $\rightarrow$ Project/Site $\rightarrow$ Workspace.
    *   **State Persistence**: Selected tenant parameters must map directly to URL query strings (`?org=X&workspace=Y`). Reloading or sharing a URL must restore the exact workspace context.
*   **Three-Level Navigation Menu**:
    *   *Level 1 (Global Sidebar)*: Icon-only switchers (Log Ingestion, Discovery, Conformance, BRSR Reporting, Administration).
    *   *Level 2 (Contextual Sidebar)*: Collapsible text labels for sub-views (e.g., in Discovery: Graph View, Variant Explorer, Attribute Analysis).
    *   *Level 3 (In-View Tabs)*: Horizontal tabs segmenting content within a single page (e.g., Map vs. Table views).
*   **Context Preservation**: Switching views must preserve view states (e.g., active filters, zoom coordinates in the process mining graph) using local state memory, preventing progress loss during exploration.

---

## 2. Decision-Making & Executive UX Principles

Manufacturing executives and sustainability officers require clear, actionable data views to direct interventions without cognitive overload.

*   **Progressive Disclosure Hierarchy**:
    1.  *Tier 1 (Executive Summary)*: Single-value metrics cards at the top of the viewport (e.g., Total Scope 1/2/3 Carbon, Discovered Bottleneck Counts, Overall Conformance Score).
    2.  *Tier 2 (Interactive Visualizations)*: Drill-down process graphs with overlay filters.
    3.  *Tier 3 (Granular Data Tables)*: Raw logs and audit trails, accessible via a bottom drawer or expandable rows.
*   **Carbon Hotspot & Bottleneck Prioritization**:
    *   **Visual Dominance**: Use warning highlights (`color-warning` and `color-error` tokens from [DESIGN_SYSTEM.md](./DESIGN_SYSTEM.md)) only for nodes or paths exceeding defined ESG/operational thresholds.
    *   **Actionability**: Hotspot nodes must support mouse hovers or clicks that trigger a side-sheet. The side-sheet details the root cause and provides a one-click action to run an optimization simulation.

---

## 3. Data Visualization Principles

Object-Centric Process Mining (OCPM) graphs involve multiple object types (e.g., Orders, Items, Invoices, Deliveries) and events, demanding strict visualization rules.

```mermaid
graph TD
    classDef eventNode fill:#EFF6FF,stroke:#2563EB,stroke-width:2px,rx:20,ry:20;
    classDef objectNode fill:#F9FAFB,stroke:#111827,stroke-width:2px;
    classDef highCarbon fill:#FEE2E2,stroke:#DC2626,stroke-width:2px,stroke-dasharray: 5 5;

    E1["Event: Create Order"]:::eventNode
    E2["Event: Pick Item"]:::eventNode
    E3["Event: Ship Item"]:::eventNode
    
    O1["Object: Sales Order"]:::objectNode
    O2["Object: Line Item"]:::objectNode
    O3["Object: Delivery"]:::objectNode
    
    O1 -.-> E1
    E1 --> O2
    O2 --> E2
    E2 --> O3
    O3 --> E3:::highCarbon
    
    style E3 fill:#FEE2E2,stroke:#DC2626
```

### Visual Encoding Matrix

| Graph Element | Shape | Line / Stroke Pattern | Color Coding | Accessibility Text / Label |
| :--- | :--- | :--- | :--- | :--- |
| **Event Node** | Circle / Oval | Solid | Light Blue background (`#EFF6FF`), dark text | Event Name inside node |
| **Object Node** | Rectangle | Solid, heavy | Muted gray background, dark text | Object Type Name inside node |
| **Normal Process Path** | Edge Arrow | Solid, regular width | Muted Gray (`#E5E7EB`) | Event Count (e.g., `x450`) |
| **Bottleneck Path** | Edge Arrow | Solid, double width | Warning Orange (`#F59E0B`) | Duration Delay (e.g., `+4.2 hrs`) |
| **High-Carbon Path** | Edge Arrow | Dashed / Patterned | Error Red (`#DC2626`) | Carbon Value (e.g., `12.4 kg CO2e`) |

### Color-Independent Usability
*   **Dual Coding**: Always combine color shifts with secondary visual indicator variations (e.g., dashed lines for high carbon, thicker lines for high duration).
*   **Contrast Safeguards**: Ensure path labels have contrasting background badges to prevent legibility issues when overlaying intersecting path lines.

---

## 4. Accessibility & Onboarding Principles

Onboarding friction must be minimized to ensure rapid system adoption, while maintaining strict keyboard and screen reader accessibility.

*   **Guided Walkthrough Overlays**:
    *   Introduce platform concepts using contextual, dismissible callout elements.
    *   Interactive walkthrough overlays must shift focus dynamically to the active target element and block other clicks to prevent navigation errors.
*   **Frictionless Workspace Setup**:
    *   **One-Click Demo Logs**: Always provide a pre-loaded sample dataset (e.g., "Standard Manufacturing Event Log") so users can explore OCPM discovery features before uploading custom files.
*   **Screen Reader Compatibility**:
    *   All SVG-based process mining diagrams must have a twin `aria-describedby` table element, allowing screen readers to traverse process flows as structured, text-based edge tables.

---

## 5. AI Copilot & Explainability Principles

SustainOCPM's AI Copilot must build user trust through calculation transparency and clear explanations of machine learning outputs.

*   **Formula & Calculation Transparency**:
    *   Every carbon attribution value or bottleneck score must show a "How this is calculated" button.
    *   Clicking this button reveals a side-drawer displaying the raw inputs, matching Emission Factors (e.g., DEFRA, GHG Protocol), and the algebraic formula used.
*   **Copilot Attribution & Confidence Scores**:
    *   **Data Citations**: AI recommendations must explicitly list the column names and database sources parsed to build the response.
    *   **Confidence Indicators**: Display high/medium/low confidence badges based on schema completeness and validation quality.
*   **LLM Limitation Banner**:
    *   A persistent, subtle footer label in the Copilot pane must state: *"SustainOCPM AI utilizes Large Language Models. Please verify critical calculations before engineering interventions."*

---

## 6. Error Recovery & Trust Principles

Error handling must empower users to self-correct problems, avoiding confusing system-level codes.

*   **Actionable Error Structure**:
    *   *The Problem*: Plain-language explanation of what went wrong (no stack traces).
    *   *The Cause*: Why it happened (e.g., "The CSV file contains a timestamp in an unrecognized format").
    *   *The Recovery Action*: A clear button pointing directly to the fix (e.g., "Edit Timestamp Format" or "Re-upload CSV").
*   **Data Import Fallbacks**:
    *   If a row fails validation during ingestion, isolate the row to a "Failing Rows Sandbox" rather than rejecting the entire log. This allows users to patch fields inline and continue.

---

## 7. Persona-Specific UX Principles

SustainOCPM caters to diverse target audiences, each requiring distinct interaction patterns.

### Persona Interaction Strategy

| Target Persona | Key UX Objective | Core UI Requirement | Specialized Feature Access |
| :--- | :--- | :--- | :--- |
| **First-Time Operations Manager** | Minimize configuration friction and build confidence. | Simple wizard flows, inline definitions of process mining terms. | Demo Sandbox mode, automated column mapper. |
| **Research Reviewer** | Verify adherence to OCPM academic methodologies. | Formal process mining indicators, mathematical descriptions. | Petri Net/BPMN export, OCEL 2.0 conformance audits. |
| **Grant Evaluator** | Assess Indo-Swiss project impact and execution progress. | High-level metrics summaries, ESG target progress tracking. | Socio-Economic impact indicators, BRSR compliance generators. |
| **Sustainability Officer** | Audit and verify carbon accounting methodologies. | Audit logs, emission factor databases, Scope 1/2/3 breakdown tables. | Emissions factors database view, compliance report exporter. |
