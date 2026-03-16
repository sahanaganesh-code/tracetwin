import os
import pandas as pd
import streamlit as st
import plotly.express as px
from databricks.sdk import WorkspaceClient
from databricks.sdk.service.sql import Disposition, Format

st.set_page_config(page_title="TraceTwin ESG", page_icon="🥛", layout="wide")

st.title("TraceTwin ESG")
st.caption("Interactive what-if simulator for a dairy food manufacturer")

warehouse_id = "f64923fc2e647899"
st.write("DEBUG warehouse_id:", warehouse_id)

w = WorkspaceClient()

st.sidebar.header("Simulation Inputs")

stakeholder = st.sidebar.selectbox(
    "Stakeholder Priority",
    ["CFO", "COO", "Quality", "ESG"],
    index=0
)

lot_size_multiplier = st.sidebar.slider("Lot Size Multiplier", 0.5, 1.5, 1.0, 0.1)
recall_response_hours = st.sidebar.slider("Recall Response Hours", 4, 72, 24, 4)
backup_refrigeration = st.sidebar.selectbox(
    "Backup Refrigeration",
    options=[0, 1],
    format_func=lambda x: "Enabled" if x == 1 else "Disabled",
    index=0
)
water_recycling_pct = st.sidebar.slider("Water Recycling %", 0, 60, 20, 5)

run_button = st.sidebar.button("Run Simulation", type="primary")

def sql_literal(value):
    if isinstance(value, str):
        return "'" + value.replace("'", "''") + "'"
    return str(value)

def run_statement(query: str) -> pd.DataFrame:
    response = w.statement_execution.execute_statement(
        statement=query,
        warehouse_id=warehouse_id,
        disposition=Disposition.INLINE,
        format=Format.JSON_ARRAY,
        wait_timeout="30s",
    )

    # Rows live in result.data_array
    rows = []
    if response.result and response.result.data_array:
        rows = response.result.data_array

    # Column metadata lives in manifest.schema.columns
    cols = []
    if response.manifest and response.manifest.schema and response.manifest.schema.columns:
        cols = [c.name for c in response.manifest.schema.columns]

    return pd.DataFrame(rows, columns=cols)

def build_summary_query(lot_size_multiplier, backup_refrigeration, recall_response_hours, water_recycling_pct):
    return f"""
    WITH adjusted AS (
      SELECT
        plant_name,
        product_family,
        quantity_produced,
        quantity_scrapped,
        margin_per_unit,
        composite_risk_score,
        water_risk_score,
        supplier_esg_score,
        lot_size,

        lot_size * {sql_literal(lot_size_multiplier)} AS simulated_lot_size,

        CASE
          WHEN {sql_literal(backup_refrigeration)} = 1 THEN quantity_scrapped * 0.80
          ELSE quantity_scrapped
        END AS simulated_scrap,

        CASE
          WHEN lot_size * {sql_literal(lot_size_multiplier)} > 1500 THEN composite_risk_score * 1.10
          WHEN lot_size * {sql_literal(lot_size_multiplier)} < 800 THEN composite_risk_score * 0.92
          ELSE composite_risk_score
        END AS lot_adjusted_risk,

        CASE
          WHEN {sql_literal(recall_response_hours)} <= 12 THEN
            CASE
              WHEN lot_size * {sql_literal(lot_size_multiplier)} > 1500 THEN composite_risk_score * 1.10 * 0.80
              WHEN lot_size * {sql_literal(lot_size_multiplier)} < 800 THEN composite_risk_score * 0.92 * 0.80
              ELSE composite_risk_score * 0.80
            END
          WHEN {sql_literal(recall_response_hours)} <= 24 THEN
            CASE
              WHEN lot_size * {sql_literal(lot_size_multiplier)} > 1500 THEN composite_risk_score * 1.10 * 0.90
              WHEN lot_size * {sql_literal(lot_size_multiplier)} < 800 THEN composite_risk_score * 0.92 * 0.90
              ELSE composite_risk_score * 0.90
            END
          ELSE
            CASE
              WHEN lot_size * {sql_literal(lot_size_multiplier)} > 1500 THEN composite_risk_score * 1.10 * 1.05
              WHEN lot_size * {sql_literal(lot_size_multiplier)} < 800 THEN composite_risk_score * 0.92 * 1.05
              ELSE composite_risk_score * 1.05
            END
        END AS simulated_risk,

        water_risk_score * (1 - ({sql_literal(water_recycling_pct)} / 100.0)) AS simulated_water_intensity
      FROM uw_team_d.tracetwin_esg.gold_recall_risk_features
    )
    SELECT
      ROUND(SUM((quantity_produced - simulated_scrap) * margin_per_unit), 2) AS simulated_margin_proxy,
      ROUND(SUM(simulated_scrap * margin_per_unit), 2) AS simulated_waste_cost,
      ROUND(AVG(simulated_risk), 4) AS simulated_risk_score,
      ROUND(AVG(simulated_water_intensity), 4) AS simulated_water_intensity,
      ROUND(AVG(supplier_esg_score), 4) AS simulated_supplier_esg
    FROM adjusted
    """

def build_plant_query(lot_size_multiplier, backup_refrigeration, recall_response_hours):
    return f"""
    WITH adjusted AS (
      SELECT
        plant_name,
        quantity_produced,
        quantity_scrapped,
        margin_per_unit,
        composite_risk_score,
        lot_size,
        CASE
          WHEN {sql_literal(backup_refrigeration)} = 1 THEN quantity_scrapped * 0.80
          ELSE quantity_scrapped
        END AS simulated_scrap,
        CASE
          WHEN {sql_literal(recall_response_hours)} <= 12 THEN composite_risk_score * 0.80
          WHEN {sql_literal(recall_response_hours)} <= 24 THEN composite_risk_score * 0.90
          ELSE composite_risk_score * 1.05
        END AS simulated_risk
      FROM uw_team_d.tracetwin_esg.gold_recall_risk_features
    )
    SELECT
      plant_name,
      ROUND(SUM((quantity_produced - simulated_scrap) * margin_per_unit), 2) AS plant_margin_proxy,
      ROUND(SUM(simulated_scrap * margin_per_unit), 2) AS plant_waste_cost,
      ROUND(AVG(simulated_risk), 4) AS plant_risk_score
    FROM adjusted
    GROUP BY plant_name
    ORDER BY plant_margin_proxy DESC
    """

def build_product_query(backup_refrigeration, recall_response_hours):
    return f"""
    WITH adjusted AS (
      SELECT
        product_family,
        quantity_produced,
        quantity_scrapped,
        margin_per_unit,
        composite_risk_score,
        CASE
          WHEN {sql_literal(backup_refrigeration)} = 1 THEN quantity_scrapped * 0.80
          ELSE quantity_scrapped
        END AS simulated_scrap,
        CASE
          WHEN {sql_literal(recall_response_hours)} <= 12 THEN composite_risk_score * 0.80
          WHEN {sql_literal(recall_response_hours)} <= 24 THEN composite_risk_score * 0.90
          ELSE composite_risk_score * 1.05
        END AS simulated_risk
      FROM uw_team_d.tracetwin_esg.gold_recall_risk_features
    )
    SELECT
      product_family,
      ROUND(AVG(simulated_risk), 4) AS product_risk_score,
      ROUND(SUM(simulated_scrap * margin_per_unit), 2) AS product_waste_cost
    FROM adjusted
    GROUP BY product_family
    ORDER BY product_risk_score DESC
    """

SCENARIO_QUERY = """
SELECT
  scenario_id,
  description,
  ROUND(weekly_margin_hit, 2) AS weekly_margin_hit,
  ROUND(annual_profit_risk, 2) AS annual_profit_risk,
  recall_units,
  ROUND(emissions, 2) AS emissions,
  ROUND(water_intensity, 2) AS water_intensity,
  ROUND(cfo_score, 4) AS cfo_score,
  ROUND(coo_score, 4) AS coo_score,
  ROUND(esg_score, 4) AS esg_score,
  recommendation
FROM uw_team_d.tracetwin_esg.scenario_results
ORDER BY annual_profit_risk DESC
"""

def stakeholder_pick(scenario_df: pd.DataFrame, stakeholder_mode: str):
    if stakeholder_mode == "CFO":
        return scenario_df.loc[scenario_df["cfo_score"].astype(float).idxmax()]
    if stakeholder_mode == "COO":
        return scenario_df.loc[scenario_df["coo_score"].astype(float).idxmax()]
    if stakeholder_mode == "ESG":
        return scenario_df.loc[scenario_df["esg_score"].astype(float).idxmax()]
    return scenario_df.loc[scenario_df["recall_units"].astype(float).idxmin()]


if run_button:
    try:
        summary_df = run_statement(build_summary_query(lot_size_multiplier, backup_refrigeration, recall_response_hours, water_recycling_pct))
        plant_df = run_statement(build_plant_query(lot_size_multiplier, backup_refrigeration, recall_response_hours))
        product_df = run_statement(build_product_query(backup_refrigeration, recall_response_hours))
        scenario_df = run_statement(SCENARIO_QUERY)

        s = summary_df.iloc[0]

        if stakeholder == "CFO":
            overall_score = float(s["simulated_margin_proxy"]) * 0.5 - float(s["simulated_waste_cost"]) * 0.2 - float(s["simulated_risk_score"]) * 100000
        elif stakeholder == "COO":
            overall_score = - float(s["simulated_risk_score"]) * 120000 - float(s["simulated_waste_cost"]) * 0.3
        elif stakeholder == "Quality":
            overall_score = - float(s["simulated_risk_score"]) * 150000 - float(s["simulated_waste_cost"]) * 0.2
        else:
            overall_score = - float(s["simulated_water_intensity"]) * 100000 + float(s["simulated_supplier_esg"]) * 10000 - float(s["simulated_waste_cost"]) * 0.2

        st.subheader("Live What-If Simulator")
        st.write(
            f"Stakeholder: **{stakeholder}** | "
            f"Lot size: **{lot_size_multiplier}x** | "
            f"Recall response: **{recall_response_hours}h** | "
            f"Backup refrigeration: **{'On' if backup_refrigeration == 1 else 'Off'}** | "
            f"Water recycling: **{water_recycling_pct}%**"
        )

        c1, c2, c3, c4, c5, c6 = st.columns(6)
        c1.metric("Margin Proxy", f"${float(s['simulated_margin_proxy']):,.0f}")
        c2.metric("Waste Cost", f"${float(s['simulated_waste_cost']):,.0f}")
        c3.metric("Risk Score", f"{float(s['simulated_risk_score']):.4f}")
        c4.metric("Water Intensity", f"{float(s['simulated_water_intensity']):.4f}")
        c5.metric("Supplier ESG", f"{float(s['simulated_supplier_esg']):.4f}")
        c6.metric("Stakeholder Score", f"{overall_score:,.2f}")

        st.markdown("---")

        left, right = st.columns(2)

        with left:
            st.markdown("### Plant Comparison")
            st.plotly_chart(px.bar(plant_df, x="plant_name", y="plant_margin_proxy", title="Margin by Plant"), use_container_width=True)
            st.plotly_chart(px.bar(plant_df, x="plant_name", y="plant_risk_score", title="Risk by Plant"), use_container_width=True)

        with right:
            st.markdown("### Product Family Comparison")
            st.plotly_chart(px.bar(product_df, x="product_family", y="product_risk_score", title="Risk by Product Family"), use_container_width=True)
            st.plotly_chart(px.bar(product_df, x="product_family", y="product_waste_cost", title="Waste Cost by Product Family"), use_container_width=True)

        st.markdown("---")
        st.markdown("### Scenario Comparison")
        st.dataframe(scenario_df, use_container_width=True)

        best = stakeholder_pick(scenario_df, stakeholder)
        st.success(f"Recommended for {stakeholder}: **{best['scenario_id']}** — {best['recommendation']}")

    except Exception as e:
        st.error(f"App error: {e}")
else:
    st.info("Set inputs in the sidebar and click **Run Simulation**.")