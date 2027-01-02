"""Opt-in exact dispatch for a finite string/null discriminator roster."""
from collections.abc import Mapping

def dispatcher(field, routes):
    if not isinstance(field,str) or not field or not isinstance(routes,dict) or not routes:
        raise ValueError("explicit route roster")
    if any((k is not None and type(k) is not str) or not isinstance(v,str) or not v for k,v in routes.items()):
        raise ValueError("only explicit string/null values and string branch tags")
    routes=dict(routes)
    missing=object()
    def select(value):
        raw=value.get(field,missing) if isinstance(value,Mapping) else getattr(value,field,missing)
        # Pydantic RootModel literal fields appear wrapped on serialization.
        if raw is missing:
            return None
        if raw is not None and type(raw) is not str:
            from pydantic import RootModel
            if not isinstance(raw,RootModel):
                return None
            raw=raw.root
        if raw is not None and type(raw) is not str:
            return None
        return routes.get(raw)
    return select
