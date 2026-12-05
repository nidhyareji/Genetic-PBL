"""Source-linked screening cases and workbook-level gut evidence audit."""
from pathlib import Path
import re

from openpyxl import load_workbook


ICMR = "https://amrtg.icmr.org.in/section-info"
MAIER = "https://www.ebi.ac.uk/europepmc/webservices/rest/PMC6108420/supplementaryFiles"
STEP0 = (
    ("R01", "Uncomplicated viral upper respiratory infection", "No routine antibiotics",
     "Select this only for an already assessed, uncomplicated viral presentation. The common-cold section flags breathing difficulty, persistent fever, and ear pain for further assessment.", "7/1"),
    ("R02a", "Acute pharyngitis", "Depends on assessment and testing",
     "ICMR discusses the modified Centor score and testing for Group A Streptococcus. A sore throat alone does not identify a bacterial infection.", "7/2"),
    ("R02b", "Acute sinusitis", "Depends on presentation",
     "ICMR distinguishes short, stable presentations from persistent, worsening, or complicated cases. These categories require different management.", "7/3"),
    ("R03", "Acute-onset diarrhoea without danger signs", "No routine antibiotics",
     "This category excludes severe dehydration requiring IV fluids, blood in stools, poor oral intake in older adults, and immunocompromise.", "4/2"),
    ("R04", "Acute-onset diarrhoea with danger signs", "Clinician assessment required",
     "ICMR has a separate treatment row for presentations with danger signs, including dysentery. A symptom entry alone cannot establish the cause.", "4/2"),
    ("R05", "Acute bronchitis", "No routine antibiotics",
     "The ICMR bronchitis section calls for assessing TB and pertussis if cough lasts more than two weeks.", "12/1"),
    ("R06", "Uncomplicated cystitis", "ICMR lists antibiotics",
     "Use the uncomplicated cystitis section for the already assessed presentation. The section calls for urine culture before antibiotics and review of treatment when results return.", "5/1"),
    ("R07", "Acute pyelonephritis", "ICMR lists antibiotics",
     "ICMR provides a specific pyelonephritis pathway and calls for urine and blood samples before antibiotics. This entry covers pyelonephritis specifically.", "5/2"),
    ("R08", "Uncomplicated enteric fever", "ICMR lists antibiotics",
     "The guideline distinguishes this outpatient category from complicated cases and identifies blood culture as the diagnostic reference.", "3/2"),
    ("R09", "Complicated enteric fever", "ICMR lists antibiotics",
     "Use the separate inpatient pathway when complicated enteric fever has been assessed. The guideline calls for adapting therapy to culture susceptibility.", "3/2"),
    ("R10", "Outpatient community-acquired pneumonia", "ICMR lists antibiotics",
     "The guideline separates outpatient cases with and without comorbidities. It also gives separate inpatient pathways.", "12/5"),
)

FOCUS_GUT_COLUMNS = {
    "Nitrofurantoin": "Nitrofurantoin", "Amikacin": "Amikacin",
    "Ciprofloxacin": "Ciprofloxacin", "Ceftriaxone": None,
    "Azithromycin": "Azithromycin", "Meropenem": "Meropenem",
    "Cefotaxime": "Cefotaxime (CTR proxy)",
}


def screening_rows():
    for rule_id, topic, status, context, section in STEP0:
        yield rule_id, topic, status, context, "ICMR 2025", section.replace("/", "."), f"{ICMR}/{section}"


def indexed_sheet(workbook, name):
    rows = iter(workbook[name].values)
    header = next(row for row in rows if row[0] == "Strain ID")
    indexed = {}
    for row in rows:
        strain = row[0]
        if not isinstance(strain, str) or not strain.startswith("NT"):
            continue
        if strain in indexed:
            raise ValueError(f"Duplicate strain {strain} in {name}")
        indexed[strain] = dict(zip(header, row))
    return indexed


def gut_audit(path: Path):
    workbook = load_workbook(path, read_only=True, data_only=True)
    try:
        flags = indexed_sheet(workbook, "Maier_40_Strains_Matrix")
        p_values = indexed_sheet(workbook, "Maier_Exact_Adjusted_Pvalues")
    finally:
        workbook.close()
    if flags.keys() != p_values.keys() or len(flags) != 40:
        raise ValueError("The workbook's strain IDs do not match across the two 40-strain sheets")

    for drug, column in FOCUS_GUT_COLUMNS.items():
        if column is None:
            yield drug, 0, None, None, "No direct ceftriaxone column in supplied workbook", MAIER
            continue
        tested = hits = mismatches = 0
        for strain, measurements in p_values.items():
            value = measurements.get(column)
            if not isinstance(value, (int, float)) or not 0 <= value <= 1:
                continue
            hit = int(value < 0.01)
            tested += 1
            hits += hit
            mismatches += flags[strain].get(column) != hit
        yield drug, tested, hits, mismatches, "Workbook audit only. Original supplement comparison pending.", MAIER


def maier_screen(path: Path):
    """Yield a summary and the strain measurements for each focus drug."""
    ids = {
        "Nitrofurantoin": "Prestw-168", "Amikacin": "Prestw-395",
        "Ciprofloxacin": "Prestw-113", "Ceftriaxone": None,
        "Azithromycin": "Prestw-1234", "Meropenem": "Prestw-1106",
        "Cefotaxime": "Prestw-139",
    }
    workbook = load_workbook(path, read_only=True, data_only=True)
    try:
        rows = iter(workbook["S3a. Adjusted p-values"].values)
        header = next(rows)
        strain_ids = [re.search(r"NT\d+", label).group() for label in header[4:]]
        if len(strain_ids) != 40 or len(set(strain_ids)) != 40:
            raise ValueError("Expected 40 distinct source strain IDs")
        by_id = {row[0]: row for row in rows}
    finally:
        workbook.close()

    if any(re.search(r"\bceftriaxone\b", str(row[1]), re.I) for row in by_id.values()):
        raise ValueError("Review the ceftriaxone source entry before reporting coverage")
    for antibiotic, compound_id in ids.items():
        if compound_id is None:
            yield (antibiotic, 0, None, None, "No direct data in Maier S3a", MAIER), []
            continue
        row = by_id[compound_id]
        if antibiotic.casefold() not in row[1].casefold():
            raise ValueError(f"Source compound ID mismatch for {antibiotic}")
        values = row[4:]
        if len(values) != 40 or not all(isinstance(value, (int, float)) and 0 <= value <= 1 for value in values):
            raise ValueError(f"Incomplete source measurements for {antibiotic}")
        hits = sum(value < 0.01 for value in values)
        if hits != row[3]:
            raise ValueError(f"Published inhibition count mismatch for {antibiotic}")
        strain_rows = [
            (antibiotic, compound_id, strain_id, label.removesuffix(f" ({strain_id})"),
             value, int(value < 0.01), MAIER)
            for strain_id, label, value in zip(strain_ids, header[4:], values, strict=True)
        ]
        yield (antibiotic, len(values), hits, 0, "Verified against original Maier S3a", MAIER), strain_rows
