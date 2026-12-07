# claude-igneous-petrography

Code, model answers and results for:

> Mahzad, M. *General-purpose vision-language models identify minerals and name igneous rocks from polarised-light photomicrographs without training.*

Claude Opus 5.5 and Claude Sonnet 5.5 were each given 35 igneous thin sections from the Nanjing University teaching collection. Every section was shown as three photomicrographs of one field of view: plane-polarised light, and crossed polars at 0° and 45°. For each section the models listed the minerals present and named the rock. The answers are scored against the expert record along the IUGS classification hierarchy.

## Data

The photomicrographs and the expert record come from:

Lai, W. et al. *Photomicrograph dataset of rocks for petrology teaching in Nanjing University* (version 1). Science Data Bank, https://doi.org/10.11922/sciencedb.j00001.00097 (2020).

The images are not redistributed here. To rebuild the image-based figures, download the dataset, extract the igneous photomicrographs to `igneous_study/igneous_images/`, and recreate the blind case folders (step 2 below).

The dataset's slide table is not included either. It is needed only to rerun `build_manifest.py`: download it from the same dataset record and save it as `igneous_study/igneous_slide_info.xlsx` first.

## Layout

```text
igneous_study/
  Prompt.txt                  prompt given with every case (verbatim)
  master_manifest.xlsx        curated manifest: 35 cases, mineral map, exclusions, checks
  build_manifest.py           builds master_manifest.xlsx from the source record
  build_case_folders.py       builds the blinded case folders (case_01–case_35, img1–img3)
  blind_study/_log/build_log.xlsx   alias key with SHA-256 checksums of every copied image
  answers/opus55/case_NN.txt        Claude Opus 5.5 answers
  answers/sonnet55/case_NN.txt      Claude Sonnet 5.5 answers
paper_work/
  scripts/                    scoring, statistics, figures, tables, manuscript build
  analysis/                   summary.json, per_case.csv, analysis.xlsx
  tables/                     Tables 1–2 of the paper, case curation, IUGS mapping, published results (csv, xlsx, md)
  figures/                    Figures 1–8 of the paper (PDF and 600-dpi PNG)
```

## Reproducing the results

Python 3.12. Install the requirements:

```bash
pip install -r requirements.txt
```

Each script takes the repository root as its only argument:

```bash
ROOT=$(pwd)
# 1. curated manifest from the source record (optional; master_manifest.xlsx is included; needs the dataset's slide table, see Data)
python igneous_study/build_manifest.py igneous_study/igneous_slide_info.xlsx --out igneous_study/master_manifest.xlsx
# 2. blinded case folders (needed only for the image-based figures)
python igneous_study/build_case_folders.py --manifest igneous_study/master_manifest.xlsx --images igneous_study/igneous_images --out igneous_study/blind_study
# 3. scoring and statistics -> paper_work/analysis/
python paper_work/scripts/analysis.py "$ROOT"
# 4. figures -> paper_work/figures/
for f in workflow model accuracy iugs confusion minerals cases baselines; do
  python paper_work/scripts/fig_$f.py "$ROOT"
done
# 5. tables -> paper_work/tables/
python paper_work/scripts/make_tables.py "$ROOT"
```

Steps 3 and 5 and the figures `fig_accuracy`, `fig_iugs`, `fig_minerals`, `fig_baselines` and `fig_confusion` need only the files in this repository. `fig_workflow`, `fig_model` and `fig_cases` also read the photomicrographs.

## Scoring

- **Rock names** are scored at four levels: exact name; IUGS root name (qualifiers removed, recommended synonyms merged); IUGS compositional group; and grain-size setting (plutonic, hypabyssal, volcanic). The mapping of all 35 names is in `paper_work/scripts/iugs_map.py` and `paper_work/tables/IUGS_mapping.csv`.
- **Minerals** are scored as sets over eight IUGS classes: quartz, alkali feldspar, plagioclase, feldspathoid, olivine, pyroxene, amphibole and mica. The scores are recall, precision, F1, Jaccard index, exact set and most abundant mineral.
- **Statistics:**
  - Wilson intervals for proportions.
  - Percentile bootstrap intervals for mean scores (10,000 resamples, seed 42).
  - Exact McNemar tests for paired binary outcomes.
  - Wilcoxon signed-rank test for paired F1.

## Licence

Code: MIT (see `LICENSE`). Model answers and derived results: CC BY 4.0. The source photomicrographs and the expert record remain under the terms of the Science Data Bank dataset.
