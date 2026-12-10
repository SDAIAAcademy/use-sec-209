# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy>=1.26", "pillow>=10.0"]
# ///
"""Write the file pack of USE-SEC-209 (Mateen Metal Industries) into labs/files/ and the
reference numbers into labs/solutions/key.json.

    uv run labs/_tools/prepare_files.py --raw <a folder outside the course>
    uv run labs/_tools/prepare_files.py --only inspection

The inspection images are drawn by the course itself (nut_images.py): synthetic tee nuts with
planted defects, so the pack carries no third-party licence. The raw folder holds the one public
set, as NASA publishes it:
    <raw>/CMAPSSData/           NASA C-MAPSS (train_FD001.txt, train_FD003.txt)
"--only inspection" redraws the images and recomputes labs 1.2 to 1.5 and the texts, keeping
the rest of key.json; it needs no raw folder.
Nothing random is left unseeded: the same inputs give the same bytes.
"""
import argparse
import csv
import json
import math
import pathlib
import shutil
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = pathlib.Path(__file__).resolve().parent
LABS = HERE.parent
FILES = LABS / "files"
SOL = LABS / "solutions"
sys.path.insert(0, str(HERE))
import case_texts as T  # noqa: E402
import nut_images  # noqa: E402

SEED = 209


def write_csv(path, header, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)


def write_text(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.strip() + "\n", encoding="utf-8", newline="\n")


# ---------------------------------------------------------------- inspection

def nut_features(img):
    im = img.convert("RGB").resize((128, 128), Image.BILINEAR)
    a = np.asarray(im, dtype=np.float64) / 255.0
    g = a.mean(2)
    yy, xx = np.mgrid[0:128, 0:128]
    r = np.hypot(yy - 63.5, xx - 63.5)
    bins = np.minimum((r / 64 * 24).astype(int), 23)
    cnt = np.maximum(np.bincount(bins.ravel(), None, 24), 1)

    def radial(ch):
        return np.bincount(bins.ravel(), ch.ravel(), 24) / cnt

    f = [radial(a[..., 0]), radial(a[..., 1]), radial(a[..., 2]), radial(g)]
    m = radial(g)
    f.append(np.sqrt(radial((g - m[bins]) ** 2)))
    gy, gx = np.gradient(g)
    f.append(radial(np.hypot(gx, gy)))
    th = np.arctan2(yy - 63.5, xx - 63.5)
    ab = ((th + np.pi) / (2 * np.pi) * 36).astype(int) % 36
    mask = (r > 20) & (r < 60)
    ang = np.bincount(ab[mask], g[mask], 36) / np.maximum(np.bincount(ab[mask], None, 36), 1)
    f.append(np.sort(ang))
    hsv = np.asarray(im.convert("HSV"), dtype=np.float64) / 255.0
    nut = g > 0.25
    f.append(np.histogram(hsv[..., 0][nut], bins=12, range=(0, 1), weights=hsv[..., 1][nut])[0]
             / max(nut.sum(), 1) * 10)
    f.append(np.array([nut.sum() / 1000.0]))
    return np.concatenate(f)


# the class of each image of the pack, N001 to N200 (85 defects, 115 good); g is good
PLAN = ("bgfggggggbgggfggfscbggscsfgsggfggsfgbggsffgfggbgscgfggggggsgsggfgggsbgsgbgfbsgbggbbsgggcgcgbsggg"
        "gbbgggggggfggbfgbgggffggbfcfgggggbgsgsggcgcccgbcfgggsfgggbggsfgcggggbgcgcgcgggcgcggcsgggbssggcggcggbgggg")
CLASS = {"b": "bent", "c": "color", "f": "flip", "s": "scratch", "g": "good"}
SCORE_SHIFT, SCORE_SPREAD = 0.8, 0.7  # Basar's calibration of distance to score


def build_inspection(key):
    rng = np.random.default_rng(SEED)
    # 127 good parts the vendor fitted on, never in the pack
    fit = [nut_images.render(rng, "good") for _ in range(127)]
    pack = [(nut_images.render(rng, CLASS[ch], float(rng.uniform(0.15, 1.0))), CLASS[ch]) for ch in PLAN]
    assert len(pack) == 200, len(pack)
    # two clear examples of each class for the labelling guide, never in the pack
    guide = [(nut_images.render(rng, c, 1.0 if c == "bent" else 0.8, size=320), c) for c in ["bent", "color", "flip", "scratch"] for _ in range(2)]

    F = np.array([nut_features(p) for p in fit])
    mu, sd = F.mean(0), F.std(0) + 1e-6
    Z = (F - mu) / sd

    def dist(z, skip=None):
        d = np.sqrt(((Z - z) ** 2).sum(1))
        if skip is not None:
            d[skip] = np.inf
        return float(np.sort(d)[:3].mean())

    loo = np.array([dist(Z[i], i) for i in range(len(Z))])
    centre, scale = float(np.median(loo)), float(np.std(loo))

    out = FILES / "inspection"
    if out.exists():
        shutil.rmtree(out)
    (out / "images").mkdir(parents=True)
    (out / "guide").mkdir(parents=True)
    rows_ref, rows_score = [], []
    thumbs = []
    for i, (im, c) in enumerate(pack, 1):
        iid = f"N{i:03d}"
        im.save(out / "images" / f"{iid}.jpg", quality=85, optimize=True)
        thumbs.append((iid, im))
        z = (nut_features(im) - mu) / sd
        s = 1.0 / (1.0 + math.exp(-(dist(z) - centre - SCORE_SHIFT * scale) / (SCORE_SPREAD * scale)))
        rows_score.append([iid, f"{s:.2f}"])
        rows_ref.append([iid, "ok" if c == "good" else "defect", "" if c == "good" else c])
    for j, (im, c) in enumerate(guide, 1):
        im.save(out / "guide" / f"G{j}_{c}.jpg", quality=88, optimize=True)
    # contact sheets of 50 images, 5 across, with the id under each picture
    (out / "sheets").mkdir()
    for k in range(4):
        sheet = Image.new("RGB", (5 * 210, 10 * 232), "white")
        dr = ImageDraw.Draw(sheet)
        for n, (iid, im) in enumerate(thumbs[k * 50:(k + 1) * 50]):
            x, y = (n % 5) * 210 + 5, (n // 5) * 232 + 5
            sheet.paste(im.resize((200, 200), Image.LANCZOS), (x, y))
            dr.text((x + 80, y + 205), iid, fill="black")
        sheet.save(out / "sheets" / f"sheet_{k + 1}_N{k * 50 + 1:03d}-N{k * 50 + 50:03d}.jpg",
                   quality=85, optimize=True)
    # the guide's eight examples on one sheet, since a web page cannot list a folder
    gs = Image.new("RGB", (4 * 330, 2 * 352), "white")
    dr = ImageDraw.Draw(gs)
    for j, (im, c) in enumerate(guide):
        x, y = (j // 2) * 330 + 5, (j % 2) * 352 + 5
        gs.paste(im, (x, y))
        dr.text((x + 130, y + 325), f"G{j + 1} {c}", fill="black")
    gs.save(out / "sheets" / "guide_G1-G8.jpg", quality=88, optimize=True)
    write_csv(out / "labels_template.csv", ["image_id", "label", "defect_type", "unsure"],
              [[f"N{i:03d}", "", "", ""] for i in range(1, 201)])
    write_csv(out / "model_scores.csv", ["image_id", "basar_score"], rows_score)
    write_csv(FILES / "start" / "reference_labels.csv", ["image_id", "label", "defect_type"], rows_ref)

    # inspectors A and B: two inspectors' labels of the whole pack, with planted misses by class
    def inspector(seed, miss_p, false_p):
        r = np.random.default_rng(seed)
        res = []
        for iid, lab, c in rows_ref:
            u = r.random()
            if lab == "defect":
                res.append([iid, "ok", ""] if u < miss_p[c] else [iid, "defect", c])
            else:
                res.append([iid, "defect", "scratch"] if u < false_p else [iid, "ok", ""])
        return res
    rows_a = inspector(SEED + 1, {"scratch": 0.10, "bent": 0.05, "color": 0.0, "flip": 0.0}, 0.02)
    rows_b = inspector(SEED + 6, {"scratch": 0.45, "bent": 0.15, "color": 0.05, "flip": 0.0}, 0.06)
    write_csv(out / "inspector_a_labels.csv", ["image_id", "label", "defect_type"], rows_a)
    write_csv(out / "inspector_b_labels.csv", ["image_id", "label", "defect_type"], rows_b)
    write_text(out / "README.txt", T.IMAGES_README)
    write_text(out / "labelling_guide.txt", T.LABELLING_GUIDE)

    ref = {r[0]: (r[1], r[2]) for r in rows_ref}
    sc = {r[0]: float(r[1]) for r in rows_score}
    n_def = sum(1 for v in ref.values() if v[0] == "defect")
    n_ok = 200 - n_def
    same = sum(1 for a, b in zip(rows_a, rows_b) if a[1] == b[1])
    either = sum(1 for a, b in zip(rows_a, rows_b) if "defect" in (a[1], b[1]))
    both = sum(1 for a, b in zip(rows_a, rows_b) if a[1] == b[1] == "defect")
    dis_by = {}
    for a, b in zip(rows_a, rows_b):
        if a[1] != b[1]:
            c = a[2] or b[2]
            dis_by[c] = dis_by.get(c, 0) + 1

    def vs_ref(rows):
        return {"agree": sum(1 for r in rows if r[1] == ref[r[0]][0]),
                "missed": sum(1 for r in rows if ref[r[0]][0] == "defect" and r[1] == "ok"),
                "false_calls": sum(1 for r in rows if ref[r[0]][0] == "ok" and r[1] == "defect")}
    key["1.3"] = {"a_b_same": same, "either_defect": either, "both_defect": both,
                  "positive_agreement": round(both / either, 3), "disagreements_by_class": dis_by,
                  "a_vs_reference": vs_ref(rows_a), "b_vs_reference": vs_ref(rows_b),
                  "defects_121_200": sum(1 for i in range(121, 201) if ref[f"N{i:03d}"][0] == "defect")}
    key["1.2"] = {"defects_1_120": sum(1 for i in range(1, 121) if ref[f"N{i:03d}"][0] == "defect"),
                  "by_class_1_120": {c: sum(1 for i in range(1, 121) if ref[f"N{i:03d}"][1] == c)
                                     for c in ["bent", "color", "flip", "scratch"]}}

    # error table across thresholds
    table = {}
    for t in [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7]:
        miss = sum(1 for k, v in ref.items() if v[0] == "defect" and sc[k] < t)
        fr = sum(1 for k, v in ref.items() if v[0] == "ok" and sc[k] >= t)
        per = {c: sum(1 for k, v in ref.items() if v[1] == c and sc[k] < t) for c in ["bent", "color", "flip", "scratch"]}
        table[f"{t:.1f}"] = {"missed": miss, "false_rejects": fr,
                             "miss_rate": round(miss / n_def, 4), "frr": round(fr / n_ok, 4),
                             "missed_by_class": per}
    counts = {c: sum(1 for v in ref.values() if v[1] == c) for c in ["bent", "color", "flip", "scratch"]}
    key["1.4"] = {"defects": n_def, "goods": n_ok, "by_class": counts, "table": table}
    write_csv(FILES / "start" / "rates_by_threshold.csv",
              ["threshold", "defects", "missed", "miss_rate", "goods", "false_rejects", "false_reject_rate"],
              [[t, n_def, v["missed"], f"{v['miss_rate']:.4f}", n_ok, v["false_rejects"], f"{v['frr']:.4f}"]
               for t, v in table.items()])
    return ref, sc


def build_costing(key):
    c = T.INSPECTION_COSTS
    write_csv(FILES / "inspection" / "cost_sheet.csv", ["item", "value", "unit"],
              [[k, v[0], v[1]] for k, v in c.items()])
    p = c["line_defect_rate"][0]
    cm, cf = c["cost_per_escaped_defect"][0], c["cost_per_false_reject"][0]
    speed, cap = c["line_speed"][0], c["reinspection_capacity"][0]
    res = {}
    for t, v in key["1.4"]["table"].items():
        cost = 1000 * (p * v["miss_rate"] * cm + (1 - p) * v["frr"] * cf)
        naive = 1000 * ((85 / 200) * v["miss_rate"] * cm + (115 / 200) * v["frr"] * cf)
        flagged_per_min = speed * ((1 - p) * v["frr"] + p * (1 - v["miss_rate"]))
        res[t] = {"cost_per_1000": round(cost, 1), "cost_at_pack_prevalence": round(naive, 1),
                  "flagged_per_min": round(flagged_per_min, 1), "within_capacity": flagged_per_min <= cap}
    no_model = round(1000 * p * cm, 1)
    best = min(res, key=lambda t: res[t]["cost_per_1000"])
    feasible = [t for t in res if res[t]["within_capacity"]]
    best_feasible = min(feasible, key=lambda t: res[t]["cost_per_1000"]) if feasible else None
    # line S: a synthetic parallel example for the slides (never in the labs)
    rs = np.random.default_rng(SEED + 7)
    s_def = np.clip(rs.beta(4, 3, 60), 0, 1)
    s_ok = np.clip(rs.beta(2, 6, 940), 0, 1)
    line_s = {}
    for t in (0.3, 0.5, 0.7):
        mr = float((s_def < t).mean())
        fr = float((s_ok >= t).mean())
        line_s[f"{t:.1f}"] = {"miss_rate": round(mr, 3), "frr": round(fr, 3),
                              "cost_per_1000": round(1000 * (p * mr * cm + (1 - p) * fr * cf), 1),
                              "cost_at_sample_prevalence": round(1000 * (0.06 * mr * cm + 0.94 * fr * cf), 1)}
    key["slides_line_s"] = {"parts": 1000, "defects": 60, "table": line_s}
    # latency: edge box at the line against a cloud service
    rng = np.random.default_rng(SEED + 2)
    n = 2000
    edge = np.clip(rng.normal(48, 9, n), 22, None)
    cloud = np.exp(rng.normal(math.log(170), 0.28, n))
    spikes = rng.random(n) < 0.035
    cloud[spikes] += rng.uniform(350, 1400, spikes.sum())
    rows = [[i + 1, f"{edge[i]:.0f}", f"{cloud[i]:.0f}"] for i in range(n)]
    write_csv(FILES / "inspection" / "latency_log.csv", ["part_seq", "edge_ms", "cloud_ms"], rows)
    e = np.array([float(r[1]) for r in rows])
    cl = np.array([float(r[2]) for r in rows])
    budget = c["decision_budget"][0]
    lat = {"edge_median": float(np.median(e)), "edge_p99": float(np.percentile(e, 99, method="lower")),
           "cloud_median": float(np.median(cl)), "cloud_p99": float(np.percentile(cl, 99, method="lower")),
           "edge_over_budget": int((e > budget).sum()), "cloud_over_budget": int((cl > budget).sum()),
           "cloud_over_budget_share": round(float((cl > budget).mean()), 4),
           "cloud_unjudged_per_hour": round(float((cl > budget).mean()) * speed * 60, 0)}
    key["1.5"] = {"costs": res, "no_model_cost_per_1000": no_model, "cheapest": best, "cheapest_within_capacity": best_feasible,
                  "vendor_threshold": "0.5", "latency": lat}


# ---------------------------------------------------------------- engines

TRIGGERS = (30, 50, 70)
SENS = [2, 3, 4, 7, 8, 9, 11, 12, 13, 14, 15, 17, 20, 21]


def load_cmapss(path):
    data = np.loadtxt(path)
    eng = {}
    for row in data:
        eng.setdefault(int(row[0]), []).append(row)
    return {k: np.array(v) for k, v in eng.items()}


def rul_model(engines, fit_ids, cap=125, win=10):
    def feats(arr):
        x = arr[:, [4 + s for s in SENS]]
        out = np.empty_like(x)
        for i in range(len(x)):
            out[i] = x[max(0, i - win + 1):i + 1].mean(0)
        return out
    X, y = [], []
    for e in fit_ids:
        arr = engines[e]
        n = len(arr)
        X.append(feats(arr))
        y.append(np.minimum(n - np.arange(1, n + 1), cap))
    X, y = np.vstack(X), np.concatenate(y)
    mu, sd = X.mean(0), X.std(0) + 1e-9
    A = np.hstack([(X - mu) / sd, np.ones((len(X), 1))])
    w, *_ = np.linalg.lstsq(A, y, rcond=None)

    def predict(arr):
        f = (feats(arr) - mu) / sd
        return np.clip(np.hstack([f, np.ones((len(f), 1))]) @ w, 0, 150)
    return predict


def policies(engines, eval_ids, predict, c):
    lead, cf, cp, cw = c["lead_time"][0], c["failure_cost"][0], c["planned_cost"][0], c["wasted_cycle_cost"][0]
    sheet, traces = [], []
    for e in eval_ids:
        arr = engines[e]
        n = len(arr)
        fc = np.rint(predict(arr)).astype(int)
        firsts = []
        for k in TRIGGERS:
            hit = np.nonzero(fc <= k)[0]
            firsts.append(int(hit[0]) + 1 if len(hit) else "")
        sheet.append([e, n] + firsts)
        traces.append((e, n, fc))
    res = {}
    for T_ in (130, 160, 190):
        fail = sum(1 for r in sheet if r[1] <= T_)
        planned = len(sheet) - fail
        wasted = sum(r[1] - T_ for r in sheet if r[1] > T_)
        res[f"fixed_{T_}"] = {"failures": fail, "planned": planned, "wasted_cycles": wasted,
                              "cost": fail * cf + planned * cp + wasted * cw}
    for j, k in enumerate(TRIGGERS):
        fail, planned, wasted = 0, 0, 0
        for r in sheet:
            t = r[2 + j]
            if t == "" or r[1] < t + lead:
                fail += 1
            else:
                planned += 1
                wasted += r[1] - (t + lead)
        res[f"trigger_{k}"] = {"failures": fail, "planned": planned, "wasted_cycles": wasted,
                               "cost": fail * cf + planned * cp + wasted * cw}
    return sheet, traces, res


def forecast_bands(traces):
    bands = [(0, 15), (16, 30), (31, 60), (61, 125)]
    out = {}
    for lo, hi in bands:
        errs = []
        for e, n, fc in traces:
            true = n - np.arange(1, n + 1)
            m = (true >= lo) & (true <= hi)
            errs.extend((fc[m] - true[m]).tolist())
        errs = np.array(errs, dtype=float)
        out[f"{lo}-{hi}"] = {"n": int(len(errs)), "mean_error": round(float(errs.mean()), 1),
                             "mae": round(float(np.abs(errs).mean()), 1),
                             "share_over_by_15": round(float((errs > 15).mean()), 3)}
    return out


def build_engines(raw, key):
    c = T.ENGINE_COSTS
    out = FILES / "engines"
    rng = np.random.default_rng(SEED + 3)
    fd1 = load_cmapss(raw / "CMAPSSData" / "train_FD001.txt")
    ids = sorted(fd1)
    perm = [ids[i] for i in rng.permutation(len(ids))]
    fit_ids, eval_ids = sorted(perm[:60]), sorted(perm[60:])
    predict = rul_model(fd1, fit_ids)
    sheet, traces, res = policies(fd1, eval_ids, predict, c)
    # participants see engines renumbered M01..M40 (machines of the plant)
    names = {e: f"M{i:02d}" for i, e in enumerate(eval_ids, 1)}
    rows = []
    for e, n, fc in traces:
        for i in range(n):
            rows.append([names[e], i + 1, int(fc[i]), n - (i + 1)])
    write_csv(out / "forecasts.csv", ["machine", "cycle", "forecast_rul", "true_rul"], rows)
    write_csv(out / "policy_sheet.csv",
              ["machine", "failure_cycle"] + [f"first_cycle_forecast_le_{k}" for k in TRIGGERS],
              [[names[r[0]]] + r[1:] for r in sheet])
    write_csv(out / "costs.csv", ["item", "value", "unit"], [[k, v[0], v[1]] for k, v in c.items()])
    fails = [r[1] for r in sheet]
    key["1.6"] = {"machines": len(sheet), "rows": len(rows), "bands": forecast_bands(traces),
                  "failure_cycle_min": min(fails), "failure_cycle_max": max(fails),
                  "failure_cycle_median": float(np.median(fails))}
    best = min(res, key=lambda k: res[k]["cost"])
    key["1.7"] = {"policies": res, "cheapest": best}
    # half the failure cost (stretch)
    half = {}
    for k, v in res.items():
        half[k] = v["cost"] - v["failures"] * c["failure_cost"][0] // 2
    key["1.7"]["cheapest_if_failure_cost_halved"] = min(half, key=half.get)
    key["1.7"]["costs_if_failure_cost_halved"] = half

    # FD003: the parallel fleet on slides (never in the labs)
    fd3 = load_cmapss(raw / "CMAPSSData" / "train_FD003.txt")
    ids3 = sorted(fd3)
    perm3 = [ids3[i] for i in rng.permutation(len(ids3))]
    p3 = rul_model(fd3, sorted(perm3[:60]))
    sheet3, traces3, res3 = policies(fd3, sorted(perm3[60:]), p3, c)
    key["slides_fd003"] = {"bands": forecast_bands(traces3), "policies": res3,
                           "cheapest": min(res3, key=lambda k: res3[k]["cost"])}


# ---------------------------------------------------------------- energy

def build_energy(key):
    rng = np.random.default_rng(SEED + 4)
    rows = []
    for d in range(1, 121):
        temp = 42.0 - 9.0 * (d - 1) / 119 + rng.normal(0, 1.0)
        tonnes = rng.normal(54, 4) * (0.93 if d > 90 else 1.0)
        pilot = d > 90
        ai_on = pilot and d % 2 == 0
        base = 8200 + 610.0 * tonnes
        kwh = base * (1 + 0.012 * (temp - 35))
        if d >= 88:
            kwh *= 0.93  # leaks repaired on day 88
        if ai_on:
            kwh *= 0.955
        kwh *= 1 + rng.normal(0, 0.012)
        rows.append([d, f"{temp:.1f}", f"{tonnes:.1f}", "yes" if pilot else "no",
                     "on" if ai_on else "off", f"{kwh:.0f}"])
    write_csv(FILES / "energy" / "compressed_air_daily.csv",
              ["day", "ambient_c", "tonnes", "pilot_period", "ai_setpoints", "kwh"], rows)
    write_csv(FILES / "energy" / "maintenance_log.csv", ["day", "work"], T.ENERGY_MAINT)
    kwh = np.array([float(r[5]) for r in rows])
    t = np.array([float(r[2]) for r in rows])
    pil = np.array([r[3] == "yes" for r in rows])
    on = np.array([r[4] == "on" for r in rows])
    claim = 1 - kwh[pil].mean() / kwh[~pil].mean()
    per_t = kwh / t
    per_t_claim = 1 - per_t[pil].mean() / per_t[~pil].mean()
    fair = 1 - per_t[pil & on].mean() / per_t[pil & ~on].mean()
    tariff = T.ENERGY_FACTS["tariff"]
    annual_kwh = kwh[pil & ~on].mean() * 330
    key["1.8"] = {"vendor_style_saving": round(float(claim), 4), "per_tonne_pilot_vs_baseline": round(float(per_t_claim), 4),
                  "fair_on_vs_off_per_tonne": round(float(fair), 4),
                  "days_on": int((pil & on).sum()), "days_off": int((pil & ~on).sum()),
                  "kwh_per_tonne_on": round(float(per_t[pil & on].mean()), 2),
                  "kwh_per_tonne_off": round(float(per_t[pil & ~on].mean()), 2),
                  "kwh_per_tonne_baseline": round(float(per_t[~pil].mean()), 2),
                  "annual_value_claimed_sar": round(float(claim * kwh[~pil].mean() * 330 * tariff), -3),
                  "annual_value_fair_sar": round(float(fair * annual_kwh * tariff), -3)}


# ---------------------------------------------------------------- quality log

def build_quality(key):
    rng = np.random.default_rng(SEED + 5)
    rows = []
    insp = {"A": ["I01", "I02", "I03"], "B": ["I04", "I05", "I06"], "C": ["I07", "I08", "I09"]}
    true_p = {"scratch": 0.0105, "bent": 0.0062, "color": 0.0042, "flip": 0.003}
    n = 20000
    for i in range(n):
        day = 1 + i * 30 // n
        shift = "ABC"[(i * 90 // n) % 3]
        line = "N1" if rng.random() < 0.5 else "N2"
        if line == "N1":
            variant = "M8" if rng.random() < 0.5 else "M10"
        else:
            variant = ("M12" if rng.random() < 0.6 else "M10") if day >= 19 else "M10"
        u = rng.random()
        acc, true_cls = 0.0, ""
        for c, p in true_p.items():
            acc += p * (1.35 if variant == "M12" and c == "bent" else 1.0)
            if u < acc:
                true_cls = c
                break
        if not true_cls and rng.random() < 0.00025:
            true_cls = "thread"
        # first inspection
        if true_cls:
            p_miss = {"scratch": 0.12, "bent": 0.08, "color": 0.04, "flip": 0.02, "thread": 0.3}[true_cls]
            if true_cls == "scratch" and shift == "C":
                p_miss = 0.55
            called = "ok" if rng.random() < p_miss else "defect"
        else:
            called = "defect" if rng.random() < 0.004 else "ok"
        rec_cls = ""
        if called == "defect":
            rec_cls = true_cls or rng.choice(["scratch", "bent"])
            if line == "N2" and rec_cls == "color":
                rec_cls = "other"
        # sensors
        cam = 128 + rng.normal(0, 3.0)
        if line == "N1" and 10 <= day <= 22:
            cam -= 1.25 * (day - 9)
        temp = 46 + rng.normal(0, 1.4) + (4.2 if line == "N2" and day >= 15 else 0)
        bore = {"M8": 6.647, "M10": 8.376, "M12": 10.106}[variant] + rng.normal(0, 0.012)
        # re-inspection: every reject and three accepts in ten
        re = called == "defect" or rng.random() < 0.30
        re_res, re_cls = "", ""
        if re:
            re_res = "defect" if true_cls else "ok"
            re_cls = true_cls
            if line == "N2" and re_cls == "color":
                re_cls = "other"
        rows.append([f"P{i + 1:05d}", day, shift, line, variant, rng.choice(insp[shift]), called, rec_cls,
                     f"{cam:.1f}", f"{temp:.1f}", f"{bore:.3f}", "yes" if re else "no", re_res, re_cls])
    head = ["part_id", "day", "shift", "line", "variant", "inspector", "first_result", "first_class",
            "cam_brightness", "spindle_temp_c", "bore_mm", "reinspected", "reinspect_result", "reinspect_class"]
    write_csv(FILES / "quality" / "quality_log.csv", head, rows)

    # the key, computed from the rows as a spreadsheet would
    cls_count = {}
    for r in rows:
        if r[6] == "defect":
            cls_count.setdefault(r[3], {}).setdefault(r[7], 0)
            cls_count[r[3]][r[7]] += 1
    called = sum(1 for r in rows if r[6] == "defect")
    reins = [r for r in rows if r[11] == "yes"]
    rej = [r for r in reins if r[6] == "defect"]
    confirmed = sum(1 for r in rej if r[12] == "defect")
    acc_s = [r for r in reins if r[6] == "ok"]
    escapes = [r for r in acc_s if r[12] == "defect"]
    esc_by = {}
    for r in escapes:
        k = f"{r[13]}|{r[2]}"
        esc_by[k] = esc_by.get(k, 0) + 1
    acc_by_shift = {s: sum(1 for r in acc_s if r[2] == s) for s in "ABC"}
    def daily(line, col):
        out = {}
        for d in range(1, 31):
            v = [float(r[col]) for r in rows if r[3] == line and r[1] == d]
            out[d] = round(sum(v) / len(v), 1)
        return out
    cam_n1 = daily("N1", 8)
    temp_n2 = daily("N2", 9)
    m12 = [r for r in rows if r[4] == "M12"]
    key["2.1"] = {"parts": n, "called_defect": called, "called_rate": round(called / n, 4),
                  "by_line_class": cls_count,
                  "manual_classes": [c for c, _ in T.QUALITY_CLASSES],
                  "missing_everywhere": ["crack"], "rare": {"thread": sum(v.get("thread", 0) for v in cls_count.values())},
                  "color_on_N2": cls_count.get("N2", {}).get("color", 0), "other_on_N2": cls_count.get("N2", {}).get("other", 0),
                  "M12_first_day": min(r[1] for r in m12), "M12_parts": len(m12)}
    key["2.2"] = {"reinspected": len(reins), "rejects_reinspected": len(rej), "rejects_confirmed": confirmed,
                  "accepts_sampled": len(acc_s), "escapes": len(escapes), "escapes_by_class_shift": esc_by,
                  "accepts_sampled_by_shift": acc_by_shift}
    key["2.3"] = {"cam_N1_daily": cam_n1, "temp_N2_daily": temp_n2,
                  "cam_N1_first_day_below_120": min(d for d, v in cam_n1.items() if v < 120),
                  "cam_N1_min": min(cam_n1.values()), "temp_N2_step_day": 15}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", type=pathlib.Path)
    ap.add_argument("--only", choices=["inspection"])
    a = ap.parse_args()
    if a.only == "inspection":
        key = json.loads((SOL / "key.json").read_text(encoding="utf-8"))
        build_inspection(key)
        build_costing(key)
        T.write_texts(FILES, key, write_text, write_csv)
        (SOL / "key.json").write_text(json.dumps(key, ensure_ascii=False, indent=1) + "\n",
                                      encoding="utf-8", newline="\n")
        print("redrew", FILES / "inspection", "and updated", SOL / "key.json")
        return
    if a.raw is None:
        ap.error("--raw is required unless --only inspection")
    key = {}
    for sub in ["energy", "quality", "engines", "start", "deployments", "robot", "map"]:
        d = FILES / sub
        if d.exists():
            shutil.rmtree(d)
    build_inspection(key)
    build_costing(key)
    build_engines(a.raw, key)
    build_energy(key)
    build_quality(key)
    T.write_texts(FILES, key, write_text, write_csv)
    SOL.mkdir(exist_ok=True)
    (SOL / "key.json").write_text(json.dumps(key, ensure_ascii=False, indent=1) + "\n",
                                  encoding="utf-8", newline="\n")
    print("wrote", FILES, "and", SOL / "key.json")


if __name__ == "__main__":
    main()
