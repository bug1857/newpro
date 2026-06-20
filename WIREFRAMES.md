# SustainOCPM Wireframe Specifications

This document defines the wireframe layout, component positioning, interface zones, and primary actions for the 12 core pages of the SustainOCPM platform. All layout metrics, typography tokens, and spacing parameters follow the specifications defined in [DESIGN_SYSTEM.md](./DESIGN_SYSTEM.md) and align with the navigation structure in [INFORMATION_ARCHITECTURE.md](./INFORMATION_ARCHITECTURE.md).

---

## 1. Home Page

### Purpose
Acts as the landing hub, log ingestion portal, schema mapping wizard workspace, and recent workspace activity monitor.

### Sections
- **Global Header**: Platform branding, global search, quick-action center, workspace switcher, and profile controls.
- **Onboarding Banner**: Dynamic platform welcome banner with a step-by-step progress checklist for new users.
- **Log Ingestion Zone**: Drag-and-drop ingestion interface supporting OCEL 2.0 (JSON/XML) and legacy CSV formats.
- **Schema Mapping Pane**: Interactive columns detailing source field mappings to event/object schemas.
- **Recent Workspaces Panel**: Sortable and filterable data table containing recently opened workspaces with process health metadata.
- **System Activity Tracker**: Live background task runner displaying parsing, model generation, and carbon attribution progress.

### Component Layout
```
+--------------------------------------------------------------------------------------------------------------+
| [NavBar] Logo | Search (Ctrl+K) | Global Settings | Profile | Theme Switcher                                 |
+--------------------------------------------------------------------------------------------------------------+
| Welcome & Active Workspace Selector: [Dropdown: Select Workspace] | [Button: Create Workspace]               |
+------------------------------------------------------------------------------------+-------------------------+
| Ingestion & Mapping Panel (8 columns)                                              | System Status (4 cols)  |
| +--------------------------------------------------------------------------------+ | +---------------------+ |
| | [Upload Wizard] Ingest OCEL 2.0 / CSV log file (Drag & drop zone or Browse)   | | | [Alert Panel]       | |
| +--------------------------------------------------------------------------------+ | | Active parsing tasks  | |
| | [Schema Mapping Wizard] Source Column --> Event/Object Property Map            | | | Carbon index status   | |
| +--------------------------------------------------------------------------------+ | +---------------------+ |
| | [Data Table] Preview of ingested data rows (first 10 sample lines)             | | [Quick Reference]     | |
| +--------------------------------------------------------------------------------+ | - Help Docs & Guides  | |
+------------------------------------------------------------------------------------+-------------------------+
| Recent Workspaces & Activity (12 columns)                                                                    |
| +----------------------------------------------------------------------------------------------------------+ |
| | [Data Table] Workspace Name | Last Modified | Ingested Objects | Carbon Base (tCO2e) | Status | Actions   | |
| +----------------------------------------------------------------------------------------------------------+ |
+--------------------------------------------------------------------------------------------------------------+
```

### Primary Actions
- **Upload Log**: Trigger file picker or handle drag-and-drop log files.
- **Initialize Mapping**: Auto-map schema variables based on header recognition.
- **Confirm Ingestion**: Commit schema-mapped event log to active database instance.
- **Open Workspace**: Transition view state to selected workspace dashboard.

### Navigation
- **Forward**: Navigate to `Dashboard` upon successful file mapping/workspace selection.
- **Sub-pages**: Settings page via global header icon; documentation page via quick reference links.

---

## 2. Dashboard Page

### Purpose
Executive hub providing high-level operational overview, carbon footprints, ESG compliance rates, and process intelligence summary metrics.

### Sections
- **Sidebar**: Persistent left-hand global navigation bar.
- **Dashboard Header**: Current workspace selector, active time-range filter, and global data export utility.
- **KPI Summary Grid**: Horizontal row of high-contrast cards displaying core operational metrics.
- **Discovery Flow Overview**: Low-complexity interactive process map showing critical path bottlenecks.
- **Attribute Analytics Area**: Dual split visualizers tracking emissions trends vs. process throughput.
- **Actionable Insights Panel**: Right-hand column displaying prioritize-by-carbon-reduction opportunities.

### Component Layout
```
+---+----------------------------------------------------------------------------------------------------------+
| S | [NavBar] Workspace: Manufacturing Hub | Filters: [Past 30 Days] | [Export PDF/Report]                    |
| i +----------------------------------------------------------------------------------------------------------+
| d | [Breadcrumbs] Home > Dashboard                                                                           |
| e +------------------------------------+------------------------------------+--------------------------------+
| b | [Metric Card] Process Lead Time   | [Metric Card] Scope 1/2/3 Carbon   | [Metric Card] ESG Conformance  |
| a | 14.2 Days (-1.2% MoM)              | 12,450 tCO2e (+0.8% MoM)           | 94.2% Compliance Rate          |
| r +------------------------------------+------------------------------------+--------------------------------+
|   | Discover Map Summary (8 columns)                                        | Insights Desk (4 columns)      |
|   | +---------------------------------------------------------------------+ | +----------------------------+ |
|   | | [Process Graph] Discovered Process Flow (Primary variant only)      | | | [Recommendation Panel]     | |
|   | | Shows main flow nodes and path volumes                              | | | Carbon Hotspot Alert:      | |
|   | +---------------------------------------------------------------------+ | | Supplier X logistics path  | |
|   | | [Chart Container] Operational Volume vs. Carbon Footprint (Trend)   | | | exceeds threshold.         | |
|   | +---------------------------------------------------------------------+ | +----------------------------+ |
+---+-------------------------------------------------------------------------+--------------------------------+
```

### Primary Actions
- **Change Workspace**: Switch log context globally.
- **Adjust Time Filter**: Refilter data across all charts.
- **Trigger Report Export**: PDF or Excel export of active dashboard layout components.
- **Dismiss Alert**: Acknowledge recommended carbon mitigation workflows.

### Navigation
- **Interactive**: Clicking on "Discover Map Summary" redirects to `Process Discovery`.
- **Alert Links**: Clicking on "Carbon Hotspot Alert" redirects to `Supplier Intelligence`.

---

## 3. Process Discovery Page

### Purpose
Deep-dive explorer for Object-Centric Process Mining (OCPM) model visualization, variant analysis, and bottleneck discovery.

### Sections
- **Interactive Filter Bar**: Node filtering by activity name, frequency sliders, and object-type selectors (e.g., Order, Item, Delivery).
- **Process Canvas**: Multi-object OCPM process flow graph visualizer with zoom/pan controls.
- **Variant Explorer**: Side control pane listing discovered variant paths sorted by frequency and lead time.
- **Bottom Data Sheet**: Paginated details table showcasing event instances matching the selected path/node.

### Component Layout
```
+---+----------------------------------------------------------------------------------------------------------+
| S | [NavBar] Discovery Hub | Filters: [Object Selection: Orders, Items] | Zoom: [ - 100% + ] [Fit Screen]    |
| i +----------------------------------------------------------------------------------------------------------+
| d | Control Bar: [Filter Activity] | Threshold: [ =================== 75% ] | View: [Graph / Tabular Data]   |
| e +----------------------------------------------------------------------+-----------------------------------+
| b | OCPM Graph Workspace (9 columns)                                     | Discovered Variants (3 columns)   |
| a | +------------------------------------------------------------------+ | +-------------------------------+ |
| r | | [Process Graph] Multi-Object Flow Canvas                         | | | [Data Table]                  | |
|   | | Displays interconnected nodes of multiple object types (OCEL)   | | | Variant 1 (45%) | 12d Avg     | |
|   | | Highlighted red nodes = High lead-time bottlenecks               | | | Variant 2 (20%) | 18d Avg     | |
|   | +------------------------------------------------------------------+ | | Variant 3 (10%) | 24d Avg     | |
|   | | [Data Table] Selected Node Event Details (Filtered instances)    | | +-------------------------------+ |
|   | +------------------------------------------------------------------+ | [Explainability Panel] Node details|
+---+----------------------------------------------------------------------+-----------------------------------+
```

### Primary Actions
- **Filter Log**: Toggle on/off specific object types in the OCEL model view.
- **Adjust Threshold Slider**: Simplify graph density by removing infrequent paths.
- **Toggle Variant Selection**: Focus process canvas highlighting on a specific process path variant.
- **Inspect Node**: Single-click a node to load event properties into the Bottom Data Sheet.

### Navigation
- **Graph to Conformance**: Direct action button to evaluate conformance against discovered variant.
- **Copilot Query**: Highlight path to pass event path context to the dynamic AI Copilot sidebar panel.

---

## 4. Conformance Intelligence Page

### Purpose
Compares discovered actual process behavior with target normative models, identifying process deviations and regulatory violations.

### Sections
- **Normative Model Importer**: Workspace controls to upload BPMN 2.0 models or select established process templates.
- **Conformance Dashboard**: Metric cards tracking overall fitness, precision, and compliance scores.
- **Deviation Analyzer**: Visual process flow highlighting non-conforming paths, skipped activities, and visual loopbacks.
- **Compliance Audit Table**: List of non-conforming process instances categorized by severity and financial/legal risk.

### Component Layout
```
+---+----------------------------------------------------------------------------------------------------------+
| S | [NavBar] Conformance Hub | Active Normative Model: [BPMN_OrderToCash_v3] | [Button: Edit Reference Model] |
| i +----------------------------------------------------------------------------------------------------------+
| d | [Breadcrumbs] Home > Conformance Intelligence                                                            |
| e +------------------------------------+------------------------------------+--------------------------------+
| b | [Metric Card] Model Fitness        | [Metric Card] Model Precision      | [Metric Card] Deviations Count |
| a | 88.5% (Target: >95%)               | 91.2% (Target: >90%)               | 1,240 Violations Identified    |
| r +------------------------------------+------------------------------------+--------------------------------+
|   | Deviation Process Map (8 columns)                                       | Deviation Severity (4 columns) |
|   | +---------------------------------------------------------------------+ | +----------------------------+ |
|   | | [Process Graph] Normative Model vs. Discovered Log Overlay          | | | [Alert Panel]              | |
|   | | Green = Conforming | Red = Non-conforming path (SLA Violations)      | | | - SLA Bypass (High)        | |
|   | +---------------------------------------------------------------------+ | | - Missing Approval (Crit)  | |
|   | | [Data Table] Audit Trail of Non-Conforming Event Instances          | | | - Out-of-Sequence (Low)    | |
|   | +---------------------------------------------------------------------+ | +----------------------------+ |
+---+-------------------------------------------------------------------------+--------------------------------+
```

### Primary Actions
- **Upload Reference BPMN**: Ingest normative process definitions to evaluate deviations.
- **Set Conformance Parameters**: Configure rules for what constitutes critical vs. minor deviations.
- **Export Audit Log**: Download a structured compliance report for regulatory auditors.

### Navigation
- **Inspect Deviating Cases**: Double-clicking an audit row navigates to the instance view on the Process Discovery page.

---

## 5. Carbon Intelligence Page

### Purpose
Attributes Scope 1, 2, and 3 greenhouse gas emissions to specific process steps, objects, and variants to identify carbon hotspots.

### Sections
- **Carbon Overview Metrics**: Cards detailing total footprint, emission intensity per unit, and offset statuses.
- **Carbon Flow Diagram**: Process map where edge thickness maps to carbon emissions volume instead of event frequency.
- **Emissions Contribution Chart**: Multi-variable breakdown of emissions by resource type, machine, or process step.
- **Mitigation Recommendations**: Interactive scenario planner cards predicting emission drops if optimizations are applied.

### Component Layout
```
+---+----------------------------------------------------------------------------------------------------------+
| S | [NavBar] Carbon Intelligence | Scope: [All Scopes] | View Mode: [CO2e Volume / Intensity per Object]     |
| i +----------------------------------------------------------------------------------------------------------+
| d | [Breadcrumbs] Home > Carbon Intelligence                                                                  |
| e +------------------------------------+------------------------------------+--------------------------------+
| b | [Metric Card] Total Carbon         | [Metric Card] Carbon Intensity     | [Metric Card] Target Threshold |
| a | 45,210 tCO2e                       | 2.14 kg CO2e / unit                | Under Target by 4.2%           |
| r +------------------------------------+------------------------------------+--------------------------------+
|   | Carbon Attribution Graph (8 columns)                                    | Mitigation Scenarios (4 cols)  |
|   | +---------------------------------------------------------------------+ | +----------------------------+ |
|   | | [Process Graph] Carbon-Weighted Process Flow map                    | | | [Scenario Simulator]       | |
|   | | Nodes colored by emission density index (Dark Green to Dark Red)    | | | Route optimization: -12%   | |
|   | +---------------------------------------------------------------------+ | | Supplier shift: -30%       | |
|   | | [Chart Container] Scope 1, 2, 3 Emissions Breakdown Timeline        | | | Switch fuel source: -5%    | |
|   | +---------------------------------------------------------------------+ | +----------------------------+ |
+---+-------------------------------------------------------------------------+--------------------------------+
```

### Primary Actions
- **Toggle Scope Category**: Filter by Scope 1, Scope 2, or Scope 3 emissions.
- **Run Simulator**: Set hypothetical process metrics to calculate simulated carbon savings.
- **Download Emission Statement**: Export formal environmental declarations based on real process execution logs.

### Navigation
- **Supplier Link**: Scenario mitigation options redirect to `Supplier Intelligence` for supplier swap analysis.

---

## 6. ESG Intelligence Page

### Purpose
Aggregates process performance indicators against ESG frameworks (GRI, SASB, TCFD, CSRD) to track corporate sustainability goals.

### Sections
- **Framework Selector**: Dropdown to shift dashboards between different ESG standards.
- **ESG Scorecards**: Summary charts illustrating metrics across Environmental, Social, and Governance categories.
- **Indicator Performance Grid**: Table listing specific compliance targets, actual metrics, status markers, and source proof.
- **Action Dashboard**: Suggested corporate policies to resolve identified ESG compliance gaps.

### Component Layout
```
+---+----------------------------------------------------------------------------------------------------------+
| S | [NavBar] ESG Portal | Framework: [GRI Standard - 2026 Edition] | [Button: Generate ESG Audit File]       |
| i +----------------------------------------------------------------------------------------------------------+
| d | [Breadcrumbs] Home > ESG Intelligence                                                                    |
| e +------------------------------------+------------------------------------+--------------------------------+
| b | [ESG Score Card] E-Score           | [ESG Score Card] S-Score           | [ESG Score Card] G-Score       |
| a | A- (88/100)                        | B+ (84/100)                        | A (94/100)                     |
| r +------------------------------------+------------------------------------+--------------------------------+
|   | ESG Metrics Matrix (12 columns)                                                                          |
|   | +------------------------------------------------------------------------------------------------------+ |
|   | | [Data Table] Metric Indicator | Reference ID | Target Value | Actual Metric | Compliance | Evidence  | |
|   | | Energy Consumption           | GRI 302-1    | 500,000 GJ   | 489,000 GJ    | Compliant  | [View Doc]| |
|   | | Supplier Screenings          | GRI 308-1    | 100% Screened| 92.5% Screened| Warning    | [Audit]   | |
|   | | Board Gender Diversity       | GRI 405-1    | > 35%        | 38%           | Compliant  | [Verify]  | |
|   | +------------------------------------------------------------------------------------------------------+ |
+---+----------------------------------------------------------------------------------------------------------+
```

### Primary Actions
- **Change Framework**: Update active reporting definitions dynamically.
- **Audit Verification**: Access third-party data proof links for specific ESG metrics.
- **Generate Audit Package**: Bundle data validations into an exportable file folder.

### Navigation
- **Supplier Audit**: Clicking "Supplier Screenings" redirects to `Supplier Intelligence`.

---

## 7. Supplier Intelligence Page

### Purpose
Evaluates supplier-specific process performance, logistics carbon footprints, and ESG compliance to optimize supply chain sustainability.

### Sections
- **Supplier Selection Grid**: Left-side directory of suppliers sorted by risk level, spend, and environmental rating.
- **Supplier Profile Header**: Basic contact details, location, spend volume, and historical performance charts.
- **Attribution Map**: Node details showing transit networks and supply chain stages under the selected supplier.
- **Performance vs. Sustainability Scorecards**: Multi-metric comparisons (e.g., Lead Time vs. Carbon Footprint).

### Component Layout
```
+---+----------------------------------------------------------------------------------------------------------+
| S | [NavBar] Supplier Intelligence Hub | Filters: [High Risk Suppliers Only] | [Button: Compare Suppliers]   |
| i +----------------------------------------------------------------------------------------------------------+
| d | Supplier List (3 columns)            | Supplier Analytics & Performance (9 columns)                      |
| e | +----------------------------------+ | +---------------------------------------------------------------+ |
| b | | [Supplier Card] Acme Corp (A-)   | | | [Supplier Card] Acme Corporation Profile                       | |
| a | | [Supplier Card] Global Logistics | | | Location: Karnataka, IN | Annual Spend: $2.4M | Risk: Low     | |
| r | | [Supplier Card] Apex Supply (C+)  | | +---------------------------------------------------------------+ |
|   | | [Supplier Card] Zen Transport    | | | [Benchmark Card] Lead Time vs. Carbon Footprint Profile       | |
|   | +----------------------------------+ | +---------------------------------------------------------------+ |
|   |                                      | | [Process Graph] Supply Chain Logistics Process (Acme Path)    | |
|   |                                      | +---------------------------------------------------------------+ |
+---+--------------------------------------+-------------------------------------------------------------------+
```

### Primary Actions
- **Select Supplier**: Highlight supplier to load metrics and profiles.
- **Initiate Comparison**: Select multiple suppliers to open the Supplier Comparison matrix window.
- **Generate Supplier Report**: Export supplier profiles to send to purchasing teams.

### Navigation
- **Discovery View**: Click on a supply path node to navigate to its detailed execution history inside `Process Discovery`.

---

## 8. BRSR Reporting Page

### Purpose
Guides users through compiling the SEBI-mandated Business Responsibility and Sustainability Report (BRSR) for top 1000 Indian corporations.

### Sections
- **Report Setup Stepper**: Horizontal flow showing completion progress of General Disclosures, Management/Process Principles, and Principle-Wise Performance Disclosures.
- **Principle Section Workspace**: Structured entry forms pre-populated by OCPM discovery logs.
- **Preview & Discrepancies Panel**: Side list of missing variables, data formatting mismatches, and compliance errors.
- **Export Hub**: Quick-actions to export ready-to-file BRSR filings (PDF/XBRL schemas).

### Component Layout
```
+---+----------------------------------------------------------------------------------------------------------+
| S | [NavBar] BRSR Document Creator | FY: [2025-2026] | Status: [Draft - 82% Complete]                        |
| i +----------------------------------------------------------------------------------------------------------+
| d | Setup Progress: [Step 1: General Info] ---> [[Step 2: Principles]] ---> [Step 3: Disclosures]            |
| e +----------------------------------------------------------------------+-----------------------------------+
| b | BRSR In-Progress Fields (8 columns)                                  | Discrepancy Desk (4 columns)      |
| a | +------------------------------------------------------------------+ | +-------------------------------+ |
| r | | [Report Viewer] Section C: Principle 6 (Environment)             | | | [Alert Panel]                 | |
|   | | Question 1: Total energy consumption (GJ)                        | | | Missing data points:          | |
|   | | [Text Field: 489,000] (Auto-populated from OCPM log)             | | | - Q3. Scope 3 emissions      | |
|   | |                                                                  | | |   not linked to logistics.    | |
|   | | Question 2: Water withdrawal by source (kL)                      | | | - Q5. Social metrics data   | |
|   | | [Text Field: 12,450] (Calculated from utility object)            | | |   needs manual input.       | |
|   | +------------------------------------------------------------------+ | +-------------------------------+ |
+---+----------------------------------------------------------------------+-----------------------------------+
```

### Primary Actions
- **Auto-Populate**: Run data aggregations from process logs to fill questionnaire values.
- **Manual Input**: Type or edit metrics that cannot be automatically inferred.
- **Run Validation Checker**: Scans the BRSR draft for missing regulatory fields.
- **Generate XBRL**: Export final filing in XBRL format.

### Navigation
- **Reference ESG**: Links to target indicators in the `ESG Intelligence` workspace.

---

## 9. AI Copilot Page

### Purpose
An interactive conversation environment leveraging a multi-agent system to run process mining tasks, explain bottleneck causes, and draft optimization scripts.

### Sections
- **Workspace Canvas Selector**: Link to contextual panels currently open.
- **Chat Window**: Multi-turn conversation display with system role markers (Agent vs. User).
- **Prompt Library**: Grid of dynamic command templates.
- **Context Attachment Bar**: Visual indicators of attached process maps, filters, or logs referenced by the model.

### Component Layout
```
+---+----------------------------------------------------------------------------------------------------------+
| S | [NavBar] AI Copilot Desk | Active Context: [Workspace: Manufacturing Hub, Ingested Log: OCEL_v2_June]     |
| i +----------------------------------------------------------------------------------------------------------+
| d | [Breadcrumbs] Home > AI Copilot                                                                          |
| e +-------------------------------------------------------+--------------------------------------------------+
| b | Chat Thread Workspace (8 columns)                     | Context & Suggestions (4 columns)                |
| a | +---------------------------------------------------+ | +----------------------------------------------+ |
| r | | [AI Chat]                                         | | | [Context Attachment Bar]                   | |
|   | | User: "Why did lead times spike last Tuesday?"    | | | Active Graph: Discovery_Map_V1.json        | |
|   | |                                                   | | | Mapped columns: [Show schema]              | |
|   | | Copilot: "Analysis shows Supplier X shipments     | | +----------------------------------------------+ |
|   | | delayed by customs. Average processing latency    | | | [Prompt Suggestions]                       | |
|   | | spiked from 2 hours to 36 hours."                 | | | - "Find carbon hotspots in warehouse"      | |
|   | +---------------------------------------------------+ | | - "Compare Supplier A and B performance"     | |
|   | | [Input Field: Type questions or / commands...]    | | | - "Check conformance deviations list"       | |
|   | +---------------------------------------------------+ | +----------------------------------------------+ |
+---+-------------------------------------------------------+--------------------------------------------------+
```

### Primary Actions
- **Send Query**: Submit natural language questions to the analytics engine.
- **Attach Element**: Add current graph selections or specific tables to conversational context.
- **Execute Prompt Suggestion**: One-click running of predefined command scripts.

### Navigation
- **Inter-Page Transition**: Navigating away preserves chat logs in the sidebar frame.

---

## 11. Documentation Page

### Purpose
Comprehensive resource hub containing system documentation, user manuals, academic paper references, and OCPM methodology guides.

### Sections
- **Topic Hierarchy Panel**: Left-hand sidebar containing categorized directories of docs.
- **Markdown Document Viewer**: Center-pane rendering parsed markdown manuals, images, and math models.
- **Search and Index Console**: Top search bar to locate terminology definitions.
- **Reference Table**: Direct access to scientific materials regarding OCEAn frameworks and OCEL 2.0 standards.

### Component Layout
```
+---+----------------------------------------------------------------------------------------------------------+
| S | [NavBar] Help & Documentation Hub | [Search Documentation...]                                            |
| i +----------------------------------------------------------------------------------------------------------+
| d | Directory (3 columns)                | Document Reader (9 columns)                                       |
| e | +----------------------------------+ | +---------------------------------------------------------------+ |
| b | | - Getting Started                | | | [Knowledge Base Viewer]                                       | |
| a | | - OCEL 2.0 Ingestion Schema      | | | # Understanding Object-Centric Process Mining (OCPM)          | |
| r | | - Carbon Attribution Formulas    | | | OCPM allows tracking events associated with multiple objects| |
|   | | - ESG Audit Preparation          | | | without forcing them into a single-case key.               | |
|   | | - BRSR Reporting Guidelines      | | |                                                             | |
|   | | - API Endpoints Reference        | | | $$L_{OCEL} = (O, E, \pi_O, \pi_E, \lambda)$$                 | |
|   | +----------------------------------+ | +---------------------------------------------------------------+ |
+---+--------------------------------------+-------------------------------------------------------------------+
```

### Primary Actions
- **Select Article**: Select a topic to load its contents.
- **Search Index**: Query search bar to filter directory tree.
- **Download Guide**: Download local PDF copies of manuals.

### Navigation
- **Inter-links**: In-context markdown links navigate directly between documentation sections.

---

## 12. Settings Page

### Purpose
System and user settings workspace to configure API integrations, workspace credentials, theme parameters, and database schemas.

### Sections
- **Navigation Tabs**: Side or top tabs selecting Settings categories (General, Integrations, Security, API Keys).
- **Configuration Form**: Input fields, sliders, checkboxes, and credential upload blocks.
- **Integration Registry**: Matrix of connected external ERP systems (SAP, Oracle) and environmental databases.
- **Audit Logging Panel**: Details showing system logins, configuration changes, and data export audits.

### Component Layout
```
+---+----------------------------------------------------------------------------------------------------------+
| S | [NavBar] System Configuration Panel                                                                      |
| i +----------------------------------------------------------------------------------------------------------+
| d | Category: [[General]] | [Integrations] | [Database Setup] | [User Management]                            |
| e +----------------------------------------------------------------------------------------------------------+
| b | Config Workspace (12 columns)                                                                            |
| a | +------------------------------------------------------------------------------------------------------+ |
| r | | Active Workspace: [Manufacturing Hub (Default)]                                                      | |
|   | | Theme Mode: [Dropdown: Dark Mode]                                                                     | |
|   | | API Token Endpoint: [https://api.sustainocpm.org/v1/log]                                              | |
|   | +------------------------------------------------------------------------------------------------------+ |
|   | | Connected ERP Connectors (Data Table)                                                                | |
|   | | SAP ERP Connection      | Host: 10.0.1.25  | Status: Connected | [Sync Now] | [Edit Settings]       | |
|   | | Ecoinvent DB Connection | Host: API Cloud  | Status: Connected | [Sync Now] | [Edit Settings]       | |
|   | +------------------------------------------------------------------------------------------------------+ |
+---+----------------------------------------------------------------------------------------------------------+
```

### Primary Actions
- **Save Settings**: Submit changes to active configurations.
- **Validate Connection**: Ping ERP and database endpoints to verify status.
- **Generate API Key**: Create auth tokens for external log submissions.

### Navigation
- **Return**: Cancel actions to navigate back to `Dashboard`.

---

## 10. Presentation Mode Page

### Purpose
A slide-based workspace designed for sustainability reviews, offering interactive, real-time widgets connected directly to process mining engines.

### Sections
- **Slide Navigation Sidebar**: Thumbnail preview listing available slides.
- **Slide Stage**: Main presentation area rendering interactive component charts, flow graphs, and data cards.
- **Presenter Control Console**: Timing indicators, slide navigation keys, and slide layout presets.
- **Live Data Connect Controls**: Configuration panel to toggle static snapshots vs. live database connections.

### Component Layout
```
+--------------------------------------------------------------------------------------------------------------+
| [NavBar] Presentation: Q2 Sustainability Performance | [Button: Edit Slides] | [Button: End Slide Show]       |
+--------------------------------------------------------------------------------------------------------------+
| Slide Selector   | Slide Canvas Stage (10 columns)                                                           |
| +--------------+ | +---------------------------------------------------------------------------------------+ |
| | [Slide 1]    | | | [Presentation Slide Component]                                                        | |
| | Intro        | | | Slide Title: Carbon Hotspots in Manufacturing Logistics                               | |
| +--------------+ | | +---------------------------------------+-------------------------------------------+ | |
| | [Slide 2]    | | | | [Process Graph]                       | [Metric Card]                             | | |
| | Carbon Map   | | | | Live carbon-weighted logistics path   | Total Scope 3 Offset                      | | |
| +--------------+ | | | (Interactive pan/zoom enabled)        | 1,200 tCO2e                               | | |
| | [Slide 3]    | | | +---------------------------------------+-------------------------------------------+ | |
| | Suppliers    | | +---------------------------------------------------------------------------------------+ |
| +--------------+ | [Controls] [Prev Slide] | Slide 2 of 10 | [Next Slide] | Status: [LIVE DATA CONNECTED]    |
+------------------+-------------------------------------------------------------------------------------------+
```

### Primary Actions
- **Next / Prev Slide**: Navigate slide sequence.
- **Toggle Data Sync**: Switch between cached data snapshots and active databases.
- **Interact with Widget**: Zoom, pan, or filter process graphs live on the presentation slide.

### Navigation
- **Exit**: "End Slide Show" button returns the user to the `Dashboard` workspace.
