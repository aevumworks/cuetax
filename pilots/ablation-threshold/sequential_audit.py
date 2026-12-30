"""Exact null crossing probabilities for repeated looks at randomized triplets."""
import argparse
from collections import Counter
from fractions import Fraction
import itertools
import json


def audit(blocks,looks,alpha=Fraction(1,20)):
    if (not isinstance(blocks,list) or not 1<=len(blocks)<=24 or
        any(not isinstance(r,list) or len(r)!=3 or any(type(x) is not int or not 0<=x<=8 for x in r) for r in blocks)):
        raise ValueError("one to 24 complete synthetic 0–8 triplets")
    if (not isinstance(looks,list) or not looks or any(type(x) is not int for x in looks)
            or looks!=sorted(set(looks)) or not 1<=looks[0] or looks[-1]!=len(blocks)):
        raise ValueError("explicit strictly increasing look schedule including final block")
    if not isinstance(alpha,Fraction) or not 0<alpha<1:raise ValueError("exact alpha in (0,1)")
    # Each state contains exact multiplicity of labeled assignments, not
    # distinct score values. Survivors omit paths that crossed at an earlier
    # look under their own predeclared threshold.
    all_paths=Counter({(0,0):1})
    naive_live=all_paths.copy()
    split_live=all_paths.copy()
    first=Counter()
    per_look=Counter()
    n_blocks=len(blocks)
    total=6**n_blocks

    def advance(states,steps):
        nxt=Counter()
        for (a,b),count in states.items():
            for (x,y),multiplicity in steps.items():
                nxt[a+x,b+y]+=count*multiplicity
        return nxt

    def crossing(states,threshold):
        # Threshold is an integer statistic boundary, or None if no
        # prefix statistic is extreme enough. Delete absorbing states.
        if threshold is None:return 0
        removed=0
        for key in [key for key in states if max(key)>=threshold]:
            removed+=states.pop(key)
        return removed

    for n,row in enumerate(blocks,1):
        steps=Counter((a-c,b-c) for a,b,c in itertools.permutations(row))
        all_paths=advance(all_paths,steps)
        naive_live=advance(naive_live,steps)
        split_live=advance(split_live,steps)
        if n not in looks:continue
        stats=Counter()
        for (a,b),count in all_paths.items():stats[max(a,b)]+=count
        denominator=6**n
        tail=0;naive_threshold=None;split_threshold=None
        for value in sorted(stats,reverse=True):
            tail+=stats[value]
            if tail*alpha.denominator<=denominator*alpha.numerator:
                naive_threshold=value
            if tail*alpha.denominator*len(looks)<=denominator*alpha.numerator:
                split_threshold=value
        completions=6**(n_blocks-n)
        per_look[n]=sum(count for v,count in stats.items() if naive_threshold is not None and v>=naive_threshold)*completions
        first[n]=crossing(naive_live,naive_threshold)*completions
        crossing(split_live,split_threshold)
    final=per_look[n_blocks]
    naive=total-sum(naive_live.values())
    split=total-sum(split_live.values())
    if naive!=sum(first.values()):raise RuntimeError("path accounting mismatch")
    return dict(blocks=len(blocks),looks=looks,alpha=str(alpha),assignments=total,
                fixed_final=dict(count=final,probability=str(Fraction(final,total))),
                naive_any=dict(count=naive,probability=str(Fraction(naive,total))),
                equal_alpha_split=dict(count=split,probability=str(Fraction(split,total))),
                per_look={str(n):per_look[n] for n in looks},
                first_naive_crossing={str(n):first[n] for n in looks})


def wire_report(report):
    """Keep large assignment counts exact across JSON binary64 receivers."""
    if report["assignments"]<=2**53-1:return report
    out={**report,"assignments":str(report["assignments"]),"count_encoding":"decimal_string"}
    for key in ("fixed_final","naive_any","equal_alpha_split"):
        out[key]={**report[key],"count":str(report[key]["count"])}
    for key in ("per_look","first_naive_crossing"):
        out[key]={k:str(v) for k,v in report[key].items()}
    return out


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("blocks");p.add_argument("--looks",required=True);p.add_argument("--alpha",default="1/20");a=p.parse_args()
    try:r=audit(json.loads(a.blocks),json.loads(a.looks),Fraction(a.alpha))
    except (ValueError,TypeError,ZeroDivisionError) as exc:p.error(str(exc))
    print(json.dumps(wire_report(r),sort_keys=True,indent=2))


if __name__=="__main__":main()
