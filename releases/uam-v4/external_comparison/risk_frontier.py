"""Exact decision-cost frontier on the frozen common-nucleus summary."""
from fractions import Fraction as F
from hashlib import sha256
from pathlib import Path
import json
SOURCE=Path(__file__).with_name("uam_v4_vs_frdm2012_summary.json")

def assess(u,f,eps):
    # Objective MAE + lambda*RMSE**2. lambda has inverse units.
    a,b=u["mae_keV_per_A"],f["mae_keV_per_A"]
    r,s=u["rmse_keV_per_A"],f["rmse_keV_per_A"]
    if eps<0 or min(a,b,r,s)<eps: raise ValueError("invalid nonnegative metric box")
    delta_a=a-b
    delta_q=r*r-s*s
    a_lo,a_hi=delta_a-2*eps,delta_a+2*eps
    q_lo,q_hi=(r-eps)**2-(s+eps)**2,(r+eps)**2-(s-eps)**2
    if not (a_hi<0 and q_lo>0): raise ValueError("box does not certify opposite metric rankings")
    # For lambda >= 0, difference hull is [a_lo+lambda*q_lo, a_hi+lambda*q_hi].
    return {"mae_difference":delta_a,"mse_difference_from_rmse":delta_q,
            "nominal_break_even":-delta_a/delta_q,"metric_error":eps,
            "robust_uam_below":-a_hi/q_hi,"robust_frdm_above":-a_lo/q_lo,
            "difference_intercept_range":[a_lo,a_hi],"difference_slope_range":[q_lo,q_hi]}

def choose(frontier,weight):
    if weight<0: raise ValueError("negative risk weight")
    a,b=frontier["difference_intercept_range"]
    c,d=frontier["difference_slope_range"]
    lo,hi=a+weight*c,b+weight*d
    return {"weight":weight,"difference_range":[lo,hi],
            "decision":"UAM_V4" if hi<0 else "FRDM2012" if lo>0 else "WITHHOLD_SELECTION"}

def eligible(row, p99_cap, max_cap):
    if p99_cap<0 or max_cap<0: raise ValueError("negative tail limit")
    return row["p99_absolute_residual_keV_per_A"]<=p99_cap and row["maximum_absolute_residual_keV_per_A"]<=max_cap

def load_summary():
    raw=SOURCE.read_bytes()
    data=json.loads(raw,parse_float=F)
    u,f=data["uam_v4"],data["frdm2012"]
    if data["status"]!="COMMON_NUCLEUS_COMPARISON_COMPLETE" or u["count"]!=f["count"] or u["count"]!=data["common_nucleus_count"]:
        raise ValueError("unmatched benchmark")
    return raw,u,f

def run():
    raw,u,f=load_summary()
    out=[]
    for eps in (F(0),F(1,100)):
        x=assess(u,f,eps)
        out.append({**x,"illustrative_decisions":[choose(x,w) for w in (F(0),F(1,1000),x["nominal_break_even"],F(1,500),F(1,100))]})
    return {"schema":"common-nucleus-risk-frontier/1","source_byte_sha256":sha256(raw).hexdigest(),
            "common_nucleus_count":u["count"],"frontiers":out,
            "illustrative_tail_caps_keV_per_A":{"p99":80,"maximum":200},
            "illustrative_tail_eligibility":{"UAM_V4":eligible(u,F(80),F(200)),"FRDM2012":eligible(f,F(80),F(200))},
            "uam_tail_worse":{"p99":u["p99_absolute_residual_keV_per_A"]>f["p99_absolute_residual_keV_per_A"],
                             "maximum":u["maximum_absolute_residual_keV_per_A"]>f["maximum_absolute_residual_keV_per_A"]}}

def self_test():
    x=run()
    assert x["common_nucleus_count"]==3448 and all(x["uam_tail_worse"].values())
    assert x["illustrative_tail_eligibility"]=={"UAM_V4":False,"FRDM2012":True}
    nominal,box=x["frontiers"]
    assert nominal["nominal_break_even"]==nominal["robust_uam_below"]==nominal["robust_frdm_above"]
    assert box["robust_uam_below"]<nominal["nominal_break_even"]<box["robust_frdm_above"]
    assert choose(box,F(0))["decision"]=="UAM_V4"
    assert choose(box,F(1,100))["decision"]=="FRDM2012"
    assert choose(box,nominal["nominal_break_even"])["decision"]=="WITHHOLD_SELECTION"
    for weight in (box["robust_uam_below"],box["robust_frdm_above"]):
        assert choose(box,weight)["decision"]=="WITHHOLD_SELECTION"

def recognition_selection(weight,eps,p99_cap,max_cap,*,rkf_checkout):
    """Apply the shared typed box reader to the existing matched cost decision."""
    from rkf_representation import load_representation
    weight,eps,p99_cap,max_cap=map(F,(weight,eps,p99_cap,max_cap))
    if weight<0 or p99_cap<0 or max_cap<0:
        raise ValueError("negative weight or tail limit")
    raw,u,f=load_summary()
    frontier=assess(u,f,eps)
    conventional=choose(frontier,weight)
    revision,rep=load_representation(rkf_checkout)
    unit="keV/A"
    # Explicit unit conversion: multiply squared nonnegative RMSE by
    # caller-supplied inverse-unit risk weight before making a linear view.
    axes=tuple(rep.Axis(name,unit) for name in
               ("uam_mae","frdm_mae","uam_weighted_mse","frdm_weighted_mse"))
    carrier=rep.Schema("matched-nucleus-risk-cost",axes)
    target=rep.make_view(carrier,"cost-difference",(rep.Axis("uam_minus_frdm",unit),),
                         ((1,-1,1,-1),))
    a,b=u["mae_keV_per_A"],f["mae_keV_per_A"]
    r,s=u["rmse_keV_per_A"],f["rmse_keV_per_A"]
    bounds=((a-eps,a+eps),(b-eps,b+eps),
            (weight*(r-eps)**2,weight*(r+eps)**2),
            (weight*(s-eps)**2,weight*(s+eps)**2))
    lo,hi=rep.box_read(target,bounds)[0]
    decision="UAM_V4" if hi<0 else "FRDM2012" if lo>0 else "WITHHOLD_SELECTION"
    if [lo,hi]!=conventional["difference_range"] or decision!=conventional["decision"]:
        raise RuntimeError("RKF and existing frontier disagree")
    tails={"UAM_V4":eligible(u,p99_cap,max_cap),"FRDM2012":eligible(f,p99_cap,max_cap)}
    return {"engine_revision":revision,"source_byte_sha256":sha256(raw).hexdigest(),
            "common_nucleus_count":u["count"],"weight":weight,"metric_error":eps,
            "difference_range_keV_per_A":[lo,hi],"cost_decision":decision,
            "tail_limits_keV_per_A":{"p99":p99_cap,"maximum":max_cap},
            "tail_eligibility":tails,
            "cost_selection_with_tail_gate":decision if tails.get(decision,False) else "WITHHOLD_SELECTION",
            "evidence_class":"RETROSPECTIVE_MATCHED_SUMMARY"}

def main():
    import argparse
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--self-test",action="store_true")
    cli.add_argument("--rkf-checkout")
    cli.add_argument("--weight",type=F)
    cli.add_argument("--epsilon",type=F)
    cli.add_argument("--p99-cap",type=F)
    cli.add_argument("--maximum-cap",type=F)
    args=cli.parse_args()
    params=(args.weight,args.epsilon,args.p99_cap,args.maximum_cap)
    if args.rkf_checkout:
        if args.self_test or any(x is None for x in params):
            cli.error("RKF selection requires explicit weight, epsilon and both tail caps")
        out=recognition_selection(*params,rkf_checkout=args.rkf_checkout)
    elif any(x is not None for x in params):
        cli.error("selection parameters require --rkf-checkout")
    elif args.self_test:
        self_test()
        print("PASS: exact risk crossover, ambiguity band and tail controls")
        return
    else:
        out=run()
    print(json.dumps(out,default=str,indent=2,sort_keys=True))

if __name__=="__main__":
    main()
