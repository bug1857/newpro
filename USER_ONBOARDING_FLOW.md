# SustainOCPM User Onboarding Flow

This document details the step-by-step wizard flow that guides a new user from raw data ingestion to process discovery, carbon attribution, and ESG report generation.

Cross-References:
- Architecture Details: [SYSTEM_ARCHITECTURE.md](./SYSTEM_ARCHITECTURE.md)
- Schema Definitions: [DATABASE_ARCHITECTURE.md](./DATABASE_ARCHITECTURE.md)
- Styling & Visual Tokens: [DESIGN_SYSTEM.md](./DESIGN_SYSTEM.md)
- UX Principles: [UX_PRINCIPLES.md](./UX_PRINCIPLES.md)

---

## 1. Onboarding Pipeline Overview

```mermaid
graph TD
    S1[Step 1: Upload CSV] --> S2[Step 2: Auto Detect Schema]
    S2 --> S3[Step 3: Column Mapping]
    S3 --> S4[Step 4: Data Validation]
    S4 --> S5[Step 5: Analysis Generation]
    S5 --> S6[Step 6: Insights Review]
    S6 --> S7[Step 7: Report Generation]
```

---

## 2. Step-by-Step Specifications

### Step 1: Upload CSV
*   **Goal**: Allow the user to import raw event logs or object attribute tables in CSV format.
*   **Inputs**: Local CSV files (event logs, object attribute databases) drag-and-dropped or selected via file explorer.
*   **Outputs**: Raw file metadata, parsed row counts, and preview table containing the first 10 rows.
*   **Validation Criteria**:
    *   File extension must be `.csv`.
    *   File size must be under **500MB** (for web uploads).
    *   Encoding must be UTF-8 or ASCII.
    *   Header row must not be empty or contain null characters.
*   **Error Handling & Recovery**:
    *   *Unrecognized Delimiter*: Fall back to a separator selector (Comma, Semicolon, Tab) allowing the user to select the separator manually.
    *   *Size Exceeded*: Show an alert recommending the user split the CSV file or connect directly to a cloud data warehouse (e.g., Snowflake, S3) as specified in [SYSTEM_ARCHITECTURE.md](./SYSTEM_ARCHITECTURE.md).
*   **User Guidance & AI Recommendations**:
    *   *AI Action Card*: "Don't have a dataset yet? Click here to load our **Demo Manufacturing Log** to explore the system."
    *   *Tooltip*: "You can upload multiple files (e.g., one events file and separate tables for Order and Item details) to build an OCEL 2.0 object-centric log."

---

### Step 2: Auto Detect Schema
*   **Goal**: Automatically identify column roles (Event IDs, Timestamps, Activities, Object Types, Carbon Metrics).
*   **Inputs**: Parsed headers and the first 100 sample data rows from Step 1.
*   **Outputs**: Suggested schema mapping profile indicating detected column roles.
*   **Validation Criteria**:
    *   Detects at least one timestamp column with high confidence.
    *   Detects at least one event identifier and one object identifier.
*   **Error Handling & Recovery**:
    *   *Inconclusive Headers*: If detection confidence is below 70%, trigger a warning alert. Keep the detected mappings visible but default the screen layout to manual selection mode.
*   **User Guidance & AI Recommendations**:
    *   *AI Action Card*: "Copilot mapped 8 of your 10 columns with high confidence. We identified standard SAP and Celonis event headers."
    *   *Tooltip*: "Verify the auto-detected fields. If your timestamp column is in a custom format (e.g., DD-MM-YYYY), check the settings icon next to the column."

---

### Step 3: Column Mapping
*   **Goal**: Allow users to review, adjust, and confirm mappings to construct an OCEL 2.0 compliant data structure.
*   **Inputs**: Auto-detected suggestions, interactive dropdown menus for column mapping.
*   **Outputs**: Finalized mapping profile configuration (JSON format).
*   **Validation Criteria**:
    *   Each event must be mapped to a unique Event ID and a Timestamp.
    *   At least one Object Type relationship must be declared (e.g., Sales Order $\leftrightarrow$ Delivery).
*   **Error Handling & Recovery**:
    *   *Missing Mandatory Mapping*: Highlight the unmapped mandatory column in red (`color-error` token) and disable the "Continue" action.
    *   *Cyclic Relationships*: Trigger an error if circular references are defined (e.g., Object A is child of B, B is child of A).
*   **User Guidance & AI Recommendations**:
    *   *AI Action Card*: "Map your product weight or fuel consumption column to enable Scope 3 carbon attribution matching GHG Protocol standards."
    *   *Tooltip*: "OCEL 2.0 maps one event to multiple objects. For example, a 'Ship Item' event can link to both 'Order ID' and 'Delivery ID'."

---

### Step 4: Data Validation
*   **Goal**: Run complete server-side scanning on the dataset to identify format anomalies and missing keys.
*   **Inputs**: Complete uploaded CSV payload and JSON mapping configuration.
*   **Outputs**: Interactive Validation Dashboard listing clean rows, minor warning rows, and fatal error rows.
*   **Validation Criteria**:
    *   Zero fatal errors (e.g., duplicate Event IDs, missing Primary Keys).
    *   Total warning rows (e.g., out-of-bounds timestamps) must not exceed 5% of total dataset rows.
*   **Error Handling & Recovery**:
    *   *Validation Sandbox*: If rows fail validation, isolate them in a correction table. Allow the user to edit values inline or click "Exclude Invalid Rows" to proceed with the remaining data.
    *   *Incorrect Date Formats*: Provide a bulk date-format parser tool if timestamps are rejected.
*   **User Guidance & AI Recommendations**:
    *   *AI Action Card*: "We found 12 rows with timestamps set in the future. Click 'Exclude' to filter them out, or 'Patch' to set them to today's date."
    *   *Tooltip*: "Rows with minor validation warnings (like missing optional attributes) will still be processed. You can review them in the sandbox."

---

### Step 5: Analysis Generation
*   **Goal**: Run OCPM discovery algorithms, construct process models, and calculate carbon footprints.
*   **Inputs**: Validated database log reference and selected Emissions Factor Database (e.g., DEFRA).
*   **Outputs**: Object-Centric Process Net (OCPN), carbon hotspot metrics, and conformance checks.
*   **Validation Criteria**:
    *   Discovery pipeline completes without system timeouts.
    *   All process steps are assigned a conformance classification.
*   **Error Handling & Recovery**:
    *   *Computation Timeout*: If processing exceeds 60 seconds, display an option to continue in the background. Send a browser notification when finished.
    *   *Missing Emission Factors*: If an event has no matching emissions factor, default to a fallback industry average value and tag the node with a warning label.
*   **User Guidance & AI Recommendations**:
    *   *On-Screen Loading Indicators*: Show progress items: *"Discovering process paths..."*, *"Attributing emissions to objects..."*, *"Running conformance verification..."* (Using the dynamic loading state specified in [DESIGN_SYSTEM.md](./DESIGN_SYSTEM.md)).

---

### Step 6: Insights Review
*   **Goal**: Present discovered process paths, bottlenecks, and carbon hotspots for analysis.
*   **Inputs**: Generated OCPM models, carbon flows, and conformance graphs.
*   **Outputs**: An interactive dashboard showing the process model and ESG metrics.
*   **Validation Criteria**:
    *   Process graph elements render correctly.
    *   High-level KPI metrics display values.
*   **Error Handling & Recovery**:
    *   *Empty Visualizations*: If active filter settings hide all nodes, show a reset button to restore default visualization parameters.
*   **User Guidance & AI Recommendations**:
    *   *AI Action Card*: "I have identified a major carbon hotspot in the 'Steel Anodization' stage. It accounts for 42% of Scope 1 emissions. Click 'Simulation' to model alternative energy paths."
    *   *Tooltip*: "Click any node on the graph to view details, execution counts, average delays, and associated carbon output."

---

### Step 7: Report Generation
*   **Goal**: Export structured compliance reports (e.g., BRSR Section C) and executive slides.
*   **Inputs**: Visual views, custom filters, selected export format (PDF, XLSX, JSON).
*   **Outputs**: Downloadable compliance document.
*   **Validation Criteria**:
    *   Exported files conform to formatting standards (e.g., SEBI BRSR guidelines for India).
    *   Document contains a verifiable digital cryptographic checksum.
*   **Error Handling & Recovery**:
    *   *Export Timeout*: If PDF rendering fails due to memory limits, fallback to an Excel file download containing the raw tabular data.
*   **User Guidance & AI Recommendations**:
    *   *AI Action Card*: "Your BRSR Section C report is complete. We have pre-filled all environmental indicators for your upcoming ESG audit."
    *   *Tooltip*: "Selecting the PDF format compiles your audit logs, process graphs, and AI insights into a report ready for external verification."
