"""Check independently approved scalar field renames and derived values at a JSON handoff."""
import argparse,hashlib,json,re
from decimal import Decimal,InvalidOperation
from pathlib import Path
LIMIT=65536
KEY=re.compile(r'[A-Za-z][A-Za-z0-9_]{0,63}\Z')
PIN=re.compile(r'[a-f0-9]{64}\Z')

def decode(raw):
    if not 0<len(raw)<=LIMIT:raise ValueError('bounded JSON required')
    def unique(pairs):
        result={}
        for k,v in pairs:
            if k in result:raise ValueError('duplicate key')
            result[k]=v
        return result
    def integer(s):
        if len(s)>160:raise ValueError('integer budget')
        return int(s)
    def real(s):
        if len(s)>160:raise ValueError('number budget')
        n=Decimal(s)
        if not n.is_finite() or abs(n.as_tuple().exponent)>1000 or abs(n.adjusted())>1000:raise ValueError('number exponent budget')
        return n
    def bad(_):raise ValueError('nonfinite JSON')
    return json.loads(raw.decode('utf8'),object_pairs_hook=unique,parse_int=integer,parse_float=real,parse_constant=bad)

def scalar(x):
    return x is None or type(x) in (bool,int,Decimal) or type(x) is str and len(x.encode('utf8'))<=4096

def flat(obj):
    if not isinstance(obj,dict) or len(obj)>128 or any(not KEY.fullmatch(k) or not scalar(v) for k,v in obj.items()):raise ValueError('bounded flat scalar object required')
    return obj

def review(plan_raw,source_raw,observed_raw,pin):
    if not isinstance(pin,str) or not PIN.fullmatch(pin) or hashlib.sha256(plan_raw).hexdigest()!=pin:raise ValueError('approval pin mismatch')
    p=decode(plan_raw);s=flat(decode(source_raw));y=flat(decode(observed_raw))
    if not isinstance(p,dict) or set(p)!={'source_sha256','aliases','derived'} or p['source_sha256']!=hashlib.sha256(source_raw).hexdigest():raise ValueError('source approval mismatch')
    aliases=p['aliases'];derived=flat(p['derived'])
    if not isinstance(aliases,dict) or set(aliases)!=set(s) or any(not isinstance(v,str) or not KEY.fullmatch(v) for v in aliases.values()) or len(set(aliases.values()))!=len(aliases) or set(aliases.values())&set(derived):raise ValueError('complete noncolliding aliases required')
    expected={aliases[k]:v for k,v in s.items()};expected.update(derived)
    if not expected or len(expected)>128:raise ValueError('bounded output roster required')
    missing=len(expected.keys()-y.keys());unexpected=len(y.keys()-expected.keys());common=expected.keys()&y.keys()
    changed=sum(type(expected[k]) is not type(y[k]) or expected[k]!=y[k] for k in common)
    return {'matched':not(missing or unexpected or changed),'missing_fields':missing,'unexpected_fields':unexpected,'changed_values':changed,'approved_plan_sha256':pin,'source_sha256':p['source_sha256'],'observed_sha256':hashlib.sha256(observed_raw).hexdigest(),'scope':'independently_approved_flat_alias_mapping_and_literal_derived_values'}

def read(path):
    with Path(path).open('rb') as f:return f.read(LIMIT+1)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('plan');p.add_argument('source');p.add_argument('observed');p.add_argument('--require-plan-sha256',required=True);a=p.parse_args()
    try:r=review(read(a.plan),read(a.source),read(a.observed),a.require_plan_sha256)
    except (ValueError,TypeError,OSError,InvalidOperation,RecursionError):p.exit(2,'alias handoff evidence unavailable\n')
    print(json.dumps(r,sort_keys=True));return int(not r['matched'])
if __name__=='__main__':raise SystemExit(main())
