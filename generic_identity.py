"""Explicit process-local specialization registry for trusted model factories."""
from typing import Union,get_args,get_origin
from types import UnionType


def final_arg(arg):
    # Narrow trusted final types and ordinary builtin aliases. No forward
    # references or arbitrary annotation rewriting; preserve union order.
    origin=get_origin(arg)
    if origin is None:
        if not isinstance(arg,type) or getattr(arg,'__parameters__',()):
            raise ValueError('explicit final type required')
    elif origin not in (list,dict,tuple,set,frozenset,Union,UnionType):
        raise ValueError('unsupported type expression')
    else:
        for child in get_args(arg):final_arg(child)


class GenericIdentityRegistry:
    """A declaration key identifies one retained class, not a schema equivalence."""
    def __init__(self):
        self._classes={}

    def declare(self,key,origin,args):
        from pydantic import BaseModel
        if not isinstance(key,str) or not key or key in self._classes:
            raise ValueError('unique explicit declaration key required')
        if not isinstance(origin,type) or not issubclass(origin,BaseModel) or type(args) is not tuple or not args:
            raise ValueError('trusted BaseModel generic and final argument tuple required')
        for a in args:final_arg(a)
        model=origin[args]
        if not isinstance(model,type) or not issubclass(model,BaseModel):raise ValueError('model specialization required')
        self._classes[key]=model
        return model

    def resolve(self,key):
        if key not in self._classes:raise ValueError('unknown declaration key')
        return self._classes[key]

    def require_instance(self,key,value):
        if type(value) is not self.resolve(key):
            raise ValueError('model identity differs from declared class; explicit conversion required')
        return value
