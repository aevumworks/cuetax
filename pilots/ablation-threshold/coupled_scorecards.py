"""Exact practical cutoff sensitivity under explicitly coupled complete scorecards."""
import argparse,json
from itertools import product
from missing_panel_bounds import median
from score_interval_bounds import sensitivity


def audit(cards,threshold=2,score_max=8):
    if type(score_max) is not int or not 1<=score_max<=8 or type(threshold) is not int or not 1<=threshold<=score_max:raise ValueError('declared rubric')
    if type(cards) is not list or not 1<=len(cards)<=6:raise ValueError('one to six complete judge scorecards')
    if type(cards[0]) is not list or not 1<=len(cards[0])<=5:raise ValueError('one to five blocks')
    n=len(cards[0]);j=len(cards)
    for card in cards:
        if type(card) is not list or len(card)!=n or any(type(row) is not list or len(row)!=3 or any(type(x) is not int or not 0<=x<=score_max for x in row) for row in card):raise ValueError('complete aligned A/B/C blocks')
    def contrast(rows):
        a,b,c=(median(column) for column in zip(*rows));return a-c,b-c
    def summarize(choices):
        low=[None]*3;high=[None]*3;count=0;cross=0
        for ids in choices:
            a,b=contrast([cards[ids[i]][i] for i in range(n)]);values=(a,b,max(a,b));count+=1;cross+=int(values[2]>=threshold)
            for i,x in enumerate(values):
                low[i]=x if low[i] is None else min(low[i],x);high[i]=x if high[i] is None else max(high[i],x)
        return {'feasible_selections':count,'crossing_selections':cross,'A-C_bounds':[str(low[0]),str(high[0])],'B-C_bounds':[str(low[1]),str(high[1])],'either_arm_bounds':[str(low[2]),str(high[2])],'either_arm_cutoff':'always_crosses' if cross==count else 'never_crosses' if cross==0 else 'undetermined'}
    intervals=[[[min(card[i][k] for card in cards),max(card[i][k] for card in cards)] for k in range(3)] for i in range(n)]
    rectangular=sensitivity(intervals,threshold,score_max)
    return {'judges':j,'blocks':n,'threshold':threshold,'score_max':score_max,
            'whole_scorecard':summarize([(r,)*n for r in range(j)]),
            'whole_block':summarize(product(range(j),repeat=n)),
            'independent_slot_intervals':{'either_arm_bounds':rectangular['max_median_difference'],'either_arm_cutoff':rectangular['either_arm_median_cutoff']},'inference':'not_computed'}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('cards',help='JSON judges x aligned blocks x A/B/C scores');p.add_argument('--threshold',type=int,default=2);p.add_argument('--score-max',type=int,default=8);a=p.parse_args()
    try:r=audit(json.loads(a.cards),a.threshold,a.score_max)
    except (ValueError,TypeError,RecursionError) as e:p.error(str(e))
    print(json.dumps(r,indent=2))
if __name__=='__main__':main()
