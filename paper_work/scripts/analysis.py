"""Re-scoring of the blind thin-section study on an IUGS-grounded hierarchy.

Usage: python -I analysis.py <paper_root>
Reads the frozen manifest and the raw answer files; writes paper_work/analysis/.
"""
import sys, json, re
from pathlib import Path
import numpy as np, pandas as pd
from scipy import stats

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = Path(sys.argv[1]); STUDY = ROOT / "igneous_study"
OUT = ROOT / "paper_work" / "analysis"; OUT.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(Path(__file__).parent))
from iugs_map import VOCAB, MINERALS, GROUNDMASS_EXTRA, GROUPS

def _answers_dir(model):
    """Answer folder for one model: igneous_study/answers/<model>55, or igneous_study/answers_<model>55*."""
    cands = [Path("answers") / f"{model}55"] + sorted(p.relative_to(STUDY) for p in STUDY.glob(f"answers_{model}55*"))
    for cand in cands:
        if (STUDY / cand).is_dir(): return str(cand)
    raise SystemExit(f"answer folder for {model} not found under {STUDY}")
MODELS = {"opus": _answers_dir("opus"), "sonnet": _answers_dir("sonnet")}
LABEL = {"opus": "Claude Opus 5.5", "sonnet": "Claude Sonnet 5.5"}

# ---------------------------------------------------------------- truth
man = pd.read_excel(STUDY / "master_manifest.xlsx", sheet_name="Manifest")
man = man.drop_duplicates("case_id").set_index("case_id").sort_index()
slide = pd.read_excel(STUDY / "igneous_slide_info.xlsx", header=None).iloc[3:].set_index(1)
SERIES = {"超基性（超镁铁质）岩": "ultramafic", "超基性岩": "ultramafic", "基性岩": "mafic",
          "中性岩": "intermediate", "酸性岩": "acid", "碱性岩及相关岩石": "alkaline"}

def parse_pct(s):
    out = []
    for item in str(s).split(";"):
        m = re.match(r"\s*(.+?)\s+[>＞]?\s*([\d.]+)%", item)
        out.append((m.group(1).strip(), float(m.group(2))))
    return out

truth = {}
for cid, r in man.iterrows():
    pct = parse_pct(r.minerals_en_with_pct)
    agg = {}
    for m, v in pct: agg[m] = agg.get(m, 0) + v
    major = set(agg)
    name = r.rock_name_en
    extra = GROUNDMASS_EXTRA.get(name, (set(), ""))[0]
    src = slide.loc[r.thin_section_id]
    truth[cid] = dict(name=name, major=major, recorded=major | extra, pct=agg,
                      top=max(agg.values()), series=SERIES[src[2]],
                      magmatism="intrusive" if "侵入" in str(src[15]) else "volcanic",
                      texture_cn=str(src[9]), matrix_cn=str(src[7]), thin_section=r.thin_section_id)

# ---------------------------------------------------------------- answers
def read_answer(p):
    txt = p.read_text(encoding="utf-8").strip().splitlines()
    mins = [l for l in txt if l.lower().startswith("minerals:")][0].split(":", 1)[1]
    name = [l for l in txt if l.lower().startswith("rock name:")][0].split(":", 1)[1].strip().lower()
    ml = [m.strip().lower() for m in mins.split(",") if m.strip()]
    assert all(m in MINERALS for m in ml) and name in VOCAB, (p, ml, name)
    return ml, name

rows = []
for mk, folder in MODELS.items():
    for cid, t in truth.items():
        ml, nm = read_answer(STUDY / folder / f"{cid}.txt")
        ps = set(ml); tv, pv = VOCAB[t["name"]], VOCAB[nm]
        tp_major = ps & t["major"]
        rec = len(tp_major) / len(t["major"])
        prec = len(ps & t["recorded"]) / len(ps)
        prec_strict = len(tp_major) / len(ps)
        f1 = 0 if rec + prec == 0 else 2 * rec * prec / (rec + prec)
        top1 = t["pct"].get(ml[0], -1) == t["top"]
        ess_pred = pv[3]; ess_truth = tv[3]
        rows.append(dict(
            model=mk, case=cid, truth=t["name"], answer=nm, series=t["series"],
            magmatism=t["magmatism"], setting_truth=tv[2], group_truth=tv[1],
            L1_exact=nm == t["name"], L2_root=pv[0] == tv[0], L3_group=pv[1] == tv[1],
            setting_ok=pv[2] == tv[2],
            series_ok=None,  # filled below
            minerals_truth="; ".join(sorted(t["major"], key=MINERALS.index)),
            minerals_recorded_extra="; ".join(sorted(t["recorded"] - t["major"])),
            minerals_answer="; ".join(ml),
            recall=rec, precision=prec, precision_major_only=prec_strict, F1=f1,
            jaccard=len(ps & t["recorded"]) / len(ps | t["major"]),
            exact_set=(t["major"] <= ps <= t["recorded"]), top1=top1,
            n_listed=len(ml), n_truth=len(t["major"]),
            self_consistent=ess_pred <= ps and not ({"quartz", "feldspathoid"} <= ps),
            qf_conflict={"quartz", "feldspathoid"} <= ps,
            truth_supported=ess_truth <= ps,
        ))
df = pd.DataFrame(rows)
name2series = {t["name"]: t["series"] for t in truth.values()}
df["series_ok"] = [name2series[a] == s for a, s in zip(df.answer, df.series)]
# Error anatomy along the IUGS hierarchy (mutually exclusive, checked in order)
df["error_type"] = np.select(
    [df.L1_exact, df.L2_root, df.L3_group & ~df.setting_ok, df.L3_group],
    ["correct", "same root name", "same group, other grain size", "same group, other root"],
    default="other compositional group")

# ---------------------------------------------------------------- statistics
def wilson(k, n, z=1.959964):
    p = k / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d; h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return p, c - h, c + h

def mcnemar(a, b):
    b_only = int((a & ~b).sum()); c_only = int((~a & b).sum()); n = b_only + c_only
    p = 1.0 if n == 0 else min(1.0, 2 * stats.binom.cdf(min(b_only, c_only), n, 0.5))
    return b_only, c_only, p

rng = np.random.RandomState(42); B = 10000
idx = rng.randint(0, 35, size=(B, 35))
def boot_mean(x):
    x = np.asarray(x, float); bs = x[idx].mean(1)
    return x.mean(), np.percentile(bs, 2.5), np.percentile(bs, 97.5)

chance = {}
names = list(VOCAB)
for lvl, k in [("L1_exact", None), ("L2_root", 0), ("L3_group", 1), ("setting_ok", 2)]:
    vals = []
    for t in truth.values():
        if k is None: vals.append(1 / 35)
        else: vals.append(sum(VOCAB[n][k] == VOCAB[t["name"]][k] for n in names) / 35)
    chance[lvl] = float(np.mean(vals))
chance["series_ok"] = float(np.mean([sum(name2series[n] == t["series"] for n in names) / 35 for t in truth.values()]))

summary = {"n_cases": 35, "chance": chance, "models": {}}
for mk in MODELS:
    d = df[df.model == mk].sort_values("case"); s = {}
    for lvl in ["L1_exact", "L2_root", "L3_group", "setting_ok", "series_ok", "top1", "exact_set", "self_consistent"]:
        k = int(d[lvl].sum()); p, lo, hi = wilson(k, 35); s[lvl] = dict(k=k, p=p, lo=lo, hi=hi)
    for m in ["precision", "recall", "F1", "jaccard", "precision_major_only"]:
        mean, lo, hi = boot_mean(d[m]); s[m] = dict(mean=mean, lo=lo, hi=hi)
    s["qf_conflict"] = int(d.qf_conflict.sum())
    s["mean_listed"] = float(d.n_listed.mean()); s["mean_truth"] = float(d.n_truth.mean())
    s["error_types"] = d.error_type.value_counts().to_dict()
    summary["models"][mk] = s

o = df[df.model == "opus"].sort_values("case").reset_index(drop=True)
so = df[df.model == "sonnet"].sort_values("case").reset_index(drop=True)
paired = {}
for lvl in ["L1_exact", "L2_root", "L3_group", "setting_ok"]:
    a, b = o[lvl].values.astype(bool), so[lvl].values.astype(bool)
    bo, co, p = mcnemar(a, b)
    paired[lvl] = dict(both=int((a & b).sum()), opus_only=bo, sonnet_only=co, neither=int((~a & ~b).sum()), p_exact=p)
diff = o.F1.values - so.F1.values
bs = diff[idx].mean(1)
w = stats.wilcoxon(o.F1, so.F1, zero_method="wilcox")
paired["F1"] = dict(mean_diff=float(diff.mean()), lo=float(np.percentile(bs, 2.5)), hi=float(np.percentile(bs, 97.5)),
                    wilcoxon_W=float(w.statistic), wilcoxon_p=float(w.pvalue), n_nonzero=int((diff != 0).sum()))
summary["paired"] = paired

# per-mineral
pm = []
for mk in MODELS:
    d = df[df.model == mk]
    for m in MINERALS:
        tp = fp_g = fp_u = fn = 0
        for _, r in d.iterrows():
            t = truth[r.case]; ps = set(r.minerals_answer.split("; "))
            if m in ps and m in t["major"]: tp += 1
            elif m in ps and m in t["recorded"]: fp_g += 1
            elif m in ps: fp_u += 1
            elif m in t["major"]: fn += 1
        pm.append(dict(model=mk, mineral=m, TP=tp, groundmass=fp_g, unrecorded=fp_u, FN=fn,
                       n_truth=tp + fn, n_answered=tp + fp_g + fp_u,
                       recall=tp / (tp + fn) if tp + fn else np.nan,
                       precision=(tp + fp_g) / (tp + fp_g + fp_u) if tp + fp_g + fp_u else np.nan))
pmdf = pd.DataFrame(pm)

# strata
strata = []
for mk in MODELS:
    d = df[df.model == mk]
    for col in ["series", "setting_truth", "group_truth"]:
        for g, dd in d.groupby(col):
            strata.append(dict(model=mk, stratum=col, level=g, n=len(dd),
                               L1=dd.L1_exact.mean(), L2=dd.L2_root.mean(), L3=dd.L3_group.mean(),
                               setting=dd.setting_ok.mean(), F1=dd.F1.mean(), recall=dd.recall.mean(),
                               precision=dd.precision.mean()))
stdf = pd.DataFrame(strata)

# ---------------------------------------------------------------- write
summary["truth"] = {c: dict(name=t["name"], major=sorted(t["major"]), recorded=sorted(t["recorded"]),
                            pct=t["pct"], series=t["series"], magmatism=t["magmatism"],
                            thin_section=t["thin_section"], matrix_cn=t["matrix_cn"])
                    for c, t in truth.items()}
(OUT / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1, default=float), encoding="utf-8")
with pd.ExcelWriter(OUT / "analysis.xlsx") as xw:
    df.to_excel(xw, "PerCase", index=False); pmdf.to_excel(xw, "PerMineral", index=False)
    stdf.to_excel(xw, "Strata", index=False)
    pd.DataFrame([dict(name=n, root=v[0], group=v[1], setting=v[2], essential="; ".join(sorted(v[3])))
                  for n, v in VOCAB.items()]).to_excel(xw, "IUGS_vocab", index=False)
df.to_csv(OUT / "per_case.csv", index=False, encoding="utf-8-sig")

# ---------------------------------------------------------------- report
pd.set_option("display.width", 250)
print("chance:", {k: round(v, 3) for k, v in chance.items()})
for mk, s in summary["models"].items():
    print(f"\n== {LABEL[mk]}")
    for k, v in s.items():
        if isinstance(v, dict) and "p" in v: print(f"  {k:16s} {v['k']:2d}/35 = {v['p']:.3f} [{v['lo']:.3f}, {v['hi']:.3f}]")
        elif isinstance(v, dict) and "mean" in v: print(f"  {k:16s} {v['mean']:.3f} [{v['lo']:.3f}, {v['hi']:.3f}]")
        else: print(f"  {k:16s} {v}")
print("\npaired:", json.dumps(paired, indent=1))
print(pmdf.to_string()); print(stdf[stdf.stratum != "group_truth"].round(3).to_string())
print(df[~df.L1_exact][["model", "case", "truth", "answer", "L2_root", "L3_group", "setting_ok", "error_type"]].to_string())
