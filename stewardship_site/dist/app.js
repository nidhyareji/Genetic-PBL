"use strict";

const data = window.STEWARDSHIP_DATA;
const $ = id => document.getElementById(id);
const esc = value => String(value ?? "").replace(/[&<>"']/g, character =>
  ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"})[character]);
const source = (label, url) => url
  ? `<a class="source" href="${esc(url)}" target="_blank" rel="noopener">${esc(label)}</a>` : "";
const card = (title, body) => `<article class="card"><h3>${esc(title)}</h3>${body}</article>`;
const money = new Intl.NumberFormat("en-IN", {style:"currency", currency:"INR"});
const pct = value => `${Number(value).toFixed(1)}%`;
const WHO = "https://www.who.int/publications/i/item/B09489";
const MAIER = "https://doi.org/10.1038/nature25979";
const ONE = "https://www.who.int/publications-detail-redirect/9789240021402";
const PRICE = "https://janaushadhi.gov.in/product-portfolio/product-view-list";

const cases = [
  ["Simple bladder infection", "R06", "IM01", "urine"],
  ["Acute kidney infection", "R07", "IM02", "urine"],
  ["Uncomplicated enteric fever", "R08", "IM03", "typhi"],
  ["Complicated enteric fever", "R09", "IM04", "typhi"],
  ["Uncomplicated viral upper respiratory infection", "R01"],
  ["Sore throat (pharyngitis)", "R02a", "IM08"],
  ["Acute sinusitis", "R02b", "IM09b"],
  ["Acute diarrhoea without danger signs", "R03"],
  ["Acute diarrhoea with danger signs", "R04", "IM10"],
  ["Acute bronchitis", "R05"],
  ["Outpatient community-acquired pneumonia", "R10", "IM06"],
  ["Severe community-acquired pneumonia", null, "IM07"],
  ["Sepsis or septic shock", null, "IM05"],
  ["Acute middle ear infection", null, "IM09a"],
  ["Mild cellulitis, erysipelas or impetigo", null, "IM11"],
  ["Intra-abdominal infection", null, "IM12"],
];
const focus = ["Nitrofurantoin","Amikacin","Azithromycin","Ceftriaxone","Ciprofloxacin","Meropenem","Cefotaxime","Fosfomycin"];
const normalize = name => name.trim().toLowerCase();
const atlasDrugs = data.gut_inhibition.map(row => row.antibiotic).sort();
const atlasRecords = new Map();
for (const row of data.gut_strain_evidence) {
  if (!atlasRecords.has(row.strain_id)) atlasRecords.set(row.strain_id, []);
  atlasRecords.get(row.strain_id).push(row);
}

function options(el, items, selected) {
  el.innerHTML = items.map(([value,label]) => `<option value="${esc(value)}">${esc(label)}</option>`).join("");
  if (selected !== undefined) el.value = selected;
}

function trends(drug, context) {
  if (!context) return "<p>No matched organism and specimen context in this case view.</p>";
  const rows = data.susceptibility.filter(row => normalize(row.antibiotic) === normalize(drug)
    && (context === "urine" ? row.specimen === "urine" : row.specimen === "blood" && row.organism === "Salmonella Typhi"));
  if (!rows.length) return "<p>No matching organism, specimen and drug records in the reviewed ICMR subset.</p>";
  const groups = [...new Set(rows.map(row => row.organism))];
  return groups.map(name => {
    const observations = rows.filter(row => row.organism === name).sort((a,b) => a.year - b.year);
    const first = observations[0], last = observations.at(-1);
    const delta = last.reported_susceptible_pct - first.reported_susceptible_pct;
    const change = observations.length > 1 ? `<p class="secondary">Change in susceptible share: ${delta > 0 ? "+" : ""}${delta.toFixed(1)} percentage points.</p>` : "";
    const bars = observations.map(row => `<div class="bar-line"><span>${row.year}</span><div class="bar" aria-hidden="true"><span style="width:${row.reported_susceptible_pct}%"></span></div><strong>${pct(row.reported_susceptible_pct)}</strong></div>
      <div class="secondary">${row.susceptible.toLocaleString("en-IN")} of ${row.tested.toLocaleString("en-IN")} tested isolates · ${source(row.source_table || "ICMR report", row.source_url)}</div>`).join("");
    return `<p><strong>${esc(name)}</strong> · ${esc(first.specimen)} isolates</p>${bars}${change}`;
  }).join("") + "<p class='hint'>These hospital surveillance samples provide context. The mix of participating facilities changed between reporting years.</p>";
}

function access(drug) {
  const match = row => normalize(row.antibiotic) === normalize(drug);
  const listing = data.nlem_listing.find(match);
  const prices = data.jan_aushadhi_product.filter(match);
  const nlem = listing ? `<p><strong>NLEM 2022:</strong> ${esc(listing.care_levels)} for listed formulations.</p>${source("NLEM schedule", listing.schedule_url)}`
    : "<p>NLEM care-level details are unavailable in this subset.</p>";
  if (!prices.length) return nlem + "<p>No verified pack-price entry in the displayed dataset.</p>";
  return nlem + `<div class="controls"><label>Catalogue pack<select id="pack"></select></label>
    <label>Units already prescribed<input id="quantity" type="number" min="1" max="10000" step="1" placeholder="e.g. 10"></label></div>
    <p id="cost" aria-live="polite"></p><p class="hint">November 2026 catalogue snapshot. Current pack price and local stock require confirmation.</p>
    ${source("Price snapshot", prices[0].source_url)}${source("Official product catalogue", PRICE)}`;
}

function renderCase() {
  const [,ruleId,whoId,context] = cases[Number($("case").value)];
  const drug = $("drug").value;
  const rule = data.step0_screening.find(row => row.rule_id === ruleId);
  const mapping = data.who_infection_mapping.find(row => row.mapping_id === whoId);
  const tiers = [...new Set(data.aware.filter(row => normalize(row.antibiotic) === normalize(drug)).map(row => row.tier))].join(", ");
  const gut = data.gut_inhibition.find(row => normalize(row.antibiotic) === normalize(drug));
  const step = rule
    ? `<span class="pill${rule.indication === "No routine antibiotics" ? " hit" : ""}">${esc(rule.indication)}</span><p>${esc(rule.context)}</p>${source(`ICMR 2025 · section ${rule.section}`, rule.source_url)}`
    : "<p>No reviewed ICMR Step 0 entry for this presentation.</p>";
  const who = mapping
    ? `<p><strong>${esc(mapping.population)}</strong></p><p>${esc(mapping.options)}</p><p class="secondary">${esc(mapping.context)}</p>${source(`WHO annex · pp. ${mapping.annex_pages}`, mapping.who_url)}${source(mapping.local_label, mapping.local_url)}`
    : "<p>No matching WHO pathway in the reviewed subset.</p>";
  const gutBody = gut?.tested
    ? `<p><strong>${gut.inhibition_hits} of ${gut.tested}</strong> tested strains showed growth inhibition in the lab.</p><p class="hint">The assay did not measure changes in patients' microbiomes.</p><a class="source" id="see-strains" href="#gut">See strain results</a>`
    : "<p>No direct result for this drug in the Maier panel used here.</p><a class='source' id='see-strains' href='#gut'>Open gut bacteria atlas</a>";
  $("review-results").innerHTML = [
    card("ICMR · Are antibiotics indicated?", step),
    card("WHO · Guideline options", who),
    card("AWaRe · Stewardship category", tiers
      ? `<p><span class="pill">${esc(tiers)}</span></p><p class="hint">AWaRe is a drug classification. The clinical indication and options are shown separately above.</p>${source("WHO AWaRe 2025", WHO)}`
      : `<p>No classification found in the imported WHO list.</p>${source("WHO AWaRe 2025", WHO)}`),
    card("ICMR · Susceptibility evidence", trends(drug, context)),
    card("Maier · Gut growth inhibition", gutBody),
    card("NLEM and Jan Aushadhi · Access and cost", access(drug)),
  ].join("");
  $("see-strains").addEventListener("click", () => {
    if (atlasDrugs.includes(drug)) {
      $("atlas-drug").value = drug;
      $("atlas-filter").value = "all";
      $("atlas-search").value = "";
      renderAtlas();
    }
  });
  if ($("pack")) {
    const prices = data.jan_aushadhi_product.filter(row => normalize(row.antibiotic) === normalize(drug));
    options($("pack"), prices.map(row => [row.product_code, row.formulation]));
    const update = () => {
      const pack = prices.find(row => row.product_code === $("pack").value);
      const count = $("quantity").valueAsNumber;
      const text = `${money.format(pack.pack_price_paise/100)} per pack of ${pack.units_per_pack} ${pack.unit_name}${pack.units_per_pack===1?"":"s"}.`;
      const packs = Number.isInteger(count) && count >= 1 && count <= 10000 ? Math.ceil(count / pack.units_per_pack) : null;
      $("cost").textContent = packs === null ? text : `${text} ${packs} whole pack${packs===1?"":"s"} cost ${money.format(packs*pack.pack_price_paise/100)}.`;
    };
    $("pack").addEventListener("change", update);
    $("quantity").addEventListener("input", update);
    update();
  }
}

function renderAtlas() {
  const drug = $("atlas-drug").value;
  const choice = $("atlas-filter").value;
  const needle = normalize($("atlas-search").value);
  const direct = data.gut_inhibition.find(row => row.antibiotic === drug);
  $("atlas-filter").disabled = !direct.tested;
  const visible = [...atlasRecords.values()].filter(rows => {
    const strain = rows[0];
    const match = normalize(`${strain.organism} ${strain.strain_id} ${strain.role_topic}`).includes(needle);
    const hit = rows.find(row => row.antibiotic === drug)?.growth_inhibited;
    return match && (!direct.tested || choice === "all" || hit === Number(choice === "yes"));
  }).sort((a,b) => a[0].organism.localeCompare(b[0].organism));
  $("atlas-status").textContent = direct.tested
    ? `${drug}: ${direct.inhibition_hits} of ${direct.tested} strains inhibited (adjusted p < 0.01). Showing ${visible.length} strains.`
    : `${drug}: no direct Maier result. Showing ${visible.length} strain profiles and results for other drugs.`;
  $("atlas-list").innerHTML = visible.map(rows => {
    const chosen = rows.find(row => row.antibiotic === drug);
    const row = chosen ?? rows[0];
    const tag = chosen ? (chosen.growth_inhibited ? "Inhibited" : "Not detected") : "No direct result";
    const p = value => value < .001 && value > 0 ? value.toExponential(2) : String(Number(value.toPrecision(4)));
    const followup = row.possible_decline_effect ?? "The effect of losing this strain from a person's gut has not been established.";
    const assay = rows.slice().sort((a,b) => a.antibiotic.localeCompare(b.antibiotic)).map(r =>
      `<div><strong>${esc(r.antibiotic)}</strong><br>${r.growth_inhibited ? "Inhibited" : "Not detected at cutoff"}<br>Adjusted p: ${p(r.adjusted_p_value)}</div>`).join("");
    return `<details class="strain"><summary><strong>${esc(row.organism)}</strong><span class="strain-id">${esc(row.strain_id)}</span>
      <span class="pill ${chosen?.growth_inhibited ? "hit" : "off"}">${tag}</span></summary>
      <div class="body"><p><strong>${esc(row.role_topic)}</strong> · ${esc(row.gut_role)}</p>
      <p><strong>If it declines:</strong> ${esc(followup)}</p>${source("Source for this profile", row.role_source_url)}
      <p class="hint">Lab results for this exact strain. The adjusted p-value indicates statistical evidence. It does not measure the magnitude of growth reduction.</p>
      <div class="assay">${assay}</div>${source("Maier et al. · Table S3a", MAIER)}</div></details>`;
  }).join("") || "<p>No strains match those filters.</p>";
}

function renderAudit() {
  const cohort = data.prescribing_audit[0];
  const flag = Number($("flag").value), action = Number($("action").value);
  $("flag-value").textContent = `${flag}%`;
  $("action-value").textContent = `${action}%`;
  const flagged = cohort.antibiotic_encounters * flag / 100;
  const avoided = flagged * action / 100;
  const rate = (cohort.antibiotic_encounters - avoided) / cohort.encounters * 100;
  $("audit-results").innerHTML = [[flagged.toFixed(1),"Expected flags"],[avoided.toFixed(1),"Expected visits avoiding an antibiotic"],[pct(rate),"Simulated prescribing rate"]]
    .map(([value,label]) => `<div><span class="metric-number">${value}</span><span>${label}</span></div>`).join("");
}

const classifications = [...new Set(data.aware.map(row => row.antibiotic))].filter(name => name && !focus.some(drug => normalize(drug) === normalize(name))).sort();
options($("case"), cases.map(([label],index) => [index,label]), "0");
options($("drug"), [...focus,...classifications].map(name => [name,name]), "Nitrofurantoin");
options($("atlas-drug"), atlasDrugs.map(name => [name,name]), "Nitrofurantoin");
for (const id of ["case","drug"]) $(id).addEventListener("change",renderCase);
for (const id of ["atlas-drug","atlas-filter"]) $(id).addEventListener("change",renderAtlas);
$("atlas-search").addEventListener("input",renderAtlas);
for (const id of ["flag","action"]) $(id).addEventListener("input",renderAudit);
$("source-list").innerHTML = [
  card("Clinical guidance", "<p>The site covers selected adult presentations. ICMR and WHO summaries are linked to their original sections for review.</p>" +
    source("ICMR 2025", "https://amrtg.icmr.org.in/") + source("WHO antibiotic book", "https://www.who.int/publications/i/item/9789240062382") + source("WHO AWaRe 2025", WHO)),
  card("India surveillance", "<p>The reviewed dataset holds 24 observations for 12 year-to-year comparisons. Case review shows specimen-matched results. Mixed-specimen and comparator data are available in the table below.</p>" +
    source("ICMR annual reports", "https://www.icmr.gov.in/reports?q=AMR") +
    "<details><summary>Show all reviewed observations</summary><div class='table-scroll' id='all-trends'></div></details>"),
  card("Gut study and strain roles", "<p>Maier S3a supplies 240 results for six measured drugs across a 40-strain panel. Profile notes use separate sources, usually at species level. The assay cannot tell whether a strain disappears from someone's gut after treatment.</p>" + source("Maier et al. (2018)", MAIER)),
  card("One Health", "<p>The WHO Tricycle protocol tracks a resistance indicator across humans, animals and the environment. This project includes that surveillance context and has no verified case-specific transmission links.</p>" + source("WHO One Health Tricycle protocol", ONE)),
].join("");
$("all-trends").innerHTML = `<table class="data-table"><caption>Reported susceptibility</caption><thead><tr><th>Year</th><th>Organism and specimen</th><th>Drug</th><th>Susceptible</th></tr></thead><tbody>${data.susceptibility.map(row =>
  `<tr><td>${row.year}</td><td>${esc(row.organism)}<br>${esc(row.specimen)}</td><td>${esc(row.antibiotic)}</td><td>${source(pct(row.reported_susceptible_pct),row.source_url)}</td></tr>`).join("")}</tbody></table>`;
renderCase();
renderAtlas();
renderAudit();
