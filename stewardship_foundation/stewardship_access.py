"""Medicine catalogue snapshots and a published-audit scenario model."""

from decimal import Decimal, ROUND_HALF_UP


NLEM_URL = "https://cdsco.mohfw.gov.in/opencms/resources/UploadCDSCOWeb/2018/UploadPublic_NoticesFiles/reportnlem2022.pdf"
NLEM_SCHEDULE = "https://www.legitquest.com/act/drugs-prices-control-amendment-order-2022/C503"
OFFICIAL_CATALOGUE = "https://janaushadhi.gov.in/product-portfolio/product-view-list"
PRICE_SOURCE = "https://savewithjanaushadhi.com/jan-aushadhi-medicine-list.pdf"
AUDIT_URL = "https://pmc.ncbi.nlm.nih.gov/articles/PMC6267302/"

NLEM_DRUGS = (
    ("Amikacin", "Secondary and tertiary", "6.4.1 · Anti-tuberculosis medicines"),
    ("Azithromycin", "Primary, secondary and tertiary", "6.2.2.1"),
    ("Ceftriaxone", "Secondary and tertiary", "6.2.1.11"),
    ("Ciprofloxacin", "Primary, secondary and tertiary", "6.2.2.3"),
    ("Meropenem", "Tertiary", "6.2.1.14"),
    ("Nitrofurantoin", "Primary, secondary and tertiary", "6.2.2.10"),
)

# November 2026 third-party snapshot of Jan Aushadhi catalogue entries.
# Store INR in paise to keep pack arithmetic exact.
CATALOGUE_PRODUCTS = (
    ("32", "Amikacin", "500 mg per 2 mL injection", 1, "vial", 2719),
    ("72", "Azithromycin", "500 mg tablet", 3, "tablet", 3938),
    ("75", "Ceftriaxone", "1 g injection", 1, "vial", 2888),
    ("86", "Ciprofloxacin", "500 mg tablet", 10, "tablet", 2063),
    ("97", "Meropenem", "1 g injection", 1, "vial", 22125),
    ("1345", "Meropenem", "500 mg injection", 1, "vial", 15469),
    ("2613", "Nitrofurantoin", "50 mg tablet", 10, "tablet", 1350),
    ("2614", "Nitrofurantoin", "100 mg sustained-release tablet", 15, "tablet", 2813),
    ("987", "Nitrofurantoin", "100 mg tablet", 10, "tablet", 1815),
)

AUDIT_BASELINE = (
    "Kolkata primary-care outreach clinics", "November–December 2016",
    "Non-specific URTI encounters without a documented antibiotic indication",
    222, 139, "Table 1, baseline", AUDIT_URL,
)


def pack_cost(units_needed, units_per_pack, pack_price_paise):
    if units_needed < 1 or units_per_pack < 1 or pack_price_paise < 1:
        raise ValueError("Course units, pack size, and pack price must be positive")
    packs = (units_needed + units_per_pack - 1) // units_per_pack
    return packs, packs * pack_price_paise


def simulate_audit(encounters, antibiotic_encounters, rule_capture_pct, review_action_pct):
    if encounters < 1 or not 0 <= antibiotic_encounters <= encounters:
        raise ValueError("Antibiotic encounters must be within the audited cohort")
    if not 0 <= rule_capture_pct <= 100 or not 0 <= review_action_pct <= 100:
        raise ValueError("Scenario percentages must be from 0 to 100")
    flags = Decimal(antibiotic_encounters) * Decimal(rule_capture_pct) / 100
    avoided = flags * Decimal(review_action_pct) / 100
    remaining_rate = (Decimal(antibiotic_encounters) - avoided) * 100 / encounters
    return tuple(value.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
                 for value in (flags, avoided, remaining_rate))
