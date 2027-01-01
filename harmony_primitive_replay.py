import json
from copy import deepcopy
import openai_harmony as h
import jsonschema
from harmony_primitive_prepare import prepare

enc=h.load_harmony_encoding(h.HarmonyEncodingName.HARMONY_GPT_OSS)
pairs=[('string','null'),('integer','boolean'),('number','string'),('string','boolean'),('integer','null'),('number','null')]
values=[None,True,False,0,3,1.5,'','text',[],{}]
names={'integer':'number','number':'number','string':'string','boolean':'boolean','null':'null'}
rows=[]
def render(schema):
    dev=h.DeveloperContent.new().with_function_tools([h.ToolDescription.new('read_fixture','Read fictional value',schema)])
    convo=h.Conversation.from_messages([h.Message.from_role_and_content(h.Role.DEVELOPER,dev)])
    text=enc.decode(enc.render_conversation_for_completion(convo,h.Role.ASSISTANT))
    field=next(x.strip() for x in text.splitlines() if x.startswith('value: '))
    return field
for a,b in pairs:
    union={'anyOf':[{'type':a},{'type':b}]}
    for mode in ['direct','ref','ref-union','already-lowered']:
        defs={'Value':{'type':a} if mode=='ref' else union}
        declaration=union if mode=='direct' else {'$ref':'#/$defs/Value'} if mode in ('ref','ref-union') else {'type':[a,b]}
        original={'type':'object','properties':{'value':declaration},'$defs':defs,'required':['value']}
        saved=deepcopy(original)
        adapted=prepare(original,['value'])
        expected='value: '+(' | '.join(names[t] for t in ([a] if mode=='ref' else [a,b])))+','
        before=render(original);after=render(adapted)
        if original!=saved or after!=expected:
            raise RuntimeError('source mutated or rendered type differs')
        for value in values:
            x={'value':value}
            if jsonschema.Draft202012Validator(original).is_valid(x)!=jsonschema.Draft202012Validator(adapted).is_valid(x):
                raise RuntimeError('schema acceptance changed')
        rows.append(dict(mode=mode,types=[a,b],before=before,after=after,expected=expected,probes=len(values)))
for t in ("string","integer","number","boolean","null"):
    for mode in ("singleton","singleton-list","singleton-ref"):
        declaration={"type":t} if mode=="singleton" else {"type":[t]} if mode=="singleton-list" else {"$ref":"#/$defs/Value"}
        original={"type":"object","properties":{"value":declaration},"$defs":{"Value":{"type":t}},"required":["value"]}
        saved=deepcopy(original)
        adapted=prepare(original,["value"])
        expected="value: "+names[t]+","
        before=render(original);after=render(adapted)
        if original!=saved or after!=expected:
            raise RuntimeError("source mutated or rendered type differs")
        for value in values:
            x={"value":value}
            if jsonschema.Draft202012Validator(original).is_valid(x)!=jsonschema.Draft202012Validator(adapted).is_valid(x):
                raise RuntimeError("schema acceptance changed")
        rows.append(dict(mode=mode,types=[t],before=before,after=after,expected=expected,probes=len(values)))
print(json.dumps(dict(harmony='0.0.8',rows=rows),indent=2,sort_keys=True))
