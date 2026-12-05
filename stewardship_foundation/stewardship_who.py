"""WHO AWaRe antibiotic book case summaries for the research prototype."""

WHO_ANNEX = "https://www.who.int/publications-detail-redirect/WHO-MHP-HPS-EML-2022.02"
WHO_MAP = (
    ("IM01", "Lower UTI / cystitis", "Adults · primary care",
     "Nitrofurantoin is preferred. Other oral options listed include amoxicillin–clavulanate, trimethoprim–sulfamethoxazole and trimethoprim.",
     "WHO notes that susceptibility to the trimethoprim options varies by setting. This section covers lower UTI.", "68–69"),
    ("IM02", "Upper UTI / acute pyelonephritis", "Adults · hospital pathway",
     "Options for severe cases include cefotaxime or ceftriaxone, and/or amikacin or gentamicin. The mild-case row lists ciprofloxacin.",
     "Choice depends on severity and local susceptibility. The source discusses combination therapy for very ill patients. Complicated UTI is a broader category than this entry.", "117–118"),
    ("IM03", "Mild enteric fever", "Adults · mild disease",
     "Azithromycin is listed when fluoroquinolone resistance risk is high. Ciprofloxacin is listed under low resistance risk.",
     "These are WHO resistance-risk branches. India's ICMR treatment guideline has its own recommendations for enteric fever.", "47–48"),
    ("IM04", "Severe enteric fever", "Adults · severe disease",
     "Ceftriaxone is listed in the high fluoroquinolone resistance-risk branch for severe disease.",
     "The general severe-case entry does not give a universal regimen for suspected extensively drug-resistant disease. Review susceptibility and the relevant local guidance.", "47–48, 78"),
    ("IM05", "Sepsis / septic shock", "Adults · urgent hospital pathway",
     "For clinical sepsis of unknown origin, WHO lists cefotaxime or ceftriaxone combined with amikacin or gentamicin.",
     "WHO provides separate branches for suspected sources. Culture-confirmed Gram-negative bacteraemia is a different clinical category and needs organism and source assessment.", "75–78"),
    ("IM06", "Mild to moderate community-acquired pneumonia", "Adults · primary care",
     "First choices include amoxicillin or phenoxymethylpenicillin. Second choices include amoxicillin–clavulanate or doxycycline.",
     "This is the adult mild-to-moderate branch. The source gives a separate severe-disease pathway.", "38–39"),
    ("IM07", "Severe community-acquired pneumonia", "Adults · hospital",
     "WHO lists cefotaxime or ceftriaxone as first choices and IV amoxicillin–clavulanate as second choice.",
     "The adult hospital pathway says to consider adding clarithromycin when CURB-65 is at least 2.", "89–90"),
    ("IM08", "Pharyngitis where antibiotics are indicated", "Adults · primary care",
     "First choices are amoxicillin or phenoxymethylpenicillin. Second choices are cefalexin or clarithromycin.",
     "WHO weighs the likelihood of group A streptococcal infection and the risk of rheumatic fever before using antibiotics.", "8–9"),
    ("IM09a", "Acute otitis media", "Adults · primary care",
     "When antibiotics are indicated, WHO lists amoxicillin first and amoxicillin–clavulanate second.",
     "Most non-severe adult cases can be managed symptomatically. The source considers antibiotics for severe illness.", "5"),
    ("IM09b", "Acute sinusitis", "Adults · primary care",
     "When antibiotics are indicated, the adult infographic lists amoxicillin or amoxicillin–clavulanate.",
     "Most cases do not require antibiotics. WHO uses symptom severity and progression to decide whether to consider them.", "12–13"),
    ("IM10", "Acute infectious diarrhoea / dysentery", "Adults · primary care",
     "The WHO adult table lists ciprofloxacin first where appropriate and prefers azithromycin when ciprofloxacin resistance is prevalent. It also lists cefixime, ceftriaxone and trimethoprim–sulfamethoxazole, with susceptibility conditions for the last option.",
     "This is a conditional treatment table. ICMR 2025 uses danger signs to distinguish its antibiotic and supportive-care pathways.", "44–45"),
    ("IM11", "Mild cellulitis / erysipelas / impetigo", "Adults · primary care",
     "The adult panel lists cefalexin, cloxacillin and amoxicillin–clavulanate as oral options. It favours narrower options for suitable mild infections.",
     "Localized non-bullous impetigo has a separate topical-treatment note. Severe and deep skin infections need a separate pathway.", "50"),
    ("IM12", "Intra-abdominal infection", "Adults · hospital · site-specific pathway",
     "WHO has separate chapters for appendicitis, cholecystitis or cholangitis, liver abscess and diverticulitis. For example, the adult mild-appendicitis panel lists amoxicillin–clavulanate or a cephalosporin combined with metronidazole.",
     "The draft grouped these sources under one regimen. Use the relevant diagnosis-specific pathway and its source-control guidance.", "97–113"),
)

INDIA_CONTEXT = {
    "IM01": ("ICMR 2025 · Cystitis", "5/1"),
    "IM02": ("ICMR 2025 · Pyelonephritis", "5/2"),
    "IM03": ("ICMR 2025 · Enteric fever", "3/2"),
    "IM04": ("ICMR 2025 · Enteric fever", "3/2"),
    "IM06": ("ICMR 2025 · Community-acquired pneumonia", "12/5"),
    "IM07": ("ICMR 2025 · Community-acquired pneumonia", "12/5"),
    "IM08": ("ICMR 2025 · Laryngopharyngitis / URTI", "7/2"),
    "IM09b": ("ICMR 2025 · Sinusitis", "7/3"),
    "IM10": ("ICMR 2025 · Acute gastroenteritis", "4/2"),
}


def who_mapping_rows():
    for mapping_id, syndrome, population, options, context, pages in WHO_MAP:
        local_source = INDIA_CONTEXT.get(mapping_id)
        local_label, local_section = local_source or (None, None)
        local_url = f"https://amrtg.icmr.org.in/section-info/{local_section}" if local_section else None
        yield (mapping_id, syndrome, population, options, context, pages, WHO_ANNEX,
               local_label, local_url)
