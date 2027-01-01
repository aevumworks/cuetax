"""Compare weighted coupling counts with independent exhaustive judge selections."""
from fractions import Fraction
from itertools import product
from statistics import median
import json
import random
import time
from coupled_scorecards import audit


def exhaustive(cards,threshold):
    j,n=len(cards),len(cards[0])
    output={}
    for mode,choices in (("whole_scorecard",((i,)*n for i in range(j))),
                         ("whole_block",product(range(j),repeat=n))):
        low=[None]*3;high=[None]*3;count=cross=0
        for ids in choices:
            a,b,c=[Fraction(median(col)) for col in zip(*(cards[idx][i] for i,idx in enumerate(ids)))]
            values=(a-c,b-c,max(a-c,b-c))
            count+=1;cross+=values[2]>=threshold
            for i,v in enumerate(values):
                low[i]=v if low[i] is None else min(low[i],v)
                high[i]=v if high[i] is None else max(high[i],v)
        output[mode]={"feasible_selections":count,"crossing_selections":cross,
                      "A-C_bounds":[str(low[0]),str(high[0])],
                      "B-C_bounds":[str(low[1]),str(high[1])],
                      "either_arm_bounds":[str(low[2]),str(high[2])],
                      "either_arm_cutoff":"always_crosses" if count==cross else "never_crosses" if cross==0 else "undetermined"}
    return output


def replay():
    rng=random.Random(27)
    records=[]
    for unique in (2,3,6):
        prototypes=[[[rng.randrange(9) for k in range(3)] for _ in range(5)] for _ in range(unique)]
        cards=[prototypes[i%unique] for i in range(6)]
        t=time.perf_counter();reference=exhaustive(cards,2);old=time.perf_counter()-t
        t=time.perf_counter();result=audit(cards);new=time.perf_counter()-t
        assert all(result[k]==v for k,v in reference.items())
        records.append({"distinct_prototypes":unique,"feasible_choices":result["whole_block"]["feasible_selections"],
                        "crossing_choices":result["whole_block"]["crossing_selections"],
                        "exhaustive_seconds":old,"weighted_seconds":new,"report":reference})
    return records


if __name__=="__main__":
    print(json.dumps(replay(),indent=2,sort_keys=True))
