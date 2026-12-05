# Genetic-PBL

## Antibiotic Stewardship Explorer

This research and teaching website brings together adult guideline summaries, WHO AWaRe classification, Indian hospital susceptibility data, the Maier gut bacterial screen, medicine cost lookup, and a prescribing-audit simulator.

The [hosted project site](https://antibiotic-stewardship-explorer.fondpark512.chatgpt.site) has private access. For a local demo, open [`stewardship_site/dist/index.html`](stewardship_site/dist/index.html) in a browser after cloning or downloading this repository. The included web files run without a server or package installation.

## Repository layout

| Path | Contents |
|---|---|
| [`stewardship_site/dist/`](stewardship_site/dist/) | HTML, CSS, JavaScript, and the exported evidence used by the live website |
| [`stewardship_site/build_data.py`](stewardship_site/build_data.py) | SQLite-to-website export and additional sourced notes for the 40-strain gut atlas |
| [`stewardship_foundation/`](stewardship_foundation/) | SQLite database, CSV exports, earlier Streamlit prototype, and Python data-build scripts |

## Rebuild the website data

The reviewed database is included. From the repository root, run:

```sh
python stewardship_site/build_data.py
```

To rebuild the database itself, use Python 3.10 or newer and install `openpyxl`. Download the [WHO 2025 AWaRe workbook](https://www.who.int/publications/i/item/B09489) and the [Maier original supplementary files](https://www.ebi.ac.uk/europepmc/webservices/rest/PMC6108420/supplementaryFiles). Extract the Table 3 workbook from the Maier archive.

```sh
python -m pip install openpyxl
python stewardship_foundation/build_stewardship.py path/to/B09489-eng.xlsx stewardship_foundation --maier-source path/to/NIHMS76168-supplement-Supplementary_table_3.xlsx
python stewardship_site/build_data.py
```

The website displays laboratory inhibition results and sourced ecological context. Clinical validation is pending. The audit uses hypothetical assumptions, and medicine prices come from a catalogue snapshot. See [dataset methods and provenance](stewardship_foundation/README.md) for details.
