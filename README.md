````markdown
# TraceTwin ESG

TraceTwin ESG is an interactive what-if simulator for food manufacturers that helps decision-makers explore how operational choices impact **financial performance, operational risk, and sustainability outcomes**.

Built during the **Analytics and Innovation Hack-a-Thon** hosted by **UW Tech Exploration Lab** and **Xorbix Technologies**, the project combines real recall data, a synthetic manufacturing data model, Databricks pipelines, and a Streamlit app to create a decision-support prototype for manufacturing environments.

## Problem

In food manufacturing, a small operational issue can quickly become much bigger. Delayed recall response, oversized lot batches, refrigeration failure, and inefficient resource usage can cascade into:

- wasted inventory
- financial loss
- supply chain disruption
- compliance risk
- sustainability tradeoffs

Manufacturers often have to balance these pressures at once, but without a clear way to simulate the downstream effects of their decisions before they become costly.

## Solution

TraceTwin ESG was designed to address that gap.

The platform models how changes in operational levers such as:

- recall response time
- lot size
- backup refrigeration
- water recycling

affect downstream outcomes across three dimensions:

- **Financial**: margin proxy, waste cost, profit risk
- **Operational**: recall exposure, process risk, plant/product impact
- **ESG**: water intensity, emissions-related signals, supplier ESG score

The system also supports stakeholder-based decision-making by surfacing different recommendations for users such as:

- CFO
- COO
- Quality / Food Safety
- ESG Lead

## Features

- Interactive Streamlit web app built in **Databricks Apps**
- Real-time what-if controls for key operational levers
- Scenario comparison across multiple stakeholder priorities
- Real FDA recall data integrated into the analytics pipeline
- Synthetic manufacturing data model for private factory operations
- Plant-level and product-family visualizations
- Databricks-backed data pipeline and feature engineering workflow

## Tech Stack

- **Databricks**
  - notebooks
  - SQL
  - Delta tables
  - Databricks Apps
- **Streamlit**
- **Python**
- **Pandas**
- **Plotly**
- **FDA openFDA food enforcement data**

## Architecture

The project is built in three layers:

### 1. Data Layer
We ingested real FDA food recall data and generated a synthetic manufacturing dataset representing:
- plants
- lines
- SKUs
- suppliers
- batches
- QC events
- energy/water usage

### 2. Feature Layer
Using Databricks, we transformed the raw data into silver and gold tables, including:
- `silver_fda_recalls`
- `silver_manufacturer_batches`
- `gold_recall_risk_features`
- `gold_manufacturer_summary`
- `scenario_results`

### 3. Application Layer
A Streamlit app running in Databricks Apps lets users adjust operational inputs and view updated KPIs, comparisons, and recommendations.

## Core Inputs

The simulator currently allows users to adjust:

- **Stakeholder Priority**
- **Lot Size Multiplier**
- **Recall Response Hours**
- **Backup Refrigeration**
- **Water Recycling %**

## Outputs

The app surfaces:

- simulated margin proxy
- simulated waste cost
- simulated risk score
- simulated water intensity
- supplier ESG score
- plant comparison charts
- product-family comparison charts
- scenario recommendation

## Project Structure

```bash
.
├── app.py
├── app.yaml
├── requirements.txt
├── notebooks/
│   ├── 01_ingest_openfda_food_recalls
│   ├── 02_generate_synthetic_manufacturer_data
│   ├── 03_build_silver_gold_tables
│   ├── 04_data_checks
│   └── 05_team_handoff
└── README.md
````

## How It Works

1. Real FDA recall data is ingested into Databricks.
2. A synthetic dairy manufacturing model is generated.
3. Silver and gold feature tables are created for simulation and analytics.
4. Scenario logic computes financial, operational, and ESG outcomes.
5. The Streamlit app allows users to interact with the model through live controls.

## Running the App

### In Databricks Apps

The project is configured as a Databricks App using Streamlit.

#### Required files

* `app.py`
* `requirements.txt`
* `app.yaml`

#### app.yaml

```yaml
command: ["streamlit", "run", "app.py"]
```

### Environment / Access Requirements

The app needs access to:

* the target SQL warehouse
* `uw_team_d.tracetwin_esg.gold_recall_risk_features`
* `uw_team_d.tracetwin_esg.scenario_results`

If using the Databricks SDK Statement Execution API, the app also needs a valid warehouse ID.

## Data Sources

### Real Data

* FDA openFDA food enforcement / recall data

### Synthetic Data

To simulate internal manufacturer operations that are not publicly available, we created a synthetic manufacturing twin including operational, QC, and ESG-related variables.

## Why Synthetic Data?

Public FDA recall data tells us **what happened**, but it does not provide private internal manufacturing data such as:

* batch size
* supplier mix
* QC delays
* spoilage
* line-level behavior
* water and energy usage

To build a meaningful what-if simulator, we combined **real external data** with a **synthetic internal plant model**.

## Outcomes

TraceTwin ESG won:

* **2nd Place**
* **$500 prize**

at the Analytics and Innovation Hack-a-Thon.

## Team

Built by:

* Sahana Ganesh
* Niyati Balu
* Shana Desai

With support from:

* **UW Tech Exploration Lab**
* **Xorbix Technologies**

## Future Improvements

* stronger scenario modeling and optimization
* richer stakeholder-specific scoring
* additional ESG metrics
* dynamic supplier risk integration
* more realistic simulation logic for lot sizing and recall propagation
* broader manufacturing use cases beyond dairy / food

## License

This project was built as a hackathon prototype for educational and demonstration purposes.

```

2. a **more technical README** with setup instructions and architecture diagrams.
```
