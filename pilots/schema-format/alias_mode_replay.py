"""Actual Pydantic validation/serialization view and independent handoff acceptance."""
import hashlib,json
import pydantic
from pydantic import BaseModel,Field,ConfigDict,computed_field
from jsonschema import Draft202012Validator
from alias_handoff_receipt import review

class Example(BaseModel):
    model_config=ConfigDict(extra='forbid')
    order:int=Field(validation_alias='requestId',serialization_alias='jobId')
    quantity:int=Field(validation_alias='quantity',serialization_alias='units')
    @computed_field(alias='billableUnits')
    @property
    def doubled(self)->int:
        return self.quantity*2

def raw(x):return json.dumps(x,separators=(',',':'),sort_keys=True).encode()
def run():
    validators={mode:Draft202012Validator(Example.model_json_schema(mode=mode,by_alias=True)) for mode in ('validation','serialization')}
    rows=[]
    for source in ({'requestId':10,'quantity':3},{'requestId':21,'quantity':7}):
        s=raw(source);model=Example.model_validate_json(s,strict=True)
        plan=raw({'source_sha256':hashlib.sha256(s).hexdigest(),'aliases':{'requestId':'jobId','quantity':'units'},'derived':{'billableUnits':source['quantity']*2}})
        pin=hashlib.sha256(plan).hexdigest()
        cases=[(name,model.model_dump(mode='json',**kwargs)) for name,kwargs in [('default',{}),('alias',{'by_alias':True}),('alias_round_trip',{'by_alias':True,'round_trip':True}),('alias_exclude_computed',{'by_alias':True,'exclude_computed_fields':True})]]
        approved=cases[1][1]
        cases.extend([('wrong_computed',{**approved,'billableUnits':approved['billableUnits']+1}),('swapped_alias_values',{**approved,'jobId':approved['units'],'units':approved['jobId']})])
        for name,y in cases:
            r=review(plan,s,raw(y),pin)
            rows.append({'case':len(rows)//6,'mode':name,'input_validation_schema_valid':validators['validation'].is_valid(source),'output_validation_schema_valid':validators['validation'].is_valid(y),'output_serialization_schema_valid':validators['serialization'].is_valid(y),**{k:r[k] for k in ('matched','missing_fields','unexpected_fields','changed_values')}})
    return {'pydantic':pydantic.__version__,'cases':rows}
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
