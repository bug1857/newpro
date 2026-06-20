# SustainOCPM — System Architecture

SustainOCPM is an enterprise-grade, multi-tenant Carbon-Aware Object-Centric Process Intelligence Platform. Developed under the Indo-Swiss Research Grant, the platform integrates Object-Centric Process Mining (OCPM) with Carbon Attribution, ESG Analytics, Conformance Checking, Business Responsibility and Sustainability Reporting (BRSR), and an AI Copilot.

This document outlines the end-to-end system architecture of SustainOCPM. It acts as the technical blueprint for the engineering team, providing detailed layer descriptions, components, database schemas, integration frameworks, deployment topologies, security controls, and technology recommendations.

---

## 1. Architecture Overview

SustainOCPM follows a decoupled, 8-layer microservices and event-driven architecture designed for high throughput, massive analytical scale, strict tenant isolation, and sub-second query latency for complex process graphs.

```mermaid
graph TD
    %% Define Layers and Groupings
    subgraph Presentation_Layer [1. Presentation Layer]
        WSPA[Workspace SPA - React/TS]
        AC[Admin Console]
        EW[Embeddable Widgets]
        PV[Presentation Viewer]
        MV[Mobile Views]
    end

    subgraph Security_Layer_Boundary [Security & Cross-Cutting Layer]
        SEC[Auth/OIDC/SAML & Policy Engine ABAC/RBAC]
        GW[API Gateway - Kong/Envoy]
    end

    subgraph Application_Layer [2. Application Layer]
        AS[Auth Service]
        TMS[Tenant Management Service]
        NFS[Notification & Alert Service]
        FPS[File Processing Service]
        WFE[Workflow & Action Engine]
        JS[Distributed Job Scheduler]
    end

    subgraph AI_Layer [3. AI Layer]
        AIGW[LLM & Guardrail Gateway]
        AO[Agent Orchestrator]
        RAG[Hybrid RAG Pipeline]
        KG[Enterprise Process & Carbon Knowledge Graph]
        VEC[Vector Memory Store]
        AGENTS[9 Specialized Multi-Agent Swarm]
    end

    subgraph Analytics_Layer [4. Analytics Layer]
        OCPME[OCPM Engine - OCEL 2.0]
        CAE[Carbon Attribution Engine]
        ESG[ESG & BRSR Analytics Engine]
        CCE[Conformance Checking Engine]
        SIM[What-If & Simulation Engine]
        BME[Benchmarking Engine]
    end

    subgraph Data_Layer [5. Data Ingestion & Pipeline Layer]
        IS[Ingestion Gateway API/Stream]
        VE[JSON/XML Schema Validation Engine]
        ETL[Distributed ETL/Wrangle Pipeline]
        DLE[Data Lineage & Provenance Tracker]
    end

    subgraph Storage_Layer [6. Storage & Infrastructure Layer]
        DB_R[PostgreSQL - Relational Meta]
        DB_G[Neo4j - Object-Centric Event Graphs]
        DB_TS[TimescaleDB - Operational Emissions Data]
        DB_S[Elasticsearch - Audit Logs & Logs]
        DB_V[pgvector - Vector Store]
        BLOB[S3 - Raw OCEL Logs & Artifacts]
        CACHE[Redis - Cluster Session & Lock Cache]
        MQ[Kafka/RabbitMQ - Event Broker]
    end

    subgraph Integration_Layer [7. Integration Layer]
        ERP[ERP/CRM Connectors - SAP, Oracle, Salesforce]
        EFD[Emission Factor DBs - ecoinvent, DEFRA, Climatiq]
        ESGP[ESG Data Providers - MSCI, Refinitiv]
        REP[Regulatory Frameworks - GRI, SASB, TCFD, BRSR]
    end

    %% Network & Request Flow
    WSPA -->|HTTPS / WSS| GW
    GW --> SEC
    SEC --> Application_Layer
    
    %% Application Layer Integrations
    FPS -->|Write| BLOB
    FPS -->|Queue Job| MQ
    MQ --> ETL
    ETL --> VE
    VE --> DLE
    DLE --> Storage_Layer

    %% Analytics Layer Data Fetching
    OCPME -->|Graph Queries| DB_G
    OCPME -->|Relational Queries| DB_R
    CAE -->|Time-Series Queries| DB_TS
    CAE -->|Fetch Factor| EFD
    CCE -->|Compare Graph| DB_G
    SIM -->|Read Baseline| OCPME
    BME -->|Read Aggregate Data| DB_R

    %% AI Layer Flow
    WSPA -->|Query| AIGW
    AIGW --> AO
    AO --> RAG
    RAG --> VEC
    RAG --> KG
    AO --> AGENTS
    AGENTS -->|Invoke Analytics APIs| Analytics_Layer
    
    %% Integration Layer to Ingestion
    ERP -->|CDC / Event Streams| IS
    IS --> MQ

    classDef layerStyle fill:#f9f9f9,stroke:#333,stroke-width:2px;
    classDef securityStyle fill:#fff0f0,stroke:#d9534f,stroke-width:2px;
    class Presentation_Layer,Application_Layer,AI_Layer,Analytics_Layer,Data_Layer,Storage_Layer,Integration_Layer layerStyle;
    class Security_Layer_Boundary securityStyle;
```

---

## 2. Presentation Layer

The Presentation Layer provides a responsive, low-latency, and accessible user interface for all personas, from sustainability auditors to C-level executives.

### 2.1 Component Definitions

*   **Workspace SPA**: A Single Page Application (SPA) built using React, TypeScript, TailwindCSS, and Vite. It serves as the primary operational workspace. It utilizes canvas-based rendering (GoJS, Cytoscape.js, or D3.js) to visualize complex process graphs with tens of thousands of event-to-object relations without causing UI blocking.
*   **Admin Console**: A separate dashboard for platform administrators to manage tenants, view system health, configure global emission factors, manage license quotas, and audit user activities.
*   **Embeddable Widgets**: Light, secure iframe-based or Web Component-based widgets that export process diagrams, carbon metrics, or live conformance ratings into third-party enterprise portals (e.g., Salesforce, SAP Fiori, Sharepoint).
*   **Presentation Viewer**: A specialized "read-only" collaborative slideshow interface that allows sustainability consultants to package interactive process analyses and present them live to board members, with real-time filtering and drill-down capabilities.
*   **Mobile Views**: A progressive web application (PWA) using React Native or responsive Tailwind grids designed specifically for operations managers in factories to receive push notifications, approve alerts, and log material emissions directly from the warehouse floor.

### 2.2 Key Design Decisions & Rationale

*   **State Management**: Redux Toolkit for global caching, combined with React Query (TanStack Query) for declarative data fetching, automatic caching, garbage collection, and polling of analytical tasks.
*   **Module Federation**: Webpack/Vite Module Federation allows the analytical modules (e.g., Simulation, BRSR Reporting) to be compiled and deployed independently, accelerating release cycles.
*   **Client-Side Graph Rendering**: WebGL-backed Cytoscape.js or Canvas-based visualizers. SVG is rejected for process models with $>1,000$ nodes due to DOM rendering bottlenecks.

### 2.3 Data Flow & Communication

*   **WebSocket/SSE**: Used for streaming status updates of background analytical runs (e.g., simulation completions, batch OCEL uploads) and live AI Copilot responses.
*   **GraphQL/REST**: GraphQL is utilized for custom table construction, dashboard query builders, and fetching data fields for dynamic reports. REST is used for simple CRUD operations and binary file uploads.

### 2.4 Dependencies

*   **Visual Libraries**: `d3-force`, `cytoscape`, `chart.js` / `recharts`.
*   **Security Frameworks**: Auth0 SPAs SDK or MSAL.js for OAuth2/OIDC.

### 2.5 Scalability & Optimization

*   **CDN Caching**: Static assets are distributed globally via Amazon CloudFront or Cloudflare, with long-term caching headers (`Cache-Control: public, max-age=31536000`).
*   **Virtual Windowing**: Infinite scrolling and virtual lists (`react-window`) are mandatory for event logs, conformance deviations tables, and raw data listings.

---

## 3. Application Layer

The Application Layer governs business logic, authentication, coordination, scheduling, and notifications. It exposes the API endpoints used by the Presentation Layer.

### 3.1 Component Definitions

*   **API Gateway**: Built on Kong API Gateway or Envoy. It handles rate limiting, SSL termination, route forwarding, request logging, and metrics aggregation.
*   **Auth Service**: Integrates with external OIDC providers (Okta, Azure AD, Keycloak) to authenticate users. It issues short-lived JWT tokens containing tenant context, user roles, and fine-grained permissions.
*   **Authorization Engine (RBAC + ABAC)**: Uses Open Policy Agent (OPA) to evaluate access decisions. Supports Role-Based Access Control (RBAC) (e.g., "Sustainability Auditor", "Process Owner") and Attribute-Based Access Control (ABAC) (e.g., "User can access data only if `tenant.country == user.region` and `object.carbon_footprint < 500t`").
*   **Tenant Management Service**: Manages multi-tenant onboarding, tenant provisioning (allocating databases or schemas), resource quota enforcement (number of events, storage size, concurrent users), and billing metadata.
*   **Notification Service**: Multi-channel service sending alerts (email, Slack, Microsoft Teams, Web Push) triggered by conformance anomalies or carbon hotspots.
*   **File Processing Service**: Asynchronously parses uploaded event log files (`.jsonocel`, `.xmlocel`, `.csv`, `.parquet`). It streams files directly to S3 and registers parsing tasks in Kafka.
*   **Export Service**: High-performance worker that packages analytics data, process graphs, and tables into PDF (using Headless Chrome/Puppeteer), Excel, or JSON formats.
*   **Workflow Engine**: Executes automated mitigation actions (e.g., trigger SAP ERP invoice block when carbon limits are exceeded). Orchestrated using Temporal.io or Camunda.
*   **Job Scheduler**: A distributed, high-availability cron scheduler (e.g., Quartz, BullMQ, or Celonis-like cron engines) that schedules nightly ingestion runs, quarterly BRSR report assemblies, and routine data retention tasks.

```mermaid
sequenceDiagram
    autonumber
    actor User as Client PWA/SPA
    participant GW as API Gateway (Envoy)
    participant AUTH as Auth Service & OPA
    participant TMS as Tenant Manager
    participant FPS as File Processing Service
    participant S3 as Object Storage (S3)
    participant KAFKA as Event Broker (Kafka)

    User->>GW: POST /api/v1/tenant/upload (OCEL file + JWT)
    GW->>AUTH: Validate Token & Check OPA Policies
    AUTH-->>GW: Token Valid & Permission Approved
    GW->>TMS: Verify Resource Quota (Storage & Events)
    TMS-->>GW: Quota Valid (Tenant Active)
    GW->>FPS: Delegate File Parsing
    FPS->>S3: Stream Upload Raw File
    S3-->>FPS: S3 Object URI
    FPS->>KAFKA: Publish 'FileUploadedEvent' (Tenant ID, S3 URI)
    FPS-->>User: HTTP 202 Accepted (Task ID returned)
```

---

## 4. Analytics Layer

The Analytics Layer contains the mathematical and algorithmic core of the platform. It executes process mining, carbon attribution calculations, and simulation models.

```mermaid
graph TD
    subgraph Analytics_Layer_Internal [Analytics Layer Services]
        OCPME[OCPM Engine]
        CAE[Carbon Attribution Engine]
        ESG[ESG & BRSR Analytics Engine]
        CCE[Conformance Checking Engine]
        SIM[What-If & Simulation Engine]
        BME[Benchmarking Engine]
    end

    subgraph Storage_Bridges [Storage Engines]
        GDB[(Neo4j - Graph DB)]
        TSDB[(TimescaleDB - Time-Series)]
        RDB[(PostgreSQL - Meta)]
    end

    %% OCPM Engine Data Sources
    OCPME -->|Read OCEL Object-Event Relations| GDB
    
    %% Conformance Engine Data Sources
    CCE -->|Align Event Sequences| GDB
    CCE -->|Retrieve Process Models| RDB

    %% Carbon Attribution Engine Inputs
    CAE -->|Retrieve Physical Readings| TSDB
    CAE -->|Fetch Discovered Process Variants| OCPME
    
    %% ESG Analytics Engine Inputs
    ESG -->|Compute GRI/BRSR Aggregates| CAE
    ESG -->|Compute GRI/BRSR Aggregates| OCPME
    
    %% Simulation Engine Data flow
    SIM -->|Build Simulator from Process Model| CCE
    SIM -->|Simulate and Write Runs| TSDB
    
    %% Benchmarking Engine Data flow
    BME -->|Read Global Aggregated Metrics| RDB
```

### 4.1 OCPM Engine (Object-Centric Process Mining)

Designed strictly around the **OCEL 2.0 Standard** (JSON and XML serializations), this engine represents processes as multi-entity networks instead of flat sequential logs.

*   **OCEL 2.0 Parser**: High-performance parser written in Rust/Python bindings (e.g., PyOCEL/PM4Py optimization). It reads and validates objects (having attributes and dynamic updates) and events (having attributes and relationships to multiple objects).
*   **Discovery Algorithms**: Adapts the Inductive Visual Miner (IvM) and Heuristic Miner for object-centric graphs. Discovers Object-Centric Petri Nets (OCPN) where transitions can consume and produce tokens of different object types (e.g., orders, items, shipments).
*   **Variant Mining**: Identifies unique process patterns based on object-subgraph isomorphism. It groups processes into execution variants depending on the network of events that occurred.
*   **Performance Spectrum**: Measures the latency between interrelated events across multiple object types (e.g., the delay between "Create Order Item" and "Pack Shipment" across different logistics paths).

```
Object-Centric Petri Net Topology (Conceptual Graph Mapping):
(Places and transitions map to multi-entity tokens)

 [Place: Order] ---> (Transition: Create Order) ---> [Place: Order Item 1] --\
                                                                            ---> (Transition: Ship Package)
 [Place: Delivery] -> (Transition: Prepare Delivery) -> [Place: Delivery Item] -/
```

### 4.2 Carbon Attribution Engine

This engine calculates and attributes carbon emissions down to individual process events, process instances, object types, and process variants.

*   **Activity-Based Carbon Allocation**: Implements a two-pass allocation algorithm:
    1.  *Direct Attribution (Scope 1 & 2)*: Maps energy readings, fuel consumption, and electricity records (stored in TimescaleDB) directly to the execution duration of an event on a specific machine.
    2.  *Indirect Allocation (Scope 3)*: Allocates upstream and downstream emissions from raw materials, transport, and third-party logistics to events based on object-type properties (weight, volume, supplier profile).
*   **Object-Type Distribution Model**: When an event affects multiple objects (e.g., one "Bake" event processing 10 wafers, or "Consolidate Shipment" processing 50 distinct items), emissions are distributed according to physical attributes (mass, cost, surface area) or equal splits, as defined by the allocation rulebook.
*   **Emission Factors Engine**: Evaluates emission factors from linked databases (Climatiq, ecoinvent) dynamically. Rationale: Emission factors are time-sensitive and location-sensitive (e.g., marginal grid emission factor changes hour-by-hour).
*   **Hotspot Detection**: Utilizes anomaly detection algorithms (Isolation Forest, DBScan) to identify process instances or nodes with disproportionately high carbon intensity relative to throughput.

```
Carbon Attribution Formula for Event (e) affecting multiple Objects (O_e):

   CE_e = (Duration_e * PowerConsumption * GridEmissionFactor) + sum_{o in O_e} (MaterialEmissionFactor_o * Mass_o)

If an event (e) is shared by multiple independent cases (c_1, c_2, ...), the carbon footprint allocated to case (c_i) is:

   CE_{e, c_i} = CE_e * (AllocationWeight_{c_i} / sum_{j} AllocationWeight_{c_j})
```

### 4.3 ESG Analytics Engine

*   **Multi-Framework Aggregator**: Aggregates processed data into standard metric definitions for GRI (Global Reporting Initiative), SASB, TCFD, CDP, and EU CSRD.
*   **BRSR Engine**: Purpose-built module to output India-specific Business Responsibility and Sustainability Reports (Essential Indicators and Leadership Indicators), specifically:
    *   *Section C - Principle 6 (Product Life Cycle, Scope 1, Scope 2, Scope 3, Water consumption, waste intensity)*.
    *   *Section C - Principle 3 (Employee welfare, training, diversity matrices mapped to organizational processes)*.
*   **Materiality Matrix Solver**: Generates dynamic double-materiality matrices based on stakeholder inputs (survey metrics) combined with empirical operational process risks and emission hotspots discovered in the logs.
*   **Material Risk and Trend Predictor**: Forecasts future carbon taxes and ESG compliance liabilities based on current emissions trends using simple ARIMA/Prophet models or regression curves.

### 4.4 Conformance Checking Engine

Compares the actual execution graph of processes to normative/reference models (such as BPMN or declarative constraint models).

*   **Token Replay (Multi-Object)**: Simulates the execution of tokens on the Object-Centric Petri Net (OCPN) to detect missing tokens, remaining tokens, or out-of-order execution.
*   **Alignment Algorithms**: Calculates the mathematical distance between execution sequences and the reference process model. It isolates "Move on Model" (process skipped a required step) and "Move on Log" (unplanned step performed).
*   **Deviation Classification**: Evaluates deviations based on severity:
    *   *Critical Compliance Breach* (e.g., skipping quality control).
    *   *Operational Bottleneck* (e.g., additional sign-off loop).
    *   *Carbon Impact Deviation* (e.g., routing a cargo delivery through an air freight pathway instead of rail, causing a massive carbon spike).

```
Alignment Visual Definition:
--------------------------------------------------------------
Log Trace:   [Create Order] -> [Approve Order] -> [Ship Item]
Model Trace: [Create Order] -> [Check Credit]   -> [Ship Item]
--------------------------------------------------------------
Alignment:   (Create, Create) | (Move-on-Log: Approve) | (Move-on-Model: Check Credit) | (Ship, Ship)
```

### 4.5 Simulation Engine

Allows users to simulate process modifications ("what-if" scenarios) to analyze operational efficiency and carbon impact changes before deployment.

*   **Process Twin Engine**: Constructs a stochastic process simulation model derived directly from historical OCEL logs. It infers probability distributions for path routing, processing times, resource availability, and carbon emissions.
*   **Monte Carlo Simulator**: Runs parallel simulation paths ($N > 10,000$ runs) to project future bottlenecks, queue delays, and emissions.
*   **Optimization Solver**: Uses genetic algorithms or linear programming to find the optimal process configuration to minimize carbon emissions while maintaining operational SLA targets (e.g., delivery time $\le 3$ days).

### 4.6 Benchmarking Engine

*   **Cross-Tenant Aggregator**: Anonymously pools process data (variant structures, cycle times, carbon intensities) across tenants within the same industry sector.
*   **Differential Privacy (DP) Layer**: Applies Laplace noise to database aggregates to guarantee that individual tenant data cannot be reconstructed or reverse-engineered by competitors.
*   **Peer Comparison Metrics**: Generates standard scorecards ranking the tenant against industry medians, top 10% performers, and regional leaders.

---

## 5. AI Layer

The AI Layer acts as the cognitive core of SustainOCPM. It powers natural language interactions, automates insights generation, and orchestrates specialized analytical agents.

```mermaid
graph LR
    subgraph Client_Interaction [User Client]
        User[User Query]
    end

    subgraph AI_Gateway_Layer [AI Gateway]
        AIGW[LLM Gateway & Guardrails]
    end

    subgraph Orchestration_Layer [Orchestration]
        AO[Agent Orchestrator]
        CM[Context Manager]
        MEM[Memory Store]
    end

    subgraph Specialized_Agents_Swarm [Agent Swarm]
        A1[Process Analyst Agent]
        A2[Carbon Auditor Agent]
        A3[ESG Compliance Agent]
        A4[Deviation Investigator]
        A5[Simulation Strategist]
        A6[Ingestion Assistant]
        A7[Executive Copilot]
        A8[Benchmarking Expert]
        A9[Automation Designer]
    end

    subgraph Data_Bridges [Context Data Sources]
        KG[Knowledge Graph]
        VEC[Vector DB pgvector]
        APIs[Analytics Engine APIs]
    end

    %% Flow
    User --> AIGW
    AIGW --> AO
    AO <--> CM
    AO <--> MEM
    
    %% Agent Dispatch
    AO --> A1 & A2 & A3 & A4 & A5 & A6 & A7 & A8 & A9
    
    %% Knowledge retrieval
    AGENTS_GROUP[Agents Swarm] -.-> KG
    AGENTS_GROUP -.-> VEC
    AGENTS_GROUP -.-> APIs
```

### 5.1 Cognitive Infrastructure

*   **LLM Gateway**: Abstracted interface to LLM endpoints (e.g., Azure OpenAI, Claude 3.5 Sonnet, or local Llama 3 models). Handles rate-limiting, failovers, token-counting, and semantic caching of prompt-responses.
*   **RAG Pipeline**: A hybrid Retrieval-Augmented Generation pipeline. It uses semantic retrieval from vector stores (`pgvector`), structured metadata filters (tenant boundaries), and cypher queries on the Process Knowledge Graph.
*   **Agent Orchestrator**: Executes a multi-agent routing loop (based on frameworks like LangGraph or Autogen). It parses the user query, determines the required analysis, assigns sub-tasks to specialized agents, compiles their reports, and formats the final response.
*   **Context Manager**: Dynamically compiles the LLM context window, injecting active workspace filters, selected process models, metadata schemas, and user profile restrictions.
*   **Memory Store**: Captures conversation history using Redis, distinguishing between *Short-term Memory* (current chat session context) and *Long-term Memory* (recurring user preferences, favorite metrics, historical process concerns).
*   **Process & Carbon Knowledge Graph**: Built on Neo4j. It maps how various business entities (e.g., "Supplier A", "Product B", "Manufacturing Plant C") connect to operational tasks, emissions regulations, and corporate ESG targets.
*   **Embedding Service**: Generates vector representations of logs, process schemas, audit annotations, and query strings using standard text embeddings models (e.g., `text-embedding-3-large`).
*   **Prompt Management System**: Git-versioned prompt registry that organizes and tracks system prompts, agent instructions, and context templates.
*   **Guardrail Engine**: Standardizes safety and privacy checks. It intercepts incoming prompts (for SQL injection, prompt injection, jailbreaking attempts) and outgoing responses (checking for data leaks, hallucinations, and tenant cross-contamination).

### 5.2 The 9 Specialized Agents

| Agent Name | Primary Responsibility | Primary Tools & APIs Used |
| :--- | :--- | :--- |
| **1. Process Analyst Agent** | Identifies process bottlenecks, executes variant analysis, and traces loop structures. | OCPM Engine API, variant discovery tool |
| **2. Carbon Auditor Agent** | Computes GHG Protocol Scope 1/2/3 footprints and traces emission factors to event instances. | Carbon Attribution Engine API, Climatiq factor resolver |
| **3. ESG Compliance Officer** | Formulates BRSR tables, GRI metrics, and compliance checklist documentation. | ESG Analytics Engine API, PDF exporter |
| **4. Deviation Investigator** | Evaluates conformance failures, categorizes violations, and suggests remediations. | Conformance Checking Engine API, deviation-to-cause mapper |
| **5. Simulation Strategist** | Configures simulated process adjustments and conducts Monte Carlo forecasting. | Simulation Engine API, scenario comparative engine |
| **6. Data Ingestion Assistant** | Builds schema-mappings for raw CSVs to OCEL 2.0 and debugs data formatting errors. | Ingestion Validation API, LLM code-generation sandbox |
| **7. Executive Copilot** | Prepares narrative summaries, quarterly ESG presentations, and double-materiality grids. | Exporter API, materiality matrix solver, summarizer |
| **8. Benchmarking Expert** | Executes anonymous peer-group comparisons and highlights process gaps. | Benchmarking Engine API |
| **9. Automation Designer** | Generates Temporal workflow scripts to automate remediation workflows on process failure. | Workflow Engine API, OpenAPI specification parser |

### 5.3 Trust & Explainability Framework

To prevent AI hallucinations from corrupting compliance files, SustainOCPM implements **Explainable AI (XAI)** protocols:
1.  *Reference Attributions*: Every claim generated by the Copilot (e.g., *"Your Scope 3 emissions in March increased by 14%"*) must include structural references to specific data tables, event logs, or calculations.
2.  *Graph Tracing*: When explaining process deviations, the agent outputs the path traversed in the OCPN Petri net that triggered the alert, which is displayed visually on the client.
3.  *Verification Engine*: A secondary, rule-based checker runs in the background. It recalculates output metrics before displaying them to the user. If the variance between the LLM output and the analytical math exceeds $0.0\%$, the response is blocked and flagged.

---

## 6. Data Layer

The Data Layer is responsible for ingesting, validating, transforming, and tracing the lineage of all system events.

```mermaid
graph TD
    subgraph Data_Sources [External System Sources]
        ERP[ERP Streams / CDC]
        SFTP[SFTP OCEL/CSV Uploads]
        REST[Direct API Payloads]
    end

    subgraph Data_Ingestion_Layer [Ingestion & Processing Pipeline]
        IGW[Ingestion Gateway API]
        VAL[Schema Validation Engine]
        ETL[Distributed ETL Spark/Flink]
        LINE[Data Lineage Tracker]
    end

    subgraph Storage [Storage Engine]
        S3[(Raw S3 Bucket)]
        DB[(Neo4j / TimescaleDB)]
    end

    %% Ingestion Flow
    ERP & SFTP & REST --> IGW
    IGW -->|Write Raw| S3
    IGW --> VAL
    VAL -->|Valid JSON/XML| ETL
    VAL -->|Invalid Payload| DLQ[Dead Letter Queue S3]
    ETL --> LINE
    LINE --> DB
```

### 6.1 Component Definitions

*   **Ingestion Gateway**: A low-latency service exposed as REST endpoints and Kafka source connectors. It accepts files up to 5GB in size.
*   **Validation Engine**: Validates inputs against strict OCEL 2.0 JSON/XML schemas. If schemas fail validation, payloads are rerouted to a Dead Letter Queue (DLQ) in S3.
*   **ETL Pipeline**: Managed using Apache Spark (batch) or Apache Flink (streaming). It maps source schemas, parses timestamps, flattens relational columns into object-event graphs, and populates the database instances.
*   **Data Lineage Engine**: Implemented using OpenLineage or custom Neo4j nodes. It registers every transformation step applied to the event log, providing an audit trail from the raw source database table to the finalized ESG metric.

### 6.2 Data Flow & Scalability

*   **Scalability**: The ETL pipeline runs on Kubernetes clusters, scaling workers dynamically based on the queue size in Kafka.
*   **Backpressure Handling**: Kafka partitions are scaled to match the ingestion rate, preventing message loss during peak periods.

---

## 7. Storage Layer

The Storage Layer uses a polyglot storage design to handle relational metadata, time-series data, network graphs, and search operations.

```mermaid
graph TD
    subgraph Storage_Layer_Boundary [Storage Layer Topology]
        DB_R[(PostgreSQL Relational)]
        DB_G[(Neo4j Graph)]
        DB_TS[(TimescaleDB Time-Series)]
        DB_ES[(Elasticsearch Audit Log)]
        DB_V[(pgvector Vector Store)]
        BLOB[(S3 Object Storage)]
        CACHE[(Redis Cache)]
    end

    subgraph Data_Type_Mapping [Data Mapping Rules]
        DM1[Metadata, Tenants, Users, Settings] --> DB_R
        DM2[OCEL 2.0 Events, Objects, Relations] --> DB_G
        DM3[Physical Emission Readings, Energy Metrics] --> DB_TS
        DM4[Audit Logs, Platform Search Indexes] --> DB_ES
        DM5[Prompt Embeddings, Document Segments] --> DB_V
        DM6[Raw OCEL Logs, Exported Reports] --> BLOB
        DM7[Sessions, Distributed Locks, Task Queues] --> CACHE
    end

    classDef dbStyle fill:#e6f2ff,stroke:#0066cc,stroke-width:1.5px;
    class DB_R,DB_G,DB_TS,DB_ES,DB_V,BLOB,CACHE dbStyle;
```

### 7.1 Component Roles & Schema Designs

#### PostgreSQL (Metadata Store)
Stores information about tenants, user profiles, dashboard layouts, subscription tiers, and integration parameters.
```sql
-- Conceptual DDL for Tenant Metadata Store
CREATE TABLE tenants (
    tenant_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    company_name VARCHAR(255) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    status VARCHAR(50) NOT NULL,
    storage_quota_bytes BIGINT NOT NULL,
    event_quota_limit BIGINT NOT NULL
);

CREATE TABLE workspaces (
    workspace_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID REFERENCES tenants(tenant_id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    ocel_version VARCHAR(10) DEFAULT '2.0'
);
```

#### Neo4j (Graph Store)
Stores the object-centric event log schema. Objects and Events are nodes, and relationship links represent interactions between them.
*   **Nodes**: `(:Event {id, type, timestamp, attributes})`, `(:Object {id, type, attributes})`
*   **Relationships**: `(e:Event)-[:AFFECTS {qualifier}]->(o:Object)`, `(o:Object)-[:RELATION {type}]->(o2:Object)`
*   **Graph Schema Layout**:
```
  (:Object {id: "PO-1020", type: "PurchaseOrder"}) 
       ^
       | [:AFFECTS]
  (:Event {id: "E-99", type: "ApproveOrder", time: "2026-06-16T12:00:00Z"})
       | [:AFFECTS]
       v
  (:Object {id: "ITEM-40", type: "OrderItem"})
```

#### TimescaleDB (Time-Series Emissions Store)
Maintains physical sensor records, energy usage logs, grid emission factor changes, and raw carbon output traces.
```sql
-- DDL for Hypertable storing high-frequency emissions metrics
CREATE TABLE machine_emissions_stream (
    timestamp TIMESTAMP WITH TIME ZONE NOT NULL,
    machine_id VARCHAR(100) NOT NULL,
    tenant_id UUID NOT NULL,
    power_kwh DOUBLE PRECISION,
    scope1_co2_kg DOUBLE PRECISION,
    scope2_co2_kg DOUBLE PRECISION
);
-- Convert to Hypertable
SELECT create_hypertable('machine_emissions_stream', 'timestamp');
```

#### Elasticsearch (Audit & Log Indexer)
Indexes system access logs, raw input payloads, validation errors, and user queries to support security search audits and platform-wide logging.

#### Amazon S3 (Blob Storage)
Stores raw uploaded `.jsonocel` or `.xmlocel` files, exports (PDF/Excel), and database backups.

#### Redis (Caching & Job Queue Manager)
Caches API responses, manages user session states, coordinates distributed locks, and manages background tasks using BullMQ.

#### pgvector (Vector Store Addon)
Hosts embedding vectors for RAG pipeline queries, prompt templates, and process knowledge vectors.

### 7.2 Storage Distribution & Partitioning Strategy

*   **Logical Schema Partitioning**: Relational data, timeseries data, and elastic indexes use logical partitions based on `tenant_id` to separate tenant data.
*   **Physical Database Isolation**: High-enterprise tier clients are deployed to dedicated physical instances of Neo4j, PostgreSQL, and TimescaleDB clusters to meet data residency and security requirements.
*   **TimescaleDB Compression Policy**:
    ```sql
    ALTER TABLE machine_emissions_stream SET (
        timescaledb.compress,
        timescaledb.compress_segmentby = 'tenant_id, machine_id'
    );
    SELECT add_compression_policy('machine_emissions_stream', INTERVAL '30 days');
    ```

---

## 8. Integration Layer

The Integration Layer connects SustainOCPM to external corporate applications, emission datasets, and regulatory compliance targets.

```mermaid
graph LR
    subgraph SustainOCPM_Platform [Platform Boundary]
        INT[Integration Orchestrator]
    end

    subgraph Systems_Of_Record [Systems of Record]
        SAP[SAP ERP RFC/OData]
        ORA[Oracle Fusion REST]
    end

    subgraph Emission_Factors [Emission Factor Engines]
        CLIM[Climatiq API]
        ECOV[ecoinvent DB]
    end

    subgraph ESG_Providers [ESG Aggregators]
        REFIN[Refinitiv Data]
        MSCI[MSCI Index API]
    end

    subgraph Reporting [Regulatory Frameworks]
        BRSR[SEBI BRSR Schema]
        CSRD[EU CSRD Registry]
    end

    %% Bidirectional Flows
    SAP & ORA <-->|CDC & Master Data| INT
    INT -->|Fetch Factors| CLIM & ECOV
    INT -->|Fetch Ratings| REFIN & MSCI
    INT -->|Export Reports| BRSR & CSRD
```

### 8.1 API Definitions

```yaml
openapi: 3.0.3
info:
  title: SustainOCPM Integration API
  version: 1.0.0
paths:
  /api/v1/integrations/erp/sync:
    post:
      summary: Triggers incremental data extraction from ERP system.
      parameters:
        - name: X-Tenant-ID
          in: header
          required: true
          schema:
            type: string
            format: uuid
      requestBody:
        required: true
        content:
          application/json:
            schema:
              type: object
              properties:
                source_system:
                  type: string
                  example: "SAP_S4HANA"
                sync_timestamp:
                  type: string
                  format: date-time
      responses:
        '202':
          description: Sync task successfully scheduled.

  /api/v1/integrations/emission-factors/resolve:
    post:
      summary: Resolves emission factor for a specific activity type and region.
      requestBody:
        required: true
        content:
          application/json:
            schema:
              type: object
              properties:
                activity_type:
                  type: string
                  example: "electricity_generation"
                region:
                  type: string
                  example: "IN-MH"
                provider:
                  type: string
                  example: "DEFRA"
      responses:
        '200':
          description: Factor resolved successfully.
          content:
            application/json:
              schema:
                type: object
                properties:
                  factor:
                    type: number
                    example: 0.82
                  unit:
                    type: string
                    example: "kgCO2e/kWh"
```

### 8.2 Data Source Sync Configurations

*   **ERP Connectors**: Extract event-object data from SAP ERP tables (e.g., `EKKO` for Purchase Orders, `EKPO` for Items, `MSEG` for Material Documents) or Oracle Database views. Sync runs can execute via:
    1.  *Batch Extractor*: Scheduled nightly SQL query runs over JDBC.
    2.  *Real-time CDC (Change Data Capture)*: Captured using Debezium and streamed directly into Kafka topics.
*   **Emission Factor DBs**: Accesses DEFRA, ecoinvent, and Climatiq over secure API tokens. Local copies of static emission databases are cached to speed up calculation runs.
*   **ESG Data Providers**: Pulls corporate sustainability performance metrics and supply-chain ESG ratings from third-party APIs (Refinitiv, MSCI).
*   **Identity Providers**: Integrates via SAML 2.0 or OIDC protocols to support Single Sign-On (SSO) with enterprise directories (Active Directory, Okta).
*   **Export Targets**: Integrates with document management systems (such as Microsoft SharePoint or OpenText) to publish generated PDF audits.
*   **Webhook Framework**: Triggers outbound webhook payloads to external API URLs on conformance failures or when carbon limits are exceeded.

---

## 9. Security Layer

SustainOCPM implements security measures designed to protect sensitive process data and ensure regulatory compliance.

### 9.1 Tenant Isolation Architecture

The platform supports logical and physical tenant isolation options to meet varying compliance requirements:

```mermaid
graph TD
    subgraph Multi_Tenant_Logical [Logical Isolation Tier]
        L_API[API Router] --> L_DB[(Single DB Instance)]
        L_DB -->|Filters on tenant_id column| L_T1[Tenant A Data]
        L_DB -->|Filters on tenant_id column| L_T2[Tenant B Data]
    end

    subgraph Single_Tenant_Physical [Physical Isolation Tier]
        P_API[API Router] --> P_T1_DB[(Dedicated Database Tenant A)]
        P_API --> P_T2_DB[(Dedicated Database Tenant B)]
    end
```

*   **Logical Isolation**: Customers share database instances. Every database query automatically applies a `tenant_id` filter (using row-level security (RLS) policies in PostgreSQL and parameterized sub-graphs in Neo4j).
*   **Physical Isolation**: Customers receive dedicated database container pods, separate S3 storage buckets, and isolated vector namespaces.

### 9.2 Encryption Strategy

*   **Transit**: All incoming connections use HTTPS with TLS 1.3. Internal service-to-service communications are encrypted using Mutual TLS (mTLS) managed by an Istio service mesh.
*   **At-Rest**: Storage volumes are encrypted using AWS KMS keys with AES-256. Sensitive columns (such as supplier contact info or customer IDs) are encrypted at the application level before database write operations.

### 9.3 Security Controls and Compliance Standards

```
+-----------------------------------------------------------------------------------+
|                            Security Control Architecture                          |
+-----------------------------------------------------------------------------------+
|  [Identity]   -> Multi-Factor Authentication (MFA) + Just-In-Time Provisioning    |
|  [Audit]      -> Immutable ledger audit trails tracking all resource requests     |
|  [Detection]  -> Automated scanning for anomalies and unauthorized data access    |
|  [Compliance] -> Framework controls mapping to SOC 2, ISO 27001, GDPR, & DPDP     |
+-----------------------------------------------------------------------------------+
```

*   **Access Control**: Standardizes on Multi-Factor Authentication (MFA) for all user accounts, combined with Just-In-Time (JIT) provisioning configurations.
*   **Audit Logging**: Captured and stored in an immutable, append-only index in Elasticsearch. Logs cannot be modified or deleted by tenant administrators.
*   **Data Protection & Compliance**:
    *   *GDPR / Indian DPDP Act*: Supports Right-to-be-Forgotten requests. An automated script removes or anonymizes user and customer identifiers from event attributes while preserving aggregate process graphs and carbon totals.
    *   *SOC 2 Type II / ISO 27001*: Implements strict code-review guidelines, automated vulnerability scans (using Snyk/Trivy), and quarterly penetration testing.

---

## 10. Deployment Architecture

SustainOCPM is designed as a cloud-native platform deployed on Kubernetes (EKS / GKE / AKS) to support auto-scaling and high availability.

```mermaid
graph TD
    subgraph Public_Internet [Client Access]
        DNS[Route53 / Cloudflare]
    end

    subgraph AWS_Cloud [VPC Region]
        ALB[Application Load Balancer]
        
        subgraph Kubernetes_Cluster [EKS Cluster]
            ING[Istio Ingress Gateway]
            
            subgraph App_Namespace [Application Pods]
                API_PODS[API Gateway Pods]
                CORE_PODS[Application Engine Pods]
                AI_PODS[AI Orchestrator Pods]
            end
            
            subgraph Analytics_Namespace [Analytics Pods]
                SPARK_WK[Spark Analytics Workers]
            end
        end
        
        subgraph Managed_Data_Services [Data Services Layer]
            RDS[(PostgreSQL Multi-AZ)]
            N4J[(Neo4j Enterprise Cluster)]
            ELAS[(Elasticsearch Service)]
            MSK[(Kafka Broker Cluster)]
        end
    end

    %% Connects
    DNS --> ALB
    ALB --> ING
    ING --> API_PODS
    API_PODS --> CORE_PODS
    CORE_PODS --> AI_PODS
    CORE_PODS --> SPARK_WK
    SPARK_WK & CORE_PODS --> Managed_Data_Services
```

### 10.1 Infrastructure as Code (IaC) - Terraform

Platform infrastructure is defined in modular Terraform scripts, ensuring deployment reproducibility across development, staging, and production environments.

```hcl
# Resource specification for core database cluster deployment
resource "aws_rds_cluster" "postgresql_cluster" {
  cluster_identifier      = "sustainocpm-postgres-cluster"
  engine                  = "aurora-postgresql"
  engine_version          = "15.4"
  database_name           = "sustainocpm_meta"
  master_username         = "admin_user"
  master_password         = var.db_password
  backup_retention_period = 30
  preferred_backup_window = "02:00-04:00"
  db_subnet_group_name    = aws_db_subnet_group.db_subnets.name
  vpc_security_group_ids  = [aws_security_group.db_access_sg.id]
  storage_encrypted       = true
  deletion_protection     = true

  lifecycle {
    prevent_destroy = true
  }
}
```

### 10.2 CI/CD Pipeline & Deployment Strategy

*   **CI/CD Engine**: GitHub Actions pipelines build, test, and package microservices into Docker containers. Containers are pushed to Amazon Elastic Container Registry (ECR).
*   **Deployment Controller**: ArgoCD manages Kubernetes deployments, pulling configuration definitions directly from a git repository.
*   **Deployment Pattern**: Blue-Green deployments are configured for application microservices to prevent downtime. Conformance and simulation microservices use feature flags (managed via LaunchDarkly or Unleash) to safely test updates on selected tenants.

### 10.3 Observability & Monitoring

*   **Metrics & Dashboards**: Prometheus scrapes performance metrics from Kubernetes pods. System dashboards are configured in Grafana to monitor metrics like CPU load, RAM usage, API error rates, and database connections.
*   **Distributed Tracing**: OpenTelemetry SDKs are integrated into application code, tracing requests across microservices. Traces are viewed and analyzed in Jaeger or Datadog.
*   **Alerting Rules**: Prometheus Alertmanager sends alerts (via Slack and PagerDuty) if the API request error rate ($5xx$ errors) exceeds $0.5\%$ over 5 minutes or if database disk utilization exceeds $85\%$.

---

## 11. Cross-Cutting Concerns

Cross-cutting concerns are managed at the API Gateway and Service Mesh levels to ensure reliability and performance.

### 11.1 Resiliency Patterns

*   **Rate Limiting**: Rate limits are enforced at the API Gateway based on the user's tenant tier:
    *   *Enterprise Tier*: $5,000$ requests/minute.
    *   *Standard Tier*: $1,000$ requests/minute.
    *   *Trial Tier*: $100$ requests/minute.
*   **Circuit Breakers**: Implemented using Istio or Resilience4j. If outbound requests to third-party emission factor APIs (such as Climatiq) time out or fail repeatedly, the connection is tripped. The platform falls back to cached emission factors to prevent user-facing errors.
*   **Idempotency Engine**: Write operations (such as starting an ingestion job or updating configurations) require an `X-Idempotency-Key` header. If a duplicate request is received, the API Gateway returns the cached response instead of reprocessing the action.
*   **Correlation IDs**: The API Gateway injects a unique UUID (`X-Correlation-ID`) into every incoming request. This ID is passed to downstream microservices and included in log records, allowing developers to trace the lifecycle of a request.

### 11.2 API Versioning & Deprecation

*   **Versioning Schema**: API versions are declared in the URL path (e.g., `/api/v1/`, `/api/v2/`).
*   **Deprecation Policy**: Old API versions are supported for a minimum of 12 months after a deprecation notice is issued. The gateway injects warning headers (`Warning: 199 - "API version deprecated"`) to alert developers during integrations.

---

## 12. Data Flow Diagrams

This section trace operational data flows through the system's microservices and storage backends.

### 12.1 Upload-to-Insight Data Flow

This diagram traces the lifecycle of an uploaded event log file as it is validated, processed, and loaded into the analytics visualization workspace.

```mermaid
sequenceDiagram
    autonumber
    actor Officer as Sustainability Officer
    participant SPA as React Workspace Client
    participant GW as API Gateway (Kong)
    participant VAL as Ingestion Validation Engine
    participant S3 as AWS S3 Storage
    participant KAFKA as Kafka Message Broker
    participant ETL as ETL Worker Service (Flink)
    participant N4J as Neo4j Graph DB
    participant TSDB as TimescaleDB
    participant PG as PostgreSQL Relational

    Officer->>SPA: Selects and Uploads OCEL 2.0 file
    SPA->>GW: POST /api/v1/ingest/upload (Raw Payload)
    GW->>VAL: Validate Schema (Check JSON structure & types)
    alt Validation Fails
        VAL-->>GW: Return validation errors (line numbers, code)
        GW-->>SPA: Display error highlights on UI
    else Validation Passes
        VAL->>S3: Upload raw file to ingest bucket
        S3-->>VAL: File URL path
        VAL->>KAFKA: Emit 'FileReadyToProcessEvent'
        VAL-->>GW: Return Job ID (202 Accepted)
        GW-->>SPA: Update UI status to "Processing Event Log"
        
        ETL->>KAFKA: Consume 'FileReadyToProcessEvent'
        ETL->>S3: Download raw file payload
        ETL->>ETL: Extract Object-Event Relations & Carbon Records
        
        par Load Relationships to Graph
            ETL->>N4J: Write nodes (Events & Objects) & edges (Relationships)
        and Load Sensor Readings to Time-Series
            ETL->>TSDB: Write machine energy telemetry logs
        and Save Metadata to Relational DB
            ETL->>PG: Record execution log history & process KPIs
        end
        
        ETL->>KAFKA: Emit 'IngestionJobCompletedEvent'
        SPA->>KAFKA: Subscribe to job status notifications
        KAFKA-->>SPA: Stream completed event notice via WebSockets
        SPA->>GW: GET /api/v1/workspace/render-graph
        GW->>N4J: Retrieve processed process graph
        N4J-->>GW: Process nodes and edges data
        GW-->>SPA: Render Process Map
    end
```

### 12.2 Carbon Attribution Data Flow

Traces how raw energy records and supply chain activity attributes are combined with process events to calculate Scope 1, 2, and 3 carbon footprints.

```mermaid
sequenceDiagram
    autonumber
    participant TSDB as TimescaleDB (Sensor Data)
    participant N4J as Neo4j (Process Event Graph)
    participant CAE as Carbon Attribution Engine
    participant EFD as Emission Factor Database
    participant RDS as PostgreSQL (Attributed Cache)
    participant API as Analytical API

    TSDB->>CAE: Read raw energy logs & activity logs
    N4J->>CAE: Fetch process trace details (sequence, objects, events)
    CAE->>CAE: Execute Allocation Engine (Map energy logs to event timings)
    CAE->>EFD: Query emission factors (EF) by region and activity
    EFD-->>CAE: Return matching emission factors
    CAE->>CAE: Attribute direct emissions (Scope 1 & 2) to events
    CAE->>CAE: Allocate indirect materials emissions (Scope 3) to objects
    CAE->>RDS: Save calculated carbon metrics cache
    API->>RDS: Read cached carbon footprints
    API-->>User: Display carbon hotspots in process visualizer
```

### 12.3 AI Copilot Query Data Flow

Traces how the system processes natural language queries from users, retrieves matching data from storage, and generates answers.

```mermaid
sequenceDiagram
    autonumber
    actor User as User Interface Chat
    participant GW as AI Guardrails Engine
    participant AO as Agent Orchestrator
    participant RAG as Retrieval Agent (RAG)
    participant VEC as Vector DB (pgvector)
    participant KG as Neo4j Graph DB
    participant API as Analytics API Controllers
    participant LLM as LLM Orchestration Gateway
    participant XAI as Explainability Validator

    User->>GW: Submit prompt (e.g., "Why did Scope 3 emissions spike in Q2?")
    GW->>GW: Run prompt injection and tenant boundary checks
    GW->>AO: Forward verified prompt
    AO->>RAG: Request context retrieval
    RAG->>VEC: Search text embeddings for related documents
    VEC-->>RAG: Return relevant documentation fragments
    RAG->>KG: Query graph for process metadata and context
    KG-->>RAG: Return sub-graph metadata and context
    RAG-->>AO: Return consolidated context
    AO->>API: Query analytical values for the specified time range
    API-->>AO: Return database metrics
    AO->>LLM: Submit structured prompt (Context + Analytics + Question)
    LLM-->>AO: Return generated answer draft
    AO->>XAI: Verify answer details against raw database metrics
    XAI-->>AO: Approve verified text response
    AO->>GW: Forward final response text
    GW-->>User: Display markdown response with source citations
```

### 12.4 BRSR Generation Data Flow

Shows how operational, emissions, and HR data are aggregated, verified, and exported into compliance-ready formats.

```mermaid
sequenceDiagram
    autonumber
    actor PM as Sustainability Manager
    participant SPA as Web Portal Workspace
    participant BRSR as BRSR Reporting Engine
    participant PG as PostgreSQL (Operational data)
    participant CAE as Carbon Attribution Engine
    participant ESG as ESG Aggregator Module
    participant EXP as PDF/Excel Export Worker
    participant S3 as AWS S3 Storage

    PM->>SPA: Selects "Generate FY26 BRSR Report"
    SPA->>BRSR: Trigger generation workflow
    BRSR->>PG: Fetch corporate policies, training hours, and HR profiles
    BRSR->>CAE: Query aggregated carbon metrics (Scope 1, 2, and 3)
    BRSR->>ESG: Query water recycling and waste output rates
    ESG-->>BRSR: Return consolidated sustainability metrics
    BRSR->>BRSR: Format data into standard BRSR tables
    BRSR->>EXP: Forward raw tables (Request PDF/Excel compile)
    EXP->>EXP: Generate report document (apply corporate styling)
    EXP->>S3: Upload report to storage bucket
    S3-->>EXP: Return file download link
    EXP-->>BRSR: Return file download link
    BRSR-->>SPA: Display report download options
    SPA-->>PM: Deliver completed BRSR document
```

### 12.5 Multi-Tenant Isolation Flow

Traces how security tokens are validated to ensure tenant data is isolated when processing API requests.

```mermaid
sequenceDiagram
    autonumber
    actor Client as User (Tenant A)
    participant GW as API Gateway
    participant IDP as Identity Provider (IDP)
    participant OPA as Open Policy Agent (OPA)
    participant API as API Controller Service
    participant DB as Tenant A DB Instance (Physically Isolated)

    Client->>GW: Send request with Bearer JWT Token
    GW->>IDP: Validate JWT signature and expiration
    IDP-->>GW: Return token payload (Tenant ID, Role, Permissions)
    GW->>OPA: Query access policies for the request
    OPA-->>GW: Return access decision (Allowed/Denied)
    GW->>API: Route request with tenant headers
    API->>API: Set database connection pool to Tenant A target
    API->>DB: Execute query
    DB-->>API: Return data rows
    API-->>Client: Return isolated response payload
```

### 12.6 Real-Time Alerts Flow

Traces how the system processes events, detects anomalies, and sends notifications to users.

```mermaid
sequenceDiagram
    autonumber
    participant ENV as Production Environment (Sensors/ERP)
    participant KAFKA as Kafka Message Broker
    participant CCE as Conformance Checking Engine
    participant CAE as Carbon Attribution Engine
    participant NOT as Notification Service
    actor User as Operations Manager (Teams/Slack/Mobile)

    ENV->>KAFKA: Publish event (e.g., "Item Processed")
    KAFKA->>CCE: Consume event for conformance verification
    KAFKA->>CAE: Consume event for emissions calculation
    alt Conformance Deviation Detected
        CCE->>KAFKA: Emit 'DeviationAnomalyEvent'
    end
    alt Carbon Limit Exceeded
        CAE->>KAFKA: Emit 'EmissionsThresholdBreachedEvent'
    end
    KAFKA->>NOT: Consume alert events
    NOT->>NOT: Resolve user routing preferences and contact channels
    NOT-->>User: Deliver Slack/MS Teams alert with incident details
```

---

## 13. Technology Recommendations

This section evaluates the database, processing engine, integration interface, and pipeline components considered for SustainOCPM.

### 13.1 Database & Storage Recommendations

#### Relational Metadata Store
*   **Selected Option**: **PostgreSQL (with Aurora Cluster)**
*   **Alternative Options**: CockroachDB, MySQL

| Technology Option | Pros | Cons | Recommendation |
| :--- | :--- | :--- | :--- |
| **PostgreSQL (Aurora)** | Standard SQL support, Row-Level Security (RLS), large library of integration tools, handles extensions like `pgvector` and `TimescaleDB`. | Vertical scaling limitations on single node setups. | **Highly Recommended** as the primary metadata database due to extension support and RLS. |
| **CockroachDB** | Horizontally scalable, handles geo-partitioning out-of-the-box. | Higher operational complexity, overhead for smaller tenants. | **Evaluate** for later global-scale deployments. |
| **MySQL** | Simple to deploy and configure, low memory footprint. | Lacks advanced Row-Level Security options and key data analytics extensions. | **Not Recommended**. |

#### Object-Centric Graph Store
*   **Selected Option**: **Neo4j (Enterprise Edition)**
*   **Alternative Options**: Amazon Neptune, ArangoDB

| Technology Option | Pros | Cons | Recommendation |
| :--- | :--- | :--- | :--- |
| **Neo4j Enterprise** | High-performance graph traversal, rich Cypher query language, handles complex path-finding. | High licensing costs for enterprise clusters, requires memory tuning. | **Highly Recommended** to support process mining and object relations. |
| **Amazon Neptune** | Fully managed serverless setup, supports SPARQL and Gremlin graphs. | Lower performance for complex process mining queries compared to Neo4j. | **Evaluate** if the stack is standardized on AWS-managed services. |
| **ArangoDB** | Multi-model design (graph + document), flexible schemas. | Smaller developer community, process mining libraries are less integrated. | **Not Recommended**. |

#### Time-Series Emissions Store
*   **Selected Option**: **TimescaleDB**
*   **Alternative Options**: InfluxDB, Prometheus

| Technology Option | Pros | Cons | Recommendation |
| :--- | :--- | :--- | :--- |
| **TimescaleDB** | Built on PostgreSQL, supports standard SQL queries, features automated data compression and hypertables. | Tied to PostgreSQL resource boundaries. | **Highly Recommended** to manage and analyze carbon sensor and telemetry data. |
| **InfluxDB** | Scalable time-series ingestion, built-in alerting mechanisms. | Uses a custom query language (Flux), making relational joins difficult. | **Not Recommended** due to the need to join process metadata. |
| **Prometheus** | Excellent for platform and infrastructure metrics. | Not designed to store business transaction details or handle long-term data retention. | **Not Recommended** for business telemetry. |

---

### 13.2 Processing & Analytics Engine Recommendations

#### Object-Centric Process Mining Engine
*   **Selected Option**: **PM4Py (with Rust-accelerated bindings)**
*   **Alternative Options**: ProM (Java academic engine), Custom C++ Engine

| Technology Option | Pros | Cons | Recommendation |
| :--- | :--- | :--- | :--- |
| **PM4Py (with Rust)** | Active developer community, supports Python data science tools, handles OCEL 2.0 parsing. | Performance constraints in pure Python when processing logs with $>10M$ events. | **Highly Recommended** when core discovery algorithms are implemented in Rust. |
| **ProM (Java)** | Academic reference implementation, features many experimental process mining algorithms. | Monolithic architecture, difficult to containerize and scale in modern cloud pipelines. | **Not Recommended** for cloud-native deployment. |

#### Distributed Ingestion & ETL Pipeline
*   **Selected Option**: **Apache Flink**
*   **Alternative Options**: Apache Spark, AWS Glue

| Technology Option | Pros | Cons | Recommendation |
| :--- | :--- | :--- | :--- |
| **Apache Flink** | True low-latency stream processing, handles real-time alerts and calculations. | High deployment and operational complexity. | **Highly Recommended** for real-time conformance monitoring pipelines. |
| **Apache Spark** | Excellent for large batch processing, simple integration with machine learning libraries. | Processing latency is constrained by micro-batch structures. | **Highly Recommended** for batch ingestion jobs. |

---

### 13.3 AI & Cognitive Infrastructure Recommendations

#### Vector Database
*   **Selected Option**: **pgvector (PostgreSQL Extension)**
*   **Alternative Options**: Pinecone, Milvus

| Technology Option | Pros | Cons | Recommendation |
| :--- | :--- | :--- | :--- |
| **pgvector** | Kept inside the PostgreSQL database cluster, matches tenant boundaries, simplifies backups and access controls. | Index performance is slower than dedicated vector engines for collections with $>100M$ vectors. | **Highly Recommended** for storage of contextual prompt embeddings. |
| **Pinecone** | Fully managed service, high performance, handles auto-scaling. | Data must be sent outside the primary database VPC, raising compliance concerns. | **Not Recommended** for highly regulated tenants. |

#### LLM Gateway Orchestration
*   **Selected Option**: **LangGraph (with LangChain framework)**
*   **Alternative Options**: Custom API router

| Technology Option | Pros | Cons | Recommendation |
| :--- | :--- | :--- | :--- |
| **LangGraph** | Supports stateful multi-agent orchestrations, handles cyclic agent flows. | High learning curve, API structure is changing rapidly. | **Highly Recommended** for coordinating multi-agent actions. |
| **Custom API Router** | Absolute control over query logic, no dependency on fast-moving libraries. | Requires manual implementation of memory and agent state machines. | **Not Recommended** due to development time overhead. |
