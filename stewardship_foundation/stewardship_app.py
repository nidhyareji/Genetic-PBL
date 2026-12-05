"""Browse sourced antibiotic classification and surveillance observations."""
import sqlite3
from pathlib import Path

import pandas as pd
import streamlit as st
from stewardship_access import OFFICIAL_CATALOGUE, pack_cost, simulate_audit


st.set_page_config(page_title="Antibiotic stewardship explorer")
st.title("Antibiotic stewardship explorer")
st.caption("Research prototype. Surveillance figures describe tested isolates at participating facilities.")

database = Path(__file__).with_name("stewardship.sqlite")
if not database.is_file():
    st.error("Find stewardship.sqlite in the project package and place it next to this app.")
    st.stop()

with sqlite3.connect(f"{database.as_uri()}?mode=ro", uri=True) as connection:
    aware = pd.read_sql_query("SELECT * FROM aware ORDER BY antibiotic", connection)
    surveillance = pd.read_sql_query("SELECT * FROM susceptibility ORDER BY year", connection)
    guidelines = pd.read_sql_query("SELECT * FROM step0_screening ORDER BY rule_id", connection)
    gut = pd.read_sql_query("SELECT * FROM gut_inhibition ORDER BY antibiotic", connection)
    gut_detail_available = connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'view' AND name = 'gut_strain_evidence'"
    ).fetchone()
    gut_strains = (
        pd.read_sql_query("SELECT * FROM gut_strain_evidence ORDER BY organism, strain_id", connection)
        if gut_detail_available else pd.DataFrame()
    )
    who = pd.read_sql_query("SELECT * FROM who_infection_mapping ORDER BY mapping_id", connection)
    nlem = pd.read_sql_query("SELECT * FROM nlem_listing ORDER BY antibiotic", connection)
    prices = pd.read_sql_query("SELECT * FROM jan_aushadhi_product ORDER BY antibiotic, formulation", connection)
    audit = pd.read_sql_query("SELECT * FROM prescribing_audit", connection).iloc[0]

classification_tab, surveillance_tab, guideline_tab, who_tab, gut_tab, cost_tab, audit_tab = st.tabs(
    ["WHO AWaRe", "ICMR surveillance", "Step 0 screening", "WHO infection guide",
     "Dysbiosis evidence", "Medicine access and cost", "Prescribing audit"]
)
with classification_tab:
    drug = st.selectbox("Antibiotic", aware["antibiotic"].drop_duplicates())
    st.dataframe(
        aware.loc[aware["antibiotic"].eq(drug), ["tier", "class", "atc_code", "notes", "source_url"]],
        hide_index=True,
    )

with surveillance_tab:
    organism = st.selectbox("Organism", sorted(surveillance["organism"].unique()))
    by_organism = surveillance[surveillance["organism"].eq(organism)]
    specimen = st.selectbox("Specimen group", sorted(by_organism["specimen"].unique()))
    by_specimen = by_organism[by_organism["specimen"].eq(specimen)]
    antibiotic = st.selectbox("Antibiotic tested", sorted(by_specimen["antibiotic"].unique()))
    result = by_specimen[by_specimen["antibiotic"].eq(antibiotic)]
    st.dataframe(
        result[["year", "tested", "susceptible", "reported_susceptible_pct",
                "non_susceptible_pct", "source_table", "source_url"]],
        hide_index=True,
    )
    if len(result) > 1:
        st.line_chart(result, x="year", y="reported_susceptible_pct")
    st.caption("Non-susceptible % is the complement of reported susceptible %. ICMR expanded the network in 2025.")

with guideline_tab:
    st.caption("Choose a presentation already assessed by a clinician.")
    syndrome = st.selectbox("Clinical presentation", guidelines["syndrome"])
    evidence = guidelines.loc[guidelines["syndrome"].eq(syndrome)].iloc[0]
    st.subheader(evidence["indication"])
    st.write(evidence["context"])
    st.link_button(f'{evidence["edition"]}, section {evidence["section"]}', evidence["source_url"])

with who_tab:
    st.caption("Adult reference entries from the WHO AWaRe antibiotic book, 2022 web annex.")
    syndrome = st.selectbox("WHO infection topic", who["syndrome"])
    entry = who.loc[who["syndrome"].eq(syndrome)].iloc[0]
    st.subheader(entry["population"])
    st.write(entry["options"])
    st.write(entry["context"])
    st.link_button(f'WHO web annex · printed pp. {entry["annex_pages"]}', entry["who_url"])
    if entry["local_url"]:
        st.link_button(entry["local_label"], entry["local_url"])

with gut_tab:
    st.caption("Inhibited % is the share of tested strains with adjusted p < 0.01 in the laboratory screen. It measures growth inhibition under the study conditions.")
    if gut.empty:
        st.info("No supplied gut workbook was included in this build.")
    else:
        st.dataframe(gut.drop(columns="source_url"), hide_index=True)
        st.link_button("Original Maier supplementary files", gut["source_url"].iloc[0])
        st.subheader("Which bacteria were affected?")
        gut_drug = st.selectbox("Antibiotic in the gut study", gut["antibiotic"], index=None,
                                placeholder="Choose an antibiotic")
        if gut_drug is not None:
            if gut_drug == "Ceftriaxone":
                st.info("Maier Table S3a has no direct ceftriaxone measurement. Cefotaxime has its own entry.")
            elif gut_strains.empty:
                st.info("This database contains summary counts only. The updated database built from Maier Table S3a includes the strain results.")
            else:
                measured = gut_strains.loc[gut_strains["antibiotic"].eq(gut_drug)]
                hits = int(measured["growth_inhibited"].sum())
                st.write(f"Growth was inhibited in {hits} of {len(measured)} tested strains.")
                st.caption("‘Inhibited’ means the strain met the study’s lab threshold. This assay measured growth under study conditions.")
                filter_hits = st.checkbox("Show inhibited strains only", value=True)
                displayed = measured.loc[measured["growth_inhibited"].eq(1)] if filter_hits else measured
                labels = displayed["growth_inhibited"].map({1: "Inhibited", 0: "No inhibition detected at the study cutoff"})
                st.dataframe(
                    displayed.assign(lab_result=labels).rename(columns={
                        "organism": "Bacterium", "strain_id": "Strain ID",
                        "lab_result": "Lab result", "adjusted_p_value": "Adjusted p-value",
                    })[["Bacterium", "Strain ID", "Lab result", "Adjusted p-value"]],
                    hide_index=True,
                )
                strain_labels = displayed.set_index("strain_id")["organism"]
                strain_id = st.selectbox(
                    "Read about a bacterium’s role", strain_labels.index, index=None,
                    format_func=lambda item: f"{strain_labels.at[item]} ({item})",
                )
                if strain_id is not None:
                    detail = displayed.loc[displayed["strain_id"].eq(strain_id)].iloc[0]
                    if pd.isna(detail["role_source_url"]):
                        st.info("A sourced gut role has yet to be added for this bacterium.")
                    else:
                        st.markdown("**What it does in the gut**")
                        st.write(detail["gut_role"])
                        st.markdown("**What a decline could change**")
                        st.write(detail["possible_decline_effect"])
                        st.caption("These notes describe the species generally. Maier did not measure loss of this bacterium or resulting symptoms in patients.")
                        st.link_button("Source for the gut role", detail["role_source_url"])

with cost_tab:
    cost_drug = st.selectbox("Antibiotic for price lookup", nlem["antibiotic"])
    listing = nlem.loc[nlem["antibiotic"].eq(cost_drug)].iloc[0]
    st.write(f"NLEM {listing['edition']} care levels for listed formulations: {listing['care_levels']}.")
    st.caption(f"Section {listing['section']}. Check the schedule for the exact formulations covered.")
    products = prices.loc[prices["antibiotic"].eq(cost_drug)].set_index("product_code")
    code = st.selectbox("Jan Aushadhi formulation", products.index,
                        format_func=lambda item: f"{products.at[item, 'formulation']} · code {item}")
    product = products.loc[code]
    st.write(f"Snapshot MRP is ₹{product['pack_price_paise'] / 100:,.2f} for "
             f"{product['units_per_pack']} {product['unit_name']}(s).")
    st.caption(f"{product['snapshot']}. Confirm the current price and stock at the Kendra or facility.")
    units = st.number_input("Total units in the already prescribed course",
                            min_value=1, max_value=10000, value=None, step=1,
                            help=f"Enter the total number of {product['unit_name']}s required.")
    if units is not None:
        packs, cost_paise = pack_cost(int(units), int(product["units_per_pack"]), int(product["pack_price_paise"]))
        st.metric("Estimated whole-pack cost", f"₹{cost_paise / 100:,.2f}")
        st.caption(f"{packs} pack(s). Medicine cost only.")
    st.link_button("Official NLEM", listing["source_url"])
    st.link_button("NLEM schedule with care levels", listing["schedule_url"])
    st.link_button("Price snapshot", product["source_url"])
    st.link_button("Official Jan Aushadhi catalogue", OFFICIAL_CATALOGUE)

with audit_tab:
    st.subheader(audit["location"])
    st.write(audit["cohort"])
    baseline = int(audit["antibiotic_encounters"])
    total = int(audit["encounters"])
    st.write(f'{audit["period"]}. Antibiotics were recorded in {baseline}/{total} baseline encounters.')
    capture = st.slider("Hypothetical share of antibiotic encounters flagged (%)", 0, 100, 50)
    action = st.slider("Hypothetical share of flagged encounters where review avoids an antibiotic (%)", 0, 100, 50)
    flags, avoided, remaining_rate = simulate_audit(total, baseline, capture, action)
    st.metric("Expected encounters flagged", str(flags))
    st.metric("Expected antibiotic encounters avoided", str(avoided))
    st.metric("Simulated prescribing rate", f"{remaining_rate}%")
    st.caption("Scenario estimates use this audit cohort and the assumptions above. The study did not test this web app.")
    st.link_button("Published audit · Table 1", audit["source_url"])
