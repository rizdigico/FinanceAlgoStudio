"""H7: the 'full model' as specified, then the 16-way ablation of its four ingredients.
Full model (f2_full defaults): 4h trend bias aligned, a sweep of the prior-day or Asian-range extreme, within 24
five-minute bars a displacement bar that leaves a 5m fair value gap, entry on the first retest of the gap (limit at the
near edge) while in the London or New York-morning killzone, stop beyond the sweep extreme, 2R target.
Ingredients: bias, sweep, disp (displacement creates the gap), kz (killzone at entry)."""
import itertools
import sys
sys.path.insert(0, "missions/g1-xauusd/F2-structure")
from runner import scan

def cfg(bias, sweep, disp, kz, **extra):
    return {"bias": "4h" if bias else None, "sweep_ref": "any" if sweep else None,
            "need_disp": bool(disp), "sig_session": "both" if kz else None, **extra}

combos = list(itertools.product([1, 0], repeat=4))  # bias, sweep, disp, kz ; (1,1,1,1) is the full model
scan("H7", "f2_full", "5m", [cfg(*c) for c in combos], "ablation, retest (limit at edge), gap 5m")
scan("H7", "f2_full", "5m", [cfg(*c, mode="touch") for c in combos], "ablation, touch (market after first touch), gap 5m")
# the full model with a 15m gap and each single removal
for mode_kw, tag in (({}, "retest"), ({"mode": "touch"}, "touch")):
    cs = [cfg(1, 1, 1, 1, gap_tf="15m", **mode_kw)]
    for i in range(4):
        c = [1, 1, 1, 1]; c[i] = 0
        cs.append(cfg(*c, gap_tf="15m", **mode_kw))
    scan("H7", "f2_full", "5m", cs, f"15m gap, full and single removals, {tag}")
# variants of the full model (retest)
scan("H7", "f2_full", "5m", [{"stop_at": "gap"}, {"sweep_ref": "pdhl"}, {"sweep_ref": "asia"}, {"entry": "mid"},
                             {"target_r": 1.0}, {"target_r": 3.0}], "full model variants")
