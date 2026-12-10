# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Recompute every lab of USE-SEC-209 from the participants' files and compare with key.json.

    uv run labs/solutions/check.py            # every lab
    uv run labs/solutions/check.py 1.4 2.3    # some

Standard library only. Reads labs/files/ the way each lab page tells a participant to work,
prints what it computed and PASS, or the first difference. Writes nothing and calls no model.
"""
import csv
import json
import pathlib
import statistics
import sys

LABS = pathlib.Path(__file__).resolve().parent.parent
F = LABS / "files"
KEY = json.loads((LABS / "solutions" / "key.json").read_text(encoding="utf-8"))
CLASSES = ["bent", "color", "flip", "scratch"]


def rows(path):
    with open(F / path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def text(path):
    return (F / path).read_text(encoding="utf-8")


def eq(name, got, want):
    if got != want:
        raise AssertionError(f"{name}: computed {got!r}, key {want!r}")


def lab_1_1():
    k = KEY["1.1"]
    eq("columns", [c for c in rows("deployments/owners_table.csv")[0]], k["head"])
    d = text("deployments/deployments.txt")
    for r in k["rows"]:
        assert r[0] in d, r[0]
    for frag in ["مشرف الخط", "مفتاح", "زر الطوارئ", "تاريخ أعطال", "نهاية كل يوم", "فورًا"]:
        assert frag in d, frag
    print("  four deployments, eight columns; each key cell rests on a sentence of deployments.txt")


def ref():
    return {r["image_id"]: r for r in rows("start/reference_labels.csv")}


def lab_1_2():
    R = ref()
    n = sum(1 for i in range(1, 121) if R[f"N{i:03d}"]["label"] == "defect")
    by = {c: sum(1 for i in range(1, 121) if R[f"N{i:03d}"]["defect_type"] == c) for c in CLASSES}
    eq("defects in N001-N120", n, KEY["1.2"]["defects_1_120"])
    eq("by class", by, KEY["1.2"]["by_class_1_120"])
    guide = sorted(p.name for p in (F / "inspection" / "guide").glob("*.jpg"))
    eq("guide images", len(guide), 8)
    eq("pack images", len(list((F / "inspection" / "images").glob("N*.jpg"))), 200)
    print(f"  N001-N120: {n} defects {by}; guide images are not in the pack")


def lab_1_3():
    A = rows("inspection/inspector_a_labels.csv")
    B = rows("inspection/inspector_b_labels.csv")
    R = ref()
    same = sum(1 for a, b in zip(A, B) if a["label"] == b["label"])
    either = sum(1 for a, b in zip(A, B) if "defect" in (a["label"], b["label"]))
    both = sum(1 for a, b in zip(A, B) if a["label"] == b["label"] == "defect")
    dis = {}
    for a, b in zip(A, B):
        if a["label"] != b["label"]:
            c = a["defect_type"] or b["defect_type"]
            dis[c] = dis.get(c, 0) + 1
    k = KEY["1.3"]
    eq("A and B agree", same, k["a_b_same"])
    eq("either says defect", either, k["either_defect"])
    eq("both say defect", both, k["both_defect"])
    eq("disagreements by class", dis, k["disagreements_by_class"])
    bmiss = sum(1 for b in B if R[b["image_id"]]["label"] == "defect" and b["label"] == "ok")
    eq("B misses", bmiss, k["b_vs_reference"]["missed"])
    print(f"  A and B agree on {same}/200 ({same / 2:.1f}%), but on defects {both}/{either} ({both / either:.1%}); "
          f"disagreements {dis}")


def table_1_4():
    R = ref()
    S = {r["image_id"]: float(r["basar_score"]) for r in rows("inspection/model_scores.csv")}
    n_def = sum(1 for r in R.values() if r["label"] == "defect")
    out = {}
    for t in ["0.1", "0.2", "0.3", "0.4", "0.5", "0.6", "0.7"]:
        th = float(t)
        miss = sum(1 for i, r in R.items() if r["label"] == "defect" and S[i] < th)
        fr = sum(1 for i, r in R.items() if r["label"] == "ok" and S[i] >= th)
        per = {c: sum(1 for i, r in R.items() if r["defect_type"] == c and S[i] < th) for c in CLASSES}
        out[t] = {"missed": miss, "false_rejects": fr, "miss_rate": round(miss / n_def, 4),
                  "frr": round(fr / (200 - n_def), 4), "missed_by_class": per}
    return n_def, out


def lab_1_4():
    n_def, out = table_1_4()
    eq("defects", n_def, KEY["1.4"]["defects"])
    eq("table", out, KEY["1.4"]["table"])
    for t in ["0.3", "0.5", "0.7"]:
        v = out[t]
        print(f"  t={t}: missed {v['missed']}/{n_def} ({v['miss_rate']:.1%}), false rejects "
              f"{v['false_rejects']}/{200 - n_def} ({v['frr']:.1%}), misses by class {v['missed_by_class']}")


def lab_1_5():
    cs = {r["item"]: float(r["value"]) for r in rows("inspection/cost_sheet.csv")}
    p, cm, cf = cs["line_defect_rate"], cs["cost_per_escaped_defect"], cs["cost_per_false_reject"]
    speed, cap, budget = cs["line_speed"], cs["reinspection_capacity"], cs["decision_budget"]
    res = {}
    for r in rows("start/rates_by_threshold.csv"):
        mr, fr = float(r["miss_rate"]), float(r["false_reject_rate"])
        res[r["threshold"]] = {"cost_per_1000": round(1000 * (p * mr * cm + (1 - p) * fr * cf), 1),
                               "flagged_per_min": round(speed * ((1 - p) * fr + p * (1 - mr)), 1)}
    k = KEY["1.5"]
    for t, v in res.items():
        eq(f"cost at {t}", v["cost_per_1000"], k["costs"][t]["cost_per_1000"])
        eq(f"flagged at {t}", v["flagged_per_min"], k["costs"][t]["flagged_per_min"])
    best = min(res, key=lambda t: res[t]["cost_per_1000"])
    feas = min((t for t in res if res[t]["flagged_per_min"] <= cap), key=lambda t: res[t]["cost_per_1000"])
    eq("cheapest", best, k["cheapest"])
    eq("cheapest within capacity", feas, k["cheapest_within_capacity"])
    eq("no camera", round(1000 * p * cm, 1), k["no_model_cost_per_1000"])
    lat = rows("inspection/latency_log.csv")
    over = sum(1 for r in lat if float(r["cloud_ms"]) > budget)
    eq("cloud over budget", over, k["latency"]["cloud_over_budget"])
    eq("edge over budget", sum(1 for r in lat if float(r["edge_ms"]) > budget), 0)
    for t in ["0.2", "0.5", "0.6"]:
        print(f"  t={t}: {res[t]['cost_per_1000']} SAR per 1000, {res[t]['flagged_per_min']} parts/min to re-inspect")
    print(f"  no camera {1000 * p * cm:.0f}; cheapest {best}; cheapest within {cap:.0f}/min: {feas}; "
          f"cloud over {budget:.0f} ms: {over}/2000 ({over / 2000:.2%}), edge 0")


def lab_1_6():
    fc = rows("engines/forecasts.csv")
    out = {}
    for lo, hi in [(0, 15), (16, 30), (31, 60), (61, 125)]:
        e = [int(r["forecast_rul"]) - int(r["true_rul"]) for r in fc if lo <= int(r["true_rul"]) <= hi]
        out[f"{lo}-{hi}"] = {"n": len(e), "mean_error": round(sum(e) / len(e), 1),
                             "mae": round(sum(abs(x) for x in e) / len(e), 1),
                             "share_over_by_15": round(sum(1 for x in e if x > 15) / len(e), 3)}
    eq("bands", out, KEY["1.6"]["bands"])
    for b, v in out.items():
        print(f"  true RUL {b}: mean error {v['mean_error']:+}, MAE {v['mae']}, over by >15: {v['share_over_by_15']:.0%}")


def lab_1_7():
    c = {r["item"]: float(r["value"]) for r in rows("engines/costs.csv")}
    L, cf, cp, cw = int(c["lead_time"]), c["failure_cost"], c["planned_cost"], c["wasted_cycle_cost"]
    sh = rows("engines/policy_sheet.csv")
    res = {}
    for T in (130, 160, 190):
        fail = sum(1 for r in sh if int(r["failure_cycle"]) <= T)
        wasted = sum(int(r["failure_cycle"]) - T for r in sh if int(r["failure_cycle"]) > T)
        res[f"fixed_{T}"] = (fail, len(sh) - fail, wasted)
    for k in (30, 50, 70):
        fail = planned = wasted = 0
        for r in sh:
            t = r[f"first_cycle_forecast_le_{k}"]
            f = int(r["failure_cycle"])
            if t == "" or f < int(t) + L:
                fail += 1
            else:
                planned += 1
                wasted += f - (int(t) + L)
        res[f"trigger_{k}"] = (fail, planned, int(wasted))
    for name, (f, p, w) in res.items():
        cost = int(f * cf + p * cp + w * cw)
        want = KEY["1.7"]["policies"][name]
        eq(name, {"failures": f, "planned": p, "wasted_cycles": w, "cost": cost}, want)
        print(f"  {name}: failures {f}, planned {p}, unused cycles {w}, cost {cost:,} SAR")
    best = min(res, key=lambda n: KEY["1.7"]["policies"][n]["cost"])
    eq("cheapest", best, KEY["1.7"]["cheapest"])


def lab_1_8():
    d = rows("energy/compressed_air_daily.csv")
    kwh = [float(r["kwh"]) for r in d]
    pt = [float(r["kwh"]) / float(r["tonnes"]) for r in d]
    pil = [r["pilot_period"] == "yes" for r in d]
    on = [r["ai_setpoints"] == "on" for r in d]
    m = statistics.fmean
    claim = 1 - m([k for k, p in zip(kwh, pil) if p]) / m([k for k, p in zip(kwh, pil) if not p])
    fair = 1 - m([x for x, p, o in zip(pt, pil, on) if p and o]) / m([x for x, p, o in zip(pt, pil, on) if p and not o])
    k = KEY["1.8"]
    eq("vendor-style saving", round(claim, 4), k["vendor_style_saving"])
    eq("fair saving", round(fair, 4), k["fair_on_vs_off_per_tonne"])
    assert any(r["day"] == "88" for r in rows("energy/maintenance_log.csv"))
    print(f"  vendor's way {claim:.1%}; per tonne, AI days against off days in the pilot {fair:.1%}; "
          f"leaks repaired on day 88; value about {k['annual_value_fair_sar']:,.0f} SAR a year, not {k['annual_value_claimed_sar']:,.0f}")


def qlog():
    return rows("quality/quality_log.csv")


def lab_2_1(q=None):
    q = q or qlog()
    by = {}
    for r in q:
        if r["first_result"] == "defect":
            by.setdefault(r["line"], {}).setdefault(r["first_class"], 0)
            by[r["line"]][r["first_class"]] += 1
    k = KEY["2.1"]
    eq("by line and class", by, k["by_line_class"])
    manual = [l.split()[0] for l in text("quality/quality_manual.txt").splitlines() if l[:1].isalpha() and l.split()[0].isascii() and len(l.split()) > 1 and l.split()[0] in ("bent", "color", "flip", "scratch", "crack", "thread")]
    eq("manual classes", manual, k["manual_classes"])
    seen = {c for v in by.values() for c in v}
    eq("missing everywhere", [c for c in manual if c not in seen], k["missing_everywhere"])
    n = sum(sum(v.values()) for v in by.values())
    print(f"  {n} rejects of {len(q)} ({n / len(q):.2%}); by line {by}; crack never recorded; "
          f"thread {k['rare']['thread']}; N2 has 'other' {k['other_on_N2']} and no 'color'")


def lab_2_2(q=None):
    q = q or qlog()
    re = [r for r in q if r["reinspected"] == "yes"]
    rej = [r for r in re if r["first_result"] == "defect"]
    conf = sum(1 for r in rej if r["reinspect_result"] == "defect")
    acc = [r for r in re if r["first_result"] == "ok"]
    esc = {}
    for r in acc:
        if r["reinspect_result"] == "defect":
            kk = f"{r['reinspect_class']}|{r['shift']}"
            esc[kk] = esc.get(kk, 0) + 1
    k = KEY["2.2"]
    eq("rejects confirmed", conf, k["rejects_confirmed"])
    eq("escapes by class and shift", esc, k["escapes_by_class_shift"])
    by_shift = {s: sum(v for kk, v in esc.items() if kk.endswith(s)) for s in "ABC"}
    print(f"  rejects confirmed {conf}/{len(rej)} ({conf / len(rej):.1%}); escapes in {len(acc)} sampled accepts: "
          f"{sum(esc.values())}, by shift {by_shift}, scratch on C: {esc.get('scratch|C', 0)}")


def lab_2_3(q=None):
    q = q or qlog()
    def daily(line, col):
        out = {}
        for d in range(1, 31):
            v = [float(r[col]) for r in q if r["line"] == line and int(r["day"]) == d]
            out[str(d)] = round(sum(v) / len(v), 1)
        return out
    cam, tmp = daily("N1", "cam_brightness"), daily("N2", "spindle_temp_c")
    k = KEY["2.3"]
    eq("camera N1", cam, k["cam_N1_daily"])
    eq("spindle N2", tmp, k["temp_N2_daily"])
    first = min(int(d) for d, v in cam.items() if v < 120)
    eq("first day below 120", first, k["cam_N1_first_day_below_120"])
    m12 = min(int(r["day"]) for r in q if r["variant"] == "M12")
    eq("M12 first day", m12, KEY["2.1"]["M12_first_day"])
    print(f"  N1 camera: {cam['9']} on day 9, {cam['22']} on day 22, {cam['23']} on day 23; below 120 from day {first}. "
          f"N2 spindle: {tmp['14']} on day 14, {tmp['15']} on day 15. M12 from day {m12}")


def lab_2_4():
    q = qlog()
    f = {r["id"]: r["finding"] for r in rows("start/audit_findings.csv")}
    eq("findings", sorted(f), KEY["2.4"]["findings"])
    k1, k2 = KEY["2.1"], KEY["2.2"]
    assert str(k1["rare"]["thread"]) in f["F2"]
    assert str(k1["other_on_N2"]) in f["F3"]
    assert f"{k2['escapes_by_class_shift']['scratch|C']} من {k2['escapes']}" in f["F4"]
    assert f"{k2['rejects_confirmed']} من {k2['rejects_reinspected']}" in f["F5"]
    assert f"{k1['M12_parts']:,}" in f["F8"]
    assert "inspector" in q[0]
    print("  the eight findings of the start file match the log; the log names inspectors by code (personal data)")


def lab_2_5():
    k = KEY["2.5"]
    cr = text("robot/change_request_CR-27-014.txt")
    for r in k["rows"]:
        assert r[0] in cr, r[0]
    eq("sheet rows", [r["change"] for r in rows("robot/review_sheet.csv")], [r[0] for r in k["rows"]])
    print(f"  reassessment: {k['reassess']}; OT security review: {k['ot_review']}; neither: C5")


def lab_2_6():
    k = KEY["2.6"]
    eq("roles", [r["role"] for r in rows("robot/stop_authority_sheet.csv")], [r[0] for r in k["rows"]])
    for i in ("I1", "I2", "I3"):
        assert i in text("robot/injects.txt"), i
    may_stop = [r[0] for r in k["rows"] if r[1] == "yes"]
    restart = [r[0] for r in k["rows"] if r[2] == "yes"]
    print(f"  may stop: {len(may_stop)} of {len(k['rows'])} roles; may restart after a safety stop: {restart}")


def lab_2_7():
    sc = rows("start/map_scored.csv")
    k = KEY["2.7"]
    on = []
    for r in sc:
        if r["flag"] == "off_map":
            continue
        v, rd, s, e = (int(r[c]) for c in ("value", "readiness", "safety_impact", "effort"))
        eq(f"{r['id']} scores", [v, rd, s, e], k["scores"][r["id"]])
        eq(f"{r['id']} priority", int(r["priority"]), v + rd - e)
        eq(f"{r['id']} gate", r["flag"] == "gate", s >= 4)
        on.append((-(v + rd - e), -v, r["id"]))
    eq("ranking", [x[2] for x in sorted(on)], k["ranking"])
    uc = {r["id"]: r for r in rows("map/use_cases.csv")}
    c15 = KEY["1.5"]
    save = round(c15["no_model_cost_per_1000"] - c15["costs"][c15["cheapest_within_capacity"]]["cost_per_1000"], 1)
    assert f"{save} ريال" in uc["U01"]["value_fact"], save
    p = KEY["1.7"]["policies"]
    gain = min(v["cost"] for n, v in p.items() if n.startswith("fixed")) - min(v["cost"] for n, v in p.items() if n.startswith("trigger"))
    assert f"{gain:,}" in uc["U02"]["value_fact"], gain
    assert f"{KEY['1.8']['annual_value_fair_sar']:,.0f}" in uc["U03"]["value_fact"]
    print(f"  ranking {k['ranking']}; safety gate {k['gated']}; off the map {k['off_map']}; "
          f"U01, U02, U03 values agree with labs 1.5, 1.7, 1.8")


def lab_2_8():
    lab_2_7()
    t = text("map/map_template.txt")
    for part in ("1.", "2.", "3.", "4.", "5.", "6."):
        assert part in t
    print("  the one-page template has its six parts; the first pilot by the key is", KEY["2.7"]["ranking"][0])


LABS_ALL = {"1.1": lab_1_1, "1.2": lab_1_2, "1.3": lab_1_3, "1.4": lab_1_4, "1.5": lab_1_5, "1.6": lab_1_6,
            "1.7": lab_1_7, "1.8": lab_1_8, "2.1": lab_2_1, "2.2": lab_2_2, "2.3": lab_2_3, "2.4": lab_2_4,
            "2.5": lab_2_5, "2.6": lab_2_6, "2.7": lab_2_7, "2.8": lab_2_8}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    want = sys.argv[1:] or list(LABS_ALL)
    bad = 0
    for lab in want:
        print(f"Lab {lab}")
        try:
            LABS_ALL[lab]()
            print("  PASS")
        except AssertionError as e:
            bad += 1
            print(f"  FAIL {e}")
    print(f"{len(want) - bad} of {len(want)} labs PASS")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
