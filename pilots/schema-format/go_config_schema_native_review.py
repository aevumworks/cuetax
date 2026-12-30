import json,collections,hashlib,sys
from go_config_schema_review import review
j=json.load(open(sys.argv[1]))
values=["0","1","-1","0.1","0.10000000000000001","1.0000000000000001","1.234567890123456789","1e-300","1e300","1e-324","1e309","9007199254740991","9007199254740992","9007199254740993","18446744073709551615","-9223372036854775809"]
for exponent in (53,63,64,80):
 for offset in range(-16,17):
  value=(1<<exponent)+offset
  values.extend((str(value),str(-value)))
if [row.get("input") for row in j]!=values:raise ValueError("native token roster differs")
counts={}
for token,row in zip(values,j):
 # Plan is independently derived from the chosen synthetic original token, not from captured output.
 p=('{"schema":"go-config-schema-plan-v1","item_id":"cnfu_example","operation":"add","function_name":"fixture","parameters":{"type":"object","properties":{"id":{"enum":['+token+']}}}}').encode()
 pin=hashlib.sha256(p).hexdigest()
 for route in ('stable','beta','raw','stable_restored','beta_restored','stable_raw_schema','beta_raw_schema'):
  c=counts.setdefault(route,collections.Counter())
  w=row[route]
  if not w.get('valid'):c['unavailable']+=1;continue
  try:r=review(p,pin,w['wire'].encode())
  except ValueError:c['unavailable']+=1;continue
  c['matched' if r['matched'] else 'changed']+=1
print(json.dumps(counts,sort_keys=True))
if counts['stable']!=counts['beta'] or counts['stable']!={'matched':58,'changed':221,'unavailable':1}:raise ValueError('typed baseline changed')
if counts['stable_restored']!=counts['beta_restored'] or counts['stable_restored']!={'changed':280}:raise ValueError('number control changed')
if not counts['stable_raw_schema']==counts['beta_raw_schema']==counts['raw']=={'matched':280}:raise ValueError('raw control changed')
