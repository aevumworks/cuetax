"""Exact null crossing probabilities for repeated looks at randomized triplets."""
import argparse
from collections import Counter
from fractions import Fraction
import itertools
import json


def audit(blocks,looks,alpha=Fraction(1,20)):
    if (not isinstance(blocks,list) or not 1<=len(blocks)<=6 or
        any(not isinstance(r,list) or len(r)!=3 or any(type(x) is not int or not 0<=x<=8 for x in r) for r in blocks)):
        raise ValueError("one to six complete synthetic 0–8 triplets")
    if (not isinstance(looks,list) or not looks or any(type(x) is not int for x in looks)
            or looks!=sorted(set(looks)) or not 1<=looks[0] or looks[-1]!=len(blocks)):
        raise ValueError("explicit strictly increasing look schedule including final block")
    if not isinstance(alpha,Fraction) or not 0<alpha<1:raise ValueError("exact alpha in (0,1)")
    # Permute identities even when their scores tie.
    steps=[[(a-c,b-c) for a,b,c in itertools.permutations(row)] for row in blocks]
    distribution=Counter({(0,0):1});tails={}
    for n,step in enumerate(steps,1):
        nxt=Counter()
        for (a,b),count in distribution.items():
            for x,y in step:nxt[a+x,b+y]+=count
        distribution=nxt
        if n in looks:
            stats=Counter()
            for (a,b),count in distribution.items():stats[max(a,b)]+=count
            remaining=0;tail={}
            for value in sorted(stats,reverse=True):
                remaining+=stats[value];tail[value]=Fraction(remaining,6**n)
            tails[n]=tail
    naive=split=final=0;first=Counter();per_look=Counter()
    for seq in itertools.product(*steps):
        a=b=0;hit=False;adjusted=False
        for n,(x,y) in enumerate(seq,1):
            a+=x;b+=y
            if n not in tails:continue
            p=tails[n][max(a,b)]
            if p<=alpha:
                per_look[n]+=1
                if not hit:first[n]+=1
                hit=True
            if p<=alpha/len(looks):adjusted=True
            if n==len(blocks):final+=p<=alpha
        naive+=hit;split+=adjusted
    total=6**len(blocks)
    return dict(blocks=len(blocks),looks=looks,alpha=str(alpha),assignments=total,
                fixed_final=dict(count=final,probability=str(Fraction(final,total))),
                naive_any=dict(count=naive,probability=str(Fraction(naive,total))),
                equal_alpha_split=dict(count=split,probability=str(Fraction(split,total))),
                per_look={str(n):per_look[n] for n in looks},
                first_naive_crossing={str(n):first[n] for n in looks})


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("blocks");p.add_argument("--looks",required=True);p.add_argument("--alpha",default="1/20");a=p.parse_args()
    try:r=audit(json.loads(a.blocks),json.loads(a.looks),Fraction(a.alpha))
    except (ValueError,TypeError,ZeroDivisionError) as exc:p.error(str(exc))
    print(json.dumps(r,sort_keys=True,indent=2))


if __name__=="__main__":main()
