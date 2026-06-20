# SustainOCPM: Technical Backlog

This document prioritizes the 20 technical backlog items of SustainOCPM.

---

## 1. Prioritized Backlog

| Priority | Item | Description | Dependency | Effort | Risk | Business Value |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Critical** | **Multi-Tenancy** | Set up strict PostgreSQL RLS policies to isolate tenant data. | None | Medium | Medium | Essential for legal compliance & security. |
| **Critical** | **Auth** | Implement JWT-based RBAC authentication and session verification. | Multi-Tenancy | Low | Low | Blocks all other user workflows. |
| **Critical** | **Upload Pipeline** | Create CSV file ingestion API, storage backend, and size validation limits. | Auth | Low | Low | Necessary to feed data into the platform. |
| **Critical** | **Schema Mapping** | Build column header mapping rules to conform flat files to OCEL 2.0. | Upload Pipeline | Medium | Medium | Ensures structured ingestion formatting. |
| **Critical** | **Process Graph Generation** | Build OCPM Neo4j ingestion layer mapping events to object nodes. | Schema Mapping | High | High | Core IP: drives process mining maps. |
| **High** | **Conformance Engine** | Implement token-replay conformance checking against standard BPMN models. | Process Graph | High | Medium | Key regulatory compliance baseline. |
| **High** | **Carbon Engine** | Calculate Scope 1, 2, and 3 emissions for each graph process step. | Process Graph | Medium | Low | Core platform value: carbon process analysis. |
| **High** | **Supplier Intelligence** | Set up supplier data portal to upload localized Scope 3 metrics. | Carbon Engine | Medium | Medium | Essential for supply chain carbon audit accuracy. |
| **High** | **ESG Engine** | Map consolidated event metrics to standard GRI and SASB indicators. | Carbon Engine | Medium | Low | Key for ESG disclosure requirements. |
| **High** | **Reports** | Provide automatic SEBI BRSR reports and PDF/XBRL export templates. | ESG Engine | Medium | Low | Mandatory regulatory requirement. |
| **Medium** | **Knowledge Base** | Embed ESG/carbon regulations in pgvector database for quick lookup. | Auth | Medium | Low | Powers contextual AI copilot grounding. |
| **Medium** | **AI Copilot** | Conversational chat UI translating natural language to Cypher and SQL. | Process Graph, KB | High | High | Highly interactive UX and navigation booster. |
| **Medium** | **Benchmarking** | Compare cycle times and carbon intensity across facilities/variants. | Process Graph | Low | Low | Helps identify process optimization targets. |
| **Medium** | **Scenario Simulator** | Run what-if parameters to project carbon/cost optimization ROI. | Carbon Engine | Medium | Low | Decision support for executive investments. |
| **Medium** | **Digital Twin** | Build real-time state graphs reflecting operational logs. | Process Graph | High | Medium | Tracks process bottlenecks in real-time. |
| **Medium** | **Alerts** | Notify users of process deviations or carbon threshold breaches. | Conformance Engine | Low | Low | Proactive system error resolution. |
| **Medium** | **Audit Trail** | Record immutable ledger logs of user actions and factor updates. | Auth | Medium | Medium | Required for audit verification. |
| **Low** | **Presentation Mode** | Compile live, interactive slide walkthroughs for grant reviewers. | Scenario Simulator | Low | Low | Essential for grant demos and executive reviews. |
| **Low** | **Accessibility** | Audit color contrasts, ensure full screen-reader and keyboard support. | Presentation Mode | Low | Low | Universal access compliance (WCAG 2.1). |
| **Low** | **Testing** | Write automated unit, integration, and E2E validation test suites. | Conformance Engine | High | Low | Ensures platform quality and stability. |
