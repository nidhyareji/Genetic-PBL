"""Export the reviewed SQLite data and curate context for the hosted atlas."""

import json
import sqlite3
from pathlib import Path

HERE = Path(__file__).resolve().parent
DB = HERE.parent / "stewardship_foundation" / "stewardship.sqlite"

FIBER = "https://pmc.ncbi.nlm.nih.gov/articles/PMC3924574/"
GLYCAN = "https://pmc.ncbi.nlm.nih.gov/articles/PMC8993927/"
ORAL = "https://pubmed.ncbi.nlm.nih.gov/36286512/"
MAIER = "https://doi.org/10.1038/nature25979"

# Role evidence is generally from other strains or species-level studies.
# Absence effects stay unspecified where the literature does not establish one.
NOTES = {
    "NT5001": ("Carbohydrate use", "Human gut Bacteroides with carbohydrate-use traits. Which carbohydrates support growth depends on the strain and the substrate.", FIBER),
    "NT5003": ("Carbohydrate use", "This is the non-enterotoxigenic entry (NT) in Maier's panel. B. fragilis includes gut colonizers with strain-dependent properties.", MAIER),
    "NT5006": ("Gut resident", "Can live in the gut without causing illness. Opportunistic infections are reported in some settings. A benefit from retaining this isolate is unestablished.", "https://doi.org/10.3947/ic.2026.0011"),
    "NT5002": ("Carbohydrate use", "Some strains use complex carbohydrates. They participate in a network where bacterial breakdown products can feed other gut microbes.", FIBER),
    "NT5017": ("Lactate use", "Some strains consume lactate and form products such as propionate and acetate. The cited experiment studied an oral isolate.", "https://pmc.ncbi.nlm.nih.gov/articles/PMC248529/"),
    "NT5019": ("Carbohydrate use", "Different members of the P. copri complex use different plant carbohydrates. A species label alone cannot identify the exact substrates of this isolate.", "https://www.sciencedirect.com/science/article/pii/S1931312819305372"),
    "NT5024": ("Compound metabolism", "Some strains modify dietary or drug compounds. These activities vary by strain, so this screen does not establish which transformations this isolate performs.", "https://www.nature.com/articles/s41579-026-01344-5"),
    "NT5025": ("Oral-associated organism", "Commonly associated with the mouth. Studies also report it in some colorectal tumors. Its presence alone does not establish disease or a normal protective gut role.", "https://pubmed.ncbi.nlm.nih.gov/40062772/"),
    "NT5026": ("Fermentation", "Also called Enterocloster bolteae. Published culture studies describe fermentation products including ethanol. A specific effect of losing this isolate is unestablished.", "https://pmc.ncbi.nlm.nih.gov/articles/PMC11259083/"),
    "NT5028": ("Fermentation", "Bifidobacterium longum strains can ferment available carbohydrates and release acetate or lactate. The substrates vary with the strain and subspecies.", "https://pmc.ncbi.nlm.nih.gov/articles/PMC13574977/"),
    "NT5032": ("Context-dependent organism", "Some strains of C. perfringens cause food poisoning. An inhibition result alone does not identify whether the particular isolate causes disease.", "https://www.cdc.gov/clostridium-perfringens/signs-symptoms/index.html"),
    "NT5033": ("Context-dependent organism", "This is the enterotoxigenic B. fragilis entry (ET) in Maier’s panel. Its role should be interpreted separately from the non-enterotoxigenic entry.", MAIER),
    "NT5036": ("Sulfur metabolism", "Uses sulfur-containing compounds from the gut environment, including pathways linked to taurine. Its ecological effects depend on diet and the surrounding community.", "https://pmc.ncbi.nlm.nih.gov/articles/PMC3508456/"),
    "NT5037": ("Panel isolate", "Listed under this name in Maier’s panel. The screen supplies a growth result. A strain-specific role and the effect of a decline remain unclear.", MAIER),
    "NT5038": ("Oral-associated organism", "S. salivarius is commonly found in the mouth. Its inclusion in the panel does not establish that this strain is required in the gut.", ORAL),
    "NT5042": ("Fermentation", "The species is a lactic-acid bacterium. Strain properties can differ, so the panel result cannot establish a probiotic benefit or a consequence of loss.", "https://doi.usp.org/USPNF/USPNF_M10535_02_01.html"),
    "NT5047": ("Mucus use", "Some R. torques strains break down sugars attached to gut mucus. These products can feed other bacteria, including B. thetaiotaomicron.", "https://pubmed.ncbi.nlm.nih.gov/38293123/"),
    "NT5046": ("Mucus use", "Some strains use sugars from gut mucus. Published work describes strain variation, so a change in this species can have different effects depending on the community.", "https://pubmed.ncbi.nlm.nih.gov/27223845/"),
    "NT5048": ("Butyrate production", "C. comes is in a group of gut bacteria that can produce butyrate during carbohydrate fermentation.", "https://doi.org/10.1017/gmb.2023.14"),
    "NT5050": ("Carbohydrate use", "Studies compare how B. caccae and other gut Bacteroides use different complex carbohydrates and interact with neighbouring microbes.", FIBER),
    "NT5054": ("Carbohydrate use", "Can use some dietary polysaccharides, including certain plant fibers. Their breakdown can affect the food available to other gut bacteria.", FIBER),
    "NT5064": ("Carbohydrate use", "Studied as a carbohydrate user in experimental gut communities. Its contribution depends on which substrates and other bacteria are present.", GLYCAN),
    "NT5069": ("Microbial interactions", "A gut commensal studied for its interactions with other bacteria. Some protective effects have been observed in animal models. They cannot be assumed for this isolate or for people.", "https://pmc.ncbi.nlm.nih.gov/articles/PMC8244777/"),
    "NT5071": ("Amino acid metabolism", "One experimental study found that P. merdae can break down branched-chain amino acids. The host effects in that study were tested in models.", "https://www.nature.com/articles/s42255-022-00649-y"),
    "NT5072": ("Oral-associated organism", "S. parasanguinis is an oral streptococcus. The Maier result does not establish a specific benefit from its presence in the gut.", ORAL),
    "NT5073": ("Fermentation", "C. aerofaciens is a gut bacterium. Cultured Collinsella can ferment glucose to products including lactate and formate.", "https://doi.org/10.1002/9781118960608.gbm00215"),
    "NT5074": ("Metabolite production", "Experimental work describes production of succinate and modifications of bile acids. Host benefits reported in models do not establish a patient effect.", "https://pubmed.ncbi.nlm.nih.gov/30605678/"),
    "NT5075": ("Carbohydrate use", "Can grow on pectin or pectin breakdown products in culture, linking it to fermentation of some plant fibers.", "https://academic.oup.com/femsec/article/93/11/fix127/4331632"),
    "NT5076": ("Fermentation", "Dorea can ferment simple carbohydrates to products including acetate and formate. A net health effect from losing this isolate is unestablished.", "https://doi.org/10.1002/9781118960608.gbm00643"),
    "NT5077": ("Strain-specific context", "IAI1 is the exact E. coli strain label in the Maier workbook. An E. coli result from this assay cannot stand in for a urine isolate in ICMR surveillance.", MAIER),
    "NT5078": ("Strain-specific context", "ED1a is a documented human commensal E. coli strain. The study result applies to this tested strain.", "https://doi.org/10.1128/AAC.01293-16"),
    "NT5081": ("Fermentation", "A gut resident studied for producing fermentation metabolites and interacting with intestinal cells in laboratory models.", "https://doi.org/10.3389/fmicb.2020.575455"),
    "NT5083": ("Context-dependent organism", "Now commonly called Clostridioides difficile. People can carry it without symptoms, while toxin-producing strains can cause illness.", "https://www.cdc.gov/c-diff/about/index.html"),
}


def export():
    with sqlite3.connect(DB) as db:
        db.row_factory = sqlite3.Row
        names = ("step0_screening", "who_infection_mapping", "gut_inhibition", "gut_strain_evidence",
                 "nlem_listing", "jan_aushadhi_product", "prescribing_audit", "susceptibility", "aware")
        data = {name: [dict(r) for r in db.execute(f"SELECT * FROM {name}")] for name in names}
    strains = data["gut_strain_evidence"]
    for row in strains:
        note = NOTES.get(row["strain_id"])
        if note:
            row["role_topic"], row["gut_role"], row["role_source_url"] = note
            row["possible_decline_effect"] = None
        else:
            row["role_topic"] = "Gut ecology"
    assert len({row["strain_id"] for row in strains}) == 40
    assert len(strains) == 240 and all(row["gut_role"] and row["role_source_url"] for row in strains)
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    (HERE / "dist" / "data.js").write_text(f"window.STEWARDSHIP_DATA={payload};\n", encoding="utf-8")


if __name__ == "__main__":
    export()
