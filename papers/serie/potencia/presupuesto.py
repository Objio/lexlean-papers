"""P5 development diagnostic. Fixed reading budget and simulation of shared errors."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
from statistics import NormalDist
import sys

from . import calibrar

np = calibrar.np
ROOT = Path(__file__).resolve().parent
PLAN_SHA = "8bd04987ebeab2f04d06ede19d5678c56456704cec56a1810ed9f794f70a371d"
CALIBRATOR_SHA = "b85ec8d70c35ec13b9aacc9dd17c057c3408b5bec907b93606a7f1f89b096dd7"
TRAINING_SHA = "f353c08b48ed42709c5f97db173bff43ab4ed81dbb94984e274cc97e8f10412d"
MAPPING_PAIRS = (("completo", "placebo_grupo"),
                 ("compartido_nominal", "compartido_grupo"),
                 ("relectura_nominal", "relectura_identidad"))
Z90 = NormalDist().inv_cdf(.95)
Z95 = NormalDist().inv_cdf(.975)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate(plan):
    path = ROOT / "plan_presupuesto.json"
    # Newline conversion on a checkout must not modify the protocol.
    normalized = path.read_text(encoding="utf-8").encode("utf-8")
    if hashlib.sha256(normalized).hexdigest() != PLAN_SHA or plan != json.loads(normalized):
        raise ValueError("protocol differs from the frozen JSON")
    if (plan["budget"] != 960 or len(plan["analyses"]) * len(plan["scenarios"]) * 2 != plan["boundary_cells"]
            or plan["critical"] != 1.9547584218976588 or plan["replicates"] != 20_000
            or plan["human_subjects"] is not False):
        raise ValueError("inconsistent limits")


def assignment(families, readers):
    """Each block is a cyclic partition of the panel. Each family has two questions."""
    if (type(families) is not int or type(readers) is not int or
            families not in (40, 80) or readers not in (12, 24)):
        raise ValueError("unplanned assignment")
    width = 480 // families
    groups = readers // width
    if groups == 1:
        return [tuple(range(width)) for _ in range(families)]
    return [tuple((5 * (f // groups) + width * (f % groups) + j) % readers
                  for j in range(width)) for f in range(families)]


def scales(plan, scenario, share):
    fr, rr = plan["family_variance"], scenario["var_reader"]
    if not (0 <= share <= 1 and 0 <= fr <= 1 and 0 <= rr <= 1-fr):
        raise ValueError("invalid variance")
    return (math.sqrt(fr), math.sqrt(rr * (1 - share)),
            math.sqrt(rr * share), math.sqrt(1 - fr - rr))


def by_group(x):
    n,f,q,r = x.shape
    if (f,q,r) != (40,2,12):
        raise ValueError("pair grouping only applies to the complete 12-column panel")
    return x.reshape(n,40,2,6,2).transpose(0,1,2,4,3).reshape(n,40,4,6)


def draw(plan, scenario, p, size, rng):
    """Use common random numbers across the planned layouts in a block."""
    threshold = NormalDist().inv_cdf(p)
    family = rng.standard_normal((size,80))
    reader = rng.standard_normal((size,24))
    engine = rng.standard_normal((size,6))
    residuals = rng.standard_normal((size,960))
    selection = rng.random((size,960))
    results = {}
    for layout in plan["layouts"]:
        f, r, name = layout["families"], layout["readers"], layout["id"]
        k = 480 // f
        # The complete layout retains natural reader order for the shared-engine arms.
        idx = np.asarray(assignment(f,r))
        effect = family[:,:f,None,None]
        chance = np.where(effect < 0., scenario["loss_lower"], scenario["loss_upper"])
        mask = selection.reshape(size,f,2,k) >= chance
        sf,sr,_,se = scales(plan,scenario,0.)
        additive = sf*effect + se*residuals.reshape(size,f,2,k)
        latent = additive + sr*reader[:,idx][:,:,None,:]
        observed = (latent < threshold) & mask
        if k == r:
            results[name]=(mask,observed)
            for share, alias in ((.5,"compartido_nominal"), (1.,"relectura_nominal")):
                _,s_reader,s_engine,_ = scales(plan, scenario, share)
                local = s_reader*reader[:,:12] + s_engine*np.repeat(engine,2,axis=1)
                y = (additive + local[:,None,None,:] < threshold) & mask
                results[alias]=(mask,y)
        else:
            dense = np.zeros((size,f,2,r),dtype=bool)
            values = np.zeros_like(dense)
            np.put_along_axis(dense,idx[None,:,None,:],mask,axis=3)
            np.put_along_axis(values,idx[None,:,None,:],observed,axis=3)
            results[name]=(dense,values)
    for main, grouped in MAPPING_PAIRS:
        results[grouped] = tuple(by_group(x) for x in results[main])
    return results


def decisions(mean, se, valid, plan):
    def equivalent(multiplier):
        return (valid & (mean - multiplier*se > .40) & (mean + multiplier*se < .60))
    return {"calibrated": equivalent(plan["critical"]), "normal": equivalent(Z90)}


def report_counts(n, valid, calibrated, normal, cov90, cov95, cov_fixed, p, plan):
    if (not 0 <= valid <= n or n == 0 or p not in plan["probabilities"]
            or not all(0 <= k <= valid for k in (calibrated, normal, cov90, cov95, cov_fixed))):
        raise ValueError("invalid denominator")
    failures = calibrated + n - valid if p != .5 else None
    alpha = plan["alpha_family"] / plan["boundary_cells"]
    return {"planned": n, "valid": valid, "inconclusive": n-valid, "calibrated": calibrated,
            "normal": normal, "calibrated_rate": calibrated/n, "normal_rate": normal/n,
            "mcse": math.sqrt(calibrated/n * (1-calibrated/n) / n),
            "boundary_failures": failures,
            "upper": calibrar.limite_superior_binomial(failures,n,alpha) if failures is not None else None,
            "contains_z90_valid": cov90, "contains_z95_valid": cov95,
            "contains_fixed_valid": cov_fixed}


def _cell(plan, scenario, p, n, seed):
    rng = np.random.Generator(np.random.PCG64(seed))
    cache = {key: [] for key in plan["analyses"]}
    for start in range(0,n,plan["batch"]):
        data = draw(plan,scenario,p,min(n-start,plan["batch"]),rng)
        for key,(mask,y) in data.items():
            with np.errstate(divide="ignore", invalid="ignore"):
                mean,se,valid = calibrar.estimar_matrices(mask,y)
            cache[key].append((mean,se,valid,mask.sum(axis=(1,2,3))))
    cells, contrasts = [], []
    reference = None
    for name in plan["analyses"]:
        mean, se, valid, retained = (np.concatenate(series) for series in zip(*cache[name]))
        outcome = decisions(mean,se,valid,plan)
        selected = outcome["calibrated"]
        counts = [int((valid & (np.abs(mean-p) <= z*se)).sum()) for z in (Z90,Z95,plan["critical"])]
        item = report_counts(n,int(valid.sum()),int(selected.sum()),int(outcome["normal"].sum()),
                             *counts,p,plan)
        item.update(scenario=scenario["id"],p=p,analysis=name,mean_n=float(retained.mean()),
                    mean_valid=float(mean[valid].mean()) if valid.any() else None,
                    sd_valid=float(mean[valid].std(ddof=1)) if valid.sum()>1 else None,
                    mean_se_valid=float(se[valid].mean()) if valid.any() else None)
        cells.append(item)
        if name == "completo":
            reference = selected
        else:
            diff = selected.astype(int) - reference.astype(int)
            contrasts.append({"scenario":scenario["id"],"p":p,"analysis":name,
                              "only_analysis": int((diff==1).sum()), "only_reference": int((diff==-1).sum()),
                              "difference":float(diff.mean()),"paired_mcse":float(diff.std(ddof=1)/math.sqrt(n))})
    return cells, contrasts


def run(plan, *, smoke):
    validate(plan)
    if np is None:
        raise RuntimeError("NumPy is required to simulate")
    if type(smoke) is not bool:
        raise ValueError("smoke must be explicit")
    if not smoke:
        if (digest(ROOT / "calibrar.py") != CALIBRATOR_SHA or
                digest(ROOT / "training_p5.json") != TRAINING_SHA):
            raise ValueError("source or frozen training changed, check LF checkout")
        if np.__version__ != "2.2.6" or sys.version_info[:3] != (3,13,11):
            raise ValueError("pinned development run uses Python 3.13.11 and NumPy 2.2.6")
    n = 32 if smoke else plan["replicates"]
    result = {"schema":plan["schema"],"mode":"smoke" if smoke else "study",
              "eligible_for_selection":False,"human_subjects":False,
              "plan_sha256":PLAN_SHA,"program_sha256":digest(Path(__file__)),
              "numpy":np.__version__,"python":sys.version.split()[0],"cells":[],"contrasts":[]}
    for i,scenario in enumerate(plan["scenarios"]):
        for j,p in enumerate(plan["probabilities"]):
            seed = 14040001 + 10*i+j if smoke else plan["pcg64_seeds"][i][j]
            rows, diffs = _cell(plan,scenario,p,n,seed)
            result["cells"].extend(rows)
            result["contrasts"].extend(diffs)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--smoke", action="store_true")
    mode.add_argument("--study", action="store_true")
    parser.add_argument("--out", type=Path, required=True)
    args=parser.parse_args()
    if args.out.exists():
        parser.error("use a new output file")
    plan = json.loads((ROOT/"plan_presupuesto.json").read_text(encoding="utf-8"))
    report=run(plan,smoke=args.smoke)
    text=json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+"\n"
    with args.out.open("x",encoding="utf-8",newline="\n") as out:
        out.write(text)
    print(json.dumps({"mode": report["mode"],"cells": len(report["cells"]),
                      "contrasts": len(report["contrasts"]),"sha256":digest(args.out)}))


if __name__ == "__main__":
    main()
