"""Exact practical-cutoff bounds on a fixed declared A/B/C score panel."""
import argparse
from fractions import Fraction
import json


def median(values):
    ordered=sorted(values)
    n=len(ordered)
    return Fraction(ordered[(n-1)//2]+ordered[n//2],2)


def bounds(blocks, threshold=2, score_max=8):
    if type(score_max) is not int or not 1<=score_max<=8:
        raise ValueError("score_max must be an integer from 1 to 8")
    if type(threshold) is not int or not 1<=threshold<=score_max:
        raise ValueError("threshold outside declared rubric")
    if not isinstance(blocks,list) or not 1<=len(blocks)<=6:
        raise ValueError("provide all 1–6 declared A/B/C blocks")
    for row in blocks:
        if (not isinstance(row,list) or len(row)!=3 or
                any(x is not None and (type(x) is not int or not 0<=x<=score_max) for x in row)):
            raise ValueError("expected declared score or null for every arm in every block")
    columns=list(zip(*blocks))
    low=[[0 if x is None else x for x in column] for column in columns]
    high=[[score_max if x is None else x for x in column] for column in columns]
    missing={name:column.count(None) for name,column in zip("ABC",columns)}
    def decision(lo,hi):
        return "always_crosses" if lo>=threshold else "never_crosses" if hi<threshold else "undetermined"
    contrasts={}
    extrema=[]
    for i,name in enumerate("AB"):
        lo=median(low[i])-median(high[2]);hi=median(high[i])-median(low[2])
        # This mean is a distinct illustrative estimand, not the median cutoff.
        ml=Fraction(sum(low[i])-sum(high[2]),len(blocks))
        mh=Fraction(sum(high[i])-sum(low[2]),len(blocks))
        extrema.append((lo,hi))
        contrasts[name+"-C"]={"difference_of_arm_medians":[str(lo),str(hi)],
                              "paired_mean_difference":[str(ml),str(mh)],
                              "median_cutoff":decision(lo,hi)}
    # Shared C does not prevent attaining both simultaneous extrema:
    # set unknown A/B to their minima and unknown C to maxima, or converse.
    lo=max(v[0] for v in extrema);hi=max(v[1] for v in extrema)
    return {"declared_blocks":len(blocks),"missing":missing,
            "score_range":[0,score_max],"threshold":threshold,"contrasts":contrasts,
            "either_arm_median_cutoff":decision(lo,hi),"max_median_difference":[str(lo),str(hi)],
            "complete_panel":not any(missing.values()),"inference":"not_computed"}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("blocks",help="JSON list of all A/B/C score triplets, null if unavailable")
    p.add_argument("--threshold",type=int,default=2)
    p.add_argument("--score-max",type=int,default=8)
    a=p.parse_args()
    try:
        result=bounds(json.loads(a.blocks),a.threshold,a.score_max)
    except (ValueError,TypeError,RecursionError) as exc:
        p.error(str(exc))
    print(json.dumps(result,indent=2));return 0


if __name__=="__main__":
    raise SystemExit(main())
