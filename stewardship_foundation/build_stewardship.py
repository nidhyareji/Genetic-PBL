"""Build the research prototype from the official WHO classification workbook."""
import argparse
import csv
import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import NamedTemporaryFile

from openpyxl import load_workbook
from stewardship_evidence import gut_audit, maier_screen, screening_rows
from stewardship_gut_roles import GUT_ROLES
from stewardship_access import AUDIT_BASELINE, CATALOGUE_PRODUCTS, NLEM_DRUGS, NLEM_SCHEDULE, NLEM_URL, PRICE_SOURCE
from stewardship_who import who_mapping_rows


REPORT_2024 = "https://www.icmr.gov.in/icmrobject/uploads/Report/1763981012_icmramrsnannualreport2024.pdf"
REPORT_2025 = "https://www.icmr.gov.in/icmrobject/uploads/Report/1795081223_amrsnannualreport2025_c.pdf"
WHO_SOURCE = "https://www.who.int/publications/i/item/B09489"
FOCUS = {
    "amikacin": "Access",
    "nitrofurantoin": "Access",
    "azithromycin": "Watch",
    "ceftriaxone": "Watch",
    "ciprofloxacin": "Watch",
    "meropenem": "Watch",
}
# Preserve report percentages separately from values calculated from counts.
# The 2025 historical table prints 98% for 824/841 (97.98% rounded to
# two decimal places). The 2024 workbook's 97.7% disagrees with these counts.
OBSERVATIONS = [
    (2024, "Escherichia coli", "urine", "fosfomycin", 6821, 6288, 92.2, REPORT_2024 + "#page=85", "Table 2.17"),
    (2024, "Klebsiella pneumoniae", "urine", "nitrofurantoin", 3479, 736, 21.2, REPORT_2024 + "#page=79", "Table 2.14"),
    (2025, "Klebsiella pneumoniae", "urine", "nitrofurantoin", 4480, 1131, 25.2, REPORT_2025 + "#page=94", "Urine isolate table"),
    (2024, "Escherichia coli", "urine", "nitrofurantoin", 11119, 8981, 80.8, REPORT_2024 + "#page=79", "Table 2.14"),
    (2025, "Escherichia coli", "urine", "nitrofurantoin", 12239, 9683, 79.1, REPORT_2025 + "#page=94", "Urine isolate table"),
    (2025, "Escherichia coli", "urine", "fosfomycin", 12188, 11761, 96.5, REPORT_2025 + "#page=94", "Urine isolate table"),
    (2025, "Salmonella Typhi", "blood", "azithromycin", 1054, 1048, 99.4, REPORT_2025 + "#page=135", "Table 4.1"),
    (2025, "Salmonella Typhi", "blood", "ceftriaxone", 1049, 1013, 96.6, REPORT_2025 + "#page=135", "Table 4.1"),
    (2025, "Salmonella Typhi", "blood", "ciprofloxacin", 1055, 21, 2.0, REPORT_2025 + "#page=135", "Table 4.1"),
    (2024, "Salmonella Typhi", "blood", "azithromycin", 841, 837, 99.5, REPORT_2025 + "#page=137", "Table 4.3 historical data"),
    (2024, "Salmonella Typhi", "blood", "ceftriaxone", 841, 824, 98.0, REPORT_2025 + "#page=137", "Table 4.3 historical data"),
    (2024, "Salmonella Typhi", "blood", "ciprofloxacin", 841, 11, 1.3, REPORT_2025 + "#page=137", "Table 4.3 historical data"),
]
GUIDELINE_EVIDENCE = [
    ("Acute bronchitis", "ICMR 2025", "12.1",
     "ICMR lists no antibiotics for acute bronchitis. The section calls for excluding TB and pertussis if cough persists beyond two weeks.",
     "https://amrtg.icmr.org.in/section-info/12/1"),
    ("Acute-onset diarrhoea", "ICMR 2025", "4.2",
     "ICMR lists no antibiotics for acute-onset diarrhoea without danger signs. Its danger signs include severe dehydration requiring IV fluids, blood in stools, poor oral intake in older adults, and immunocompromise.",
     "https://amrtg.icmr.org.in/section-info/4/2"),
    ("Uncomplicated cystitis", "ICMR 2025", "5.1",
     "For the uncomplicated presentation defined in this section, the table lists nitrofurantoin as first line and cotrimoxazole as an alternative. It calls for urine culture before antibiotics and narrowing once results are available.",
     "https://amrtg.icmr.org.in/section-info/5/1"),
]
for organism, table, pdf_page, pairs in (
    ("Escherichia coli", "Table 2.6", 73, (
        ("cefotaxime", (10279, 1629, 15.9), (9812, 1801, 18.4)),
        ("ciprofloxacin", (12361, 1312, 10.6), (13884, 1256, 9.0)),
        ("meropenem", (12061, 7587, 62.9), (13877, 9067, 65.3)),
    )),
    ("Klebsiella pneumoniae", "Table 2.7", 75, (
        ("cefotaxime", (10032, 2038, 20.3), (10218, 2434, 23.8)),
        ("meropenem", (12189, 4276, 35.1), (14120, 5699, 40.4)),
        ("amikacin", (12517, 4994, 39.9), (14134, 6293, 44.5)),
    )),
):
    for drug, older, newer in pairs:
        for year, counts in zip((2024, 2025), (older, newer)):
            OBSERVATIONS.append(
                (year, organism, "all except faeces and urine", drug, *counts,
                 REPORT_2025 + f"#page={pdf_page}", table)
            )


def read_classification(path):
    workbook = load_workbook(path, read_only=True, data_only=True)
    try:
        sheet = workbook["AWaRe classification 2025"]
        for row_number, values in enumerate(sheet.values, start=1):
            name, family, atc, tier, eml, notes = values[:6]
            if tier in {"Access", "Watch", "Reserve"}:
                yield (name.strip(), family, atc, tier, eml, notes, WHO_SOURCE, row_number)
    finally:
        workbook.close()


def build(workbook, output, gut_workbook=None, maier_source=None):
    classification = list(read_classification(workbook))
    tiers = {name.casefold(): tier for name, _, _, tier, *_ in classification}
    assert all(tiers.get(drug) == tier for drug, tier in FOCUS.items())
    output.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=output, suffix=".sqlite", delete=False) as temporary:
        pending = Path(temporary.name)
    try:
        with closing(sqlite3.connect(pending)) as db, db:
            db.executescript("""
                CREATE TABLE aware (
                    antibiotic TEXT NOT NULL COLLATE NOCASE,
                    class TEXT, atc_code TEXT, tier TEXT NOT NULL
                        CHECK (tier IN ('Access', 'Watch', 'Reserve')),
                    listed_on_eml TEXT, notes TEXT, source_url TEXT NOT NULL,
                    source_row INTEGER PRIMARY KEY
                );
                CREATE INDEX aware_drug ON aware(antibiotic);
                CREATE TABLE nlem_listing (
                    antibiotic TEXT PRIMARY KEY, care_levels TEXT NOT NULL, section TEXT NOT NULL,
                    edition INTEGER NOT NULL, source_url TEXT NOT NULL, schedule_url TEXT NOT NULL
                );
                CREATE TABLE jan_aushadhi_product (
                    product_code TEXT PRIMARY KEY,
                    antibiotic TEXT NOT NULL REFERENCES nlem_listing(antibiotic),
                    formulation TEXT NOT NULL, units_per_pack INTEGER NOT NULL CHECK (units_per_pack > 0),
                    unit_name TEXT NOT NULL, pack_price_paise INTEGER NOT NULL CHECK (pack_price_paise > 0),
                    snapshot TEXT NOT NULL, source_url TEXT NOT NULL
                );
                CREATE TABLE prescribing_audit (
                    location TEXT PRIMARY KEY, period TEXT NOT NULL, cohort TEXT NOT NULL,
                    encounters INTEGER NOT NULL CHECK (encounters > 0),
                    antibiotic_encounters INTEGER NOT NULL CHECK (antibiotic_encounters BETWEEN 0 AND encounters),
                    source_table TEXT NOT NULL, source_url TEXT NOT NULL
                );
                CREATE TABLE who_infection_mapping (
                    mapping_id TEXT PRIMARY KEY, syndrome TEXT NOT NULL,
                    population TEXT NOT NULL, options TEXT NOT NULL, context TEXT NOT NULL,
                    annex_pages TEXT NOT NULL, who_url TEXT NOT NULL,
                    local_label TEXT, local_url TEXT
                );
                CREATE TABLE step0_screening (
                    rule_id TEXT PRIMARY KEY, syndrome TEXT NOT NULL, indication TEXT NOT NULL,
                    context TEXT NOT NULL, edition TEXT NOT NULL, section TEXT NOT NULL,
                    source_url TEXT NOT NULL
                );
                CREATE TABLE gut_workbook_audit (
                    antibiotic TEXT PRIMARY KEY, tested INTEGER NOT NULL, inhibition_hits INTEGER,
                    flag_mismatches INTEGER, evidence_status TEXT NOT NULL, source_url TEXT NOT NULL
                );
                CREATE VIEW gut_inhibition AS
                    SELECT antibiotic, tested, inhibition_hits,
                        ROUND(100.0 * inhibition_hits / NULLIF(tested, 0), 1) AS inhibited_pct,
                        evidence_status, source_url
                    FROM gut_workbook_audit;
                CREATE TABLE gut_strain_result (
                    antibiotic TEXT NOT NULL REFERENCES gut_workbook_audit(antibiotic),
                    compound_id TEXT NOT NULL, strain_id TEXT NOT NULL, organism TEXT NOT NULL,
                    adjusted_p_value REAL NOT NULL CHECK (adjusted_p_value BETWEEN 0 AND 1),
                    growth_inhibited INTEGER NOT NULL CHECK (growth_inhibited = (adjusted_p_value < 0.01)),
                    maier_source_url TEXT NOT NULL,
                    PRIMARY KEY (antibiotic, strain_id)
                );
                CREATE TABLE gut_species_role (
                    strain_id TEXT PRIMARY KEY, species TEXT NOT NULL, gut_role TEXT NOT NULL,
                    possible_decline_effect TEXT NOT NULL, role_source_url TEXT NOT NULL
                );
                CREATE VIEW gut_strain_evidence AS
                    SELECT result.*, role.gut_role, role.possible_decline_effect, role.role_source_url
                    FROM gut_strain_result result LEFT JOIN gut_species_role role USING (strain_id);
                CREATE TABLE guideline_evidence (
                    syndrome TEXT PRIMARY KEY, edition TEXT NOT NULL,
                    section TEXT NOT NULL, summary TEXT NOT NULL, source_url TEXT NOT NULL
                );
                CREATE TABLE surveillance (
                    year INTEGER NOT NULL, organism TEXT NOT NULL,
                    specimen TEXT NOT NULL, antibiotic TEXT NOT NULL,
                    tested INTEGER NOT NULL CHECK (tested > 0),
                    susceptible INTEGER NOT NULL CHECK (susceptible BETWEEN 0 AND tested),
                    reported_susceptible_pct REAL NOT NULL CHECK (reported_susceptible_pct BETWEEN 0 AND 100),
                    source_url TEXT NOT NULL, source_table TEXT NOT NULL,
                    PRIMARY KEY (year, organism, specimen, antibiotic)
                );
                CREATE VIEW susceptibility AS
                    SELECT *, ROUND(100.0 * susceptible / tested, 1) AS calculated_susceptible_pct,
                        ROUND(100 - reported_susceptible_pct, 1) AS non_susceptible_pct
                    FROM surveillance;
                CREATE VIEW year_over_year AS
                    SELECT old.organism, old.specimen, old.antibiotic,
                        old.reported_susceptible_pct AS susceptible_pct_2024,
                        new.reported_susceptible_pct AS susceptible_pct_2025,
                        ROUND(new.reported_susceptible_pct - old.reported_susceptible_pct, 1)
                            AS change_susceptible_percentage_points,
                        old.source_url AS source_2024, new.source_url AS source_2025
                    FROM surveillance old JOIN surveillance new USING (organism, specimen, antibiotic)
                    WHERE old.year = 2024 AND new.year = 2025;
            """)
            db.executemany("INSERT INTO aware VALUES (?,?,?,?,?,?,?,?)", classification)
            db.executemany("INSERT INTO surveillance VALUES (?,?,?,?,?,?,?,?,?)", OBSERVATIONS)
            db.executemany("INSERT INTO nlem_listing VALUES (?,?,?,?,?,?)",
                           ((*drug, 2022, NLEM_URL, NLEM_SCHEDULE) for drug in NLEM_DRUGS))
            db.executemany("INSERT INTO jan_aushadhi_product VALUES (?,?,?,?,?,?,?,?)",
                           ((*product, "November 2026 · third-party catalogue snapshot", PRICE_SOURCE)
                            for product in CATALOGUE_PRODUCTS))
            db.execute("INSERT INTO prescribing_audit VALUES (?,?,?,?,?,?,?)", AUDIT_BASELINE)
            db.executemany("INSERT INTO who_infection_mapping VALUES (?,?,?,?,?,?,?,?,?)", who_mapping_rows())
            db.executemany("INSERT INTO step0_screening VALUES (?,?,?,?,?,?,?)", screening_rows())
            db.executemany("INSERT INTO gut_species_role VALUES (?,?,?,?,?)", GUT_ROLES)
            if maier_source is not None:
                for summary, strains in maier_screen(maier_source):
                    db.execute("INSERT INTO gut_workbook_audit VALUES (?,?,?,?,?,?)", summary)
                    db.executemany("INSERT INTO gut_strain_result VALUES (?,?,?,?,?,?,?)", strains)
            elif gut_workbook is not None:
                db.executemany("INSERT INTO gut_workbook_audit VALUES (?,?,?,?,?,?)", gut_audit(gut_workbook))
            db.executemany("INSERT INTO guideline_evidence VALUES (?,?,?,?,?)", GUIDELINE_EVIDENCE)
            assert db.execute("PRAGMA integrity_check").fetchone() == ("ok",)
            expected = db.execute(
                "SELECT change_susceptible_percentage_points FROM year_over_year WHERE antibiotic = ? AND organism = ?",
                ("nitrofurantoin", "Escherichia coli"),
            ).fetchone()
            assert expected == (-1.7,)
            for view in ("aware", "susceptibility", "year_over_year", "guideline_evidence",
                         "step0_screening", "gut_workbook_audit", "gut_inhibition", "who_infection_mapping",
                         "nlem_listing", "jan_aushadhi_product", "prescribing_audit", "gut_strain_evidence"):
                cursor = db.execute(f"SELECT * FROM {view} ORDER BY 1, 2, 3")
                with (output / f"{view}.csv").open("w", newline="", encoding="utf-8-sig") as file:
                    writer = csv.writer(file)
                    writer.writerow(column[0] for column in cursor.description)
                    writer.writerows(cursor)
        pending.replace(output / "stewardship.sqlite")
    finally:
        pending.unlink(missing_ok=True)
    print(f"{len(classification)} AWaRe rows, {len(OBSERVATIONS)} source-checked observations")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workbook", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--gut-workbook", type=Path)
    parser.add_argument("--maier-source", type=Path)
    arguments = parser.parse_args()
    build(arguments.workbook, arguments.output, arguments.gut_workbook, arguments.maier_source)
