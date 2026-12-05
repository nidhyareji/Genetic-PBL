"""Published species-level context for selected strains in the Maier panel."""

FIBER_REVIEW = "https://doi.org/10.1007/s00394-018-1703-4"
BUTYRATE_STUDY = "https://pmc.ncbi.nlm.nih.gov/articles/PMC5320581/"
STARCH_STUDY = "https://www.nature.com/articles/ismej20124"

# Strain IDs identify the panel rows. Role descriptions come from
# species-level literature and do not assert a function for the exact isolate.
BUTYRATE_ROLE = "Ferments some carbohydrates to produce butyrate, a fuel for cells lining the colon."
BUTYRATE_CONTEXT = "A decline could reduce this bacterium's contribution to butyrate. Other bacteria also make butyrate, and the overall effect depends on the gut community."
GUT_ROLES = (
    ("NT5021", "Akkermansia muciniphila",
     "Uses mucin, a component of gut mucus. Its breakdown products can feed other microbes.",
     "A decline could change how mucus-derived nutrients are shared among microbes. The net effect on the gut lining depends on context.",
     "https://pmc.ncbi.nlm.nih.gov/articles/PMC13312221/"),
    ("NT5004", "Bacteroides thetaiotaomicron",
     "Helps break down complex carbohydrates, including some plant pectins.",
     "A decline could reduce this species' contribution to processing certain fibers. The overall effect depends on diet and the other microbes present.",
     "https://www.nature.com/articles/nature21725"),
    ("NT5022", "Bifidobacterium adolescentis",
     "Can break down some resistant starches and produce acetate and lactate that other microbes can use.",
     "A decline could reduce this species' contribution to starch fermentation and reduce the substrates it supplies to other microbes.",
     "https://pmc.ncbi.nlm.nih.gov/articles/PMC7889129/"),
    ("NT5009", "Eubacterium rectale", BUTYRATE_ROLE, BUTYRATE_CONTEXT, BUTYRATE_STUDY),
    ("NT5079", "Roseburia hominis", BUTYRATE_ROLE, BUTYRATE_CONTEXT, BUTYRATE_STUDY),
    ("NT5011", "Roseburia intestinalis", BUTYRATE_ROLE, BUTYRATE_CONTEXT, FIBER_REVIEW),
    ("NT5045", "Ruminococcus bromii",
     "Helps break down resistant starch, the starch that escapes digestion in the small intestine. Other bacteria can use the breakdown products.",
     "Lower abundance can leave some resistant starch less thoroughly fermented in certain gut communities.",
     STARCH_STUDY),
)
