"""Actual Pydantic model identity checks; no monkeypatch or internal cache access."""
import json
from typing import Generic,TypeVar
from types import NoneType
from pydantic import BaseModel,create_model,__version__
from generic_identity import GenericIdentityRegistry

def run():
    rows=[]
    for mode in ('list','pair','optional','none','nested_none'):
        for order in ('direct_first','staged_first'):
            # Fresh origin classes avoid warming unrelated parameterizations.
            T=TypeVar('T');U=TypeVar('U')
            class Pair(BaseModel,Generic[T,U]):first:T;second:U
            class Page(BaseModel,Generic[T]):value:T
            if mode=='list':a=lambda:Page[list[int]];b=lambda:Page[list[T]][int];args=(list[int],);origin=Page;v={'value':[1,2]}
            elif mode=='pair':a=lambda:Pair[int,str];b=lambda:Pair[T,str][int];args=(int,str);origin=Pair;v={'first':1,'second':'a'}
            elif mode=='optional':a=lambda:Page[int|None];b=lambda:Page[T|None][int];args=(int|None,);origin=Page;v={'value':1}
            elif mode=='none':a=lambda:Page[None];b=lambda:Page[T|None][None];args=(NoneType,);origin=Page;v={'value':None}
            else:a=lambda:Page[list[None]];b=lambda:Page[list[NoneType]];args=(list[NoneType],);origin=Page;v={'value':[None]}
            if order=='direct_first':d=a();s=b()
            else:s=b();d=a()
            holder=create_model('Holder',payload=(d,...))
            obj=s(**v);out=holder(payload=obj).payload
            reg=GenericIdentityRegistry();decl=reg.declare('payload',origin,args)
            # Both producers and consumers explicitly retrieve the same declaration.
            second=reg.resolve('payload');same=second(**v)
            bound=create_model('RegisteredHolder',payload=(decl,...))(payload=reg.require_instance('payload',same)).payload
            if bound is not same or same.model_dump()!=obj.model_dump():raise ValueError('registered identity differs')
            rows.append(dict(case=mode,construction=order,same_class=d is s,retained=out is obj,
                             equal_schema=d.model_json_schema()==s.model_json_schema(),
                             equal_payload=out.model_dump()==obj.model_dump(),registered_retained=bound is same))
    return dict(pydantic=__version__,cases=rows)
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
