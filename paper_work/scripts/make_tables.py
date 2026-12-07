"""Tables: Table 1 (cases), Table 2 (performance), and the curation summary, IUGS mapping and published results as data files.
Writes paper_work/tables/{*.csv, tables.xlsx, tables.md}."""
import sys, json
from pathlib import Path
import pandas as pd
ROOT = Path(sys.argv[1]); WORK = ROOT / "paper_work"; STUDY = ROOT / "igneous_study"
sys.path.insert(0, str(WORK / "scripts"))
from iugs_map import VOCAB, GROUPS, MINERALS

OUT = WORK / "tables"; OUT.mkdir(exist_ok=True)
S = json.load(open(WORK / "analysis" / "summary.json", encoding="utf-8"))
D = pd.read_csv(WORK / "analysis" / "per_case.csv")
GL = dict(GROUPS)
pct = lambda v: f"{100 * v:.1f}"

# ---------------------------------------------------------------- Table 1: performance
rows = []
LEV = [("L1_exact", "Exact rock name"), ("L2_root", "IUGS root name"), ("L3_group", "IUGS compositional group"),
       ("setting_ok", "Grain-size setting (plutonic / hypabyssal / volcanic)")]
for k, lab in LEV:
    o, s, p = S["models"]["opus"][k], S["models"]["sonnet"][k], S["paired"][k]
    rows.append(dict(Measure=lab, Chance=pct(S["chance"][k]),
                     Opus=f"{o['k']}/35 = {pct(o['p'])} ({pct(o['lo'])}–{pct(o['hi'])})",
                     Sonnet=f"{s['k']}/35 = {pct(s['p'])} ({pct(s['lo'])}–{pct(s['hi'])})",
                     Paired=f"{p['opus_only']} vs {p['sonnet_only']} discordant; exact McNemar p = {p['p_exact']:.3f}"))
for k, lab, ch in (("top1", "Most abundant mineral (Top-1)", 1 / 8), ("exact_set", "Exact mineral set", None)):
    o, s = S["models"]["opus"][k], S["models"]["sonnet"][k]
    rows.append(dict(Measure=lab, Chance=pct(ch) if ch else "–",
                     Opus=f"{o['k']}/35 = {pct(o['p'])} ({pct(o['lo'])}–{pct(o['hi'])})",
                     Sonnet=f"{s['k']}/35 = {pct(s['p'])} ({pct(s['lo'])}–{pct(s['hi'])})", Paired=""))
for k, lab in (("recall", "Mineral recall"), ("precision", "Mineral precision"), ("F1", "Mineral F1"),
               ("jaccard", "Mineral Jaccard index")):
    o, s = S["models"]["opus"][k], S["models"]["sonnet"][k]
    pr = ""
    if k == "F1":
        f = S["paired"]["F1"]
        pr = (f"difference {f['mean_diff']:.3f} ({f['lo']:.3f} to {f['hi']:.3f}); "
              f"Wilcoxon p = {f['wilcoxon_p']:.3f}")
    rows.append(dict(Measure=lab, Chance="–", Opus=f"{o['mean']:.3f} ({o['lo']:.3f}–{o['hi']:.3f})",
                     Sonnet=f"{s['mean']:.3f} ({s['lo']:.3f}–{s['hi']:.3f})", Paired=pr))
o, s = S["models"]["opus"], S["models"]["sonnet"]
rows.append(dict(Measure="Minerals listed per case (expert list: %.2f)" % o["mean_truth"], Chance="–",
                 Opus=f"{o['mean_listed']:.2f}", Sonnet=f"{s['mean_listed']:.2f}", Paired=""))
rows.append(dict(Measure="Name consistent with own mineral list", Chance="–",
                 Opus=f"{o['self_consistent']['k']}/35", Sonnet=f"{s['self_consistent']['k']}/35", Paired=""))
T1 = pd.DataFrame(rows).rename(columns={"Chance": "Chance (%)", "Opus": "Claude Opus 5.5", "Sonnet": "Claude Sonnet 5.5",
                                         "Paired": "Paired comparison"})

# ---------------------------------------------------------------- Table S1: cases
BIG = {"case_04", "case_10", "case_19", "case_29"}; B200 = {"case_07", "case_18", "case_30", "case_34", "case_35"}
LV = {"correct": "exact", "same root name": "root", "same group, other root": "group",
      "same group, other grain size": "group*", "other compositional group": "–"}
sys.argv = [sys.argv[0], str(ROOT)]
from casedata import species_mode, MATRIX_EN
r2 = []
for c in sorted(D.case.unique()):
    o = D[(D.case == c) & (D.model == "opus")].iloc[0]; s = D[(D.case == c) & (D.model == "sonnet")].iloc[0]
    n = o.truth; root, g, st, _ = VOCAB[n]
    r2.append({"Case": c[-2:], "Rock name (dataset)": n, "IUGS root name": root, "IUGS group": GL[g], "Setting": st,
               "Images (px; scale bar)": ("4908×3264; 200 µm" if c in BIG else "1280×1024; 200 µm" if c in B200
                                          else "1280×1024; 500 µm"),
               "Expert mode": species_mode(c) + (f"; {MATRIX_EN[c]}" if c in MATRIX_EN else ""),
               "Mineral classes (expert list)": o.minerals_truth.replace(";", ","),
               "Opus 5.5 name": o.answer, "Opus level": LV[o.error_type], "Opus F1": f"{o.F1:.2f}",
               "Sonnet 5.5 name": s.answer, "Sonnet level": LV[s.error_type], "Sonnet F1": f"{s.F1:.2f}"})
TS1 = pd.DataFrame(r2)

# ---------------------------------------------------------------- Table S2: curation
X = pd.ExcelFile(STUDY / "master_manifest.xlsx")
E = X.parse("Excluded"); RT = X.parse("RockTypes")
nc = E[E.status == "not_clean"]
REASON = {"mineral_ambiguous": "mineral not assignable to one class (e.g. generic feldspar, chloritised pyroxene, pseudoleucite)",
          "mineral_out_of_scope": "mineral outside the eight classes (ilmenite; calcite, apatite)",
          "minerals_parse_incomplete": "mineral without a modal percentage",
          "name_id_mismatch": "rock name inconsistent with section ID", "blank_minerals": "no mineral record",
          "photo_id_mismatch": "photograph IDs belong to another section",
          "missing_photo_suffix": "required frame missing"}
r3 = [dict(Stage="Igneous thin sections in the source", Sections=120, Note="40 type entries, 39 distinct rock names")]
for k, v in REASON.items():
    secs = nc[nc.reason_code == k].thin_section_id.nunique()
    CN2EN = dict(zip(RT.rock_name_cn, RT.rock_name_en))
    if secs: r3.append(dict(Stage="  excluded: " + v, Sections=secs,
                            Note=", ".join(sorted(CN2EN.get(z, z) for z in nc[nc.reason_code == k].rock_name_cn.unique()))))
r3.append(dict(Stage="Excluded sections (any reason; reasons can co-occur)", Sections=nc.thin_section_id.nunique(), Note=""))
r3.append(dict(Stage="Eligible sections", Sections=int(RT.n_thin_sections_clean.sum()), Note=""))
r3.append(dict(Stage="Rock names with no eligible section", Sections=int((RT.fill_status != "filled").sum()),
               Note=", ".join(RT[RT.fill_status != "filled"].rock_name_en)))
r3.append(dict(Stage="Cases (lowest catalogue number per rock name)", Sections=35, Note=""))
TS2 = pd.DataFrame(r3)

# ---------------------------------------------------------------- Table S3: IUGS mapping
SRC = {"diabase": "dolerite (synonym; Le Maitre et al. 2002, p. 5)", "charnockite": "orthopyroxene granite (Table 2.10)",
       "lherzolite": "pyroxene-peridotite field (Fig. 2.9)", "pyroxene monzonite porphyry": "monzonite; 'porphyry' as textural qualifier",
       "granite porphyry": "granite; 'porphyry' as textural qualifier"}
TS3 = pd.DataFrame([{"Rock name (dataset)": n, "IUGS root name": v[0], "IUGS compositional group": GL[v[1]], "Setting": v[2],
                     "Essential mineral classes": ", ".join(m for m in MINERALS if m in v[3]) or "–",
                     "Note": SRC.get(n, "")} for n, v in sorted(VOCAB.items(), key=lambda t: ([g for g, _ in GROUPS].index(t[1][1]), t[0]))])

# ---------------------------------------------------------------- Table 2: published results
o, s = S["models"]["opus"], S["models"]["sonnet"]
B = [("Zeng et al. 2026", "4 CNNs (VGG16, ResNet50, InceptionV3, EfficientNetB0)", "supervised", "image-level 8:1:1", "108 lithologies", "87.1–96.2"),
     ("Zeng et al. 2026", "4 CNNs", "supervised", "thin-section-wise, 3-fold", "100 lithologies", "50.4–58.2"),
     ("Zeng et al. 2026", "InceptionV3, predictions pooled", "supervised", "thin-section-wise, 3-fold", "3 rock families", "85.6"),
     ("Zeng et al. 2026", "CN-CLIP (best variant)", "contrastive fine-tuning", "image-level 8:1:1 hold-out", "10 / 4 candidate names", "77.7 / 90.6"),
     ("Zeng et al. 2026", "CN-CLIP (best variant)", "contrastive fine-tuning", "image-level 8:1:1 hold-out", "major mineral, 10 / 4 candidates", "40.1 / 66.5"),
     ("Wei et al. 2026", "HFANet", "supervised", "image-level 70:15:15", "6 igneous groups", "91.5"),
     ("Yan 2026", "XPP", "self-supervised + 1 labelled shot", "cross-slide episodes", "5-way 1-shot", "89.3"),
     ("This study", "Claude Opus 5.5", "none", "one unseen section per rock type", "35 names / IUGS group / major mineral (8)",
      f"{pct(o['L1_exact']['p'])} / {pct(o['L3_group']['p'])} / {pct(o['top1']['p'])}"),
     ("This study", "Claude Sonnet 5.5", "none", "one unseen section per rock type", "35 names / IUGS group / major mineral (8)",
      f"{pct(s['L1_exact']['p'])} / {pct(s['L3_group']['p'])} / {pct(s['top1']['p'])}")]
T2 = pd.DataFrame(B, columns=["Study", "Method", "Training on these data", "Evaluation split", "Task", "Accuracy (%)"])

TABLES = {"Table1_cases": TS1, "Table2_performance": T1, "published_results": T2,
          "case_curation": TS2, "IUGS_mapping": TS3}
with pd.ExcelWriter(OUT / "tables.xlsx") as xw:
    for k, t in TABLES.items():
        t.to_csv(OUT / f"{k}.csv", index=False, encoding="utf-8-sig"); t.to_excel(xw, sheet_name=k[:31], index=False)
with open(OUT / "tables.md", "w", encoding="utf-8") as f:
    for k, t in TABLES.items():
        f.write(f"## {k}\n\n" + t.to_markdown(index=False) + "\n\n")
print("written", list(TABLES))
