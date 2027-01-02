"""Explicit reversible closed-record representation of a string→signed-64-bit integer map."""
import re
NUMBER=re.compile(r"(?:0|-?[1-9][0-9]*)\Z")
LOW,HIGH=-(1<<63),(1<<63)-1

def valid_key(key):
    return type(key) is str and 0<len(key)<=256 and not any(0xD800<=ord(c)<=0xDFFF for c in key)

def encode(mapping):
    if type(mapping) is not dict or len(mapping)>512:raise ValueError("bounded map required")
    if any(not valid_key(k) or type(v) is not int or not LOW<=v<=HIGH for k,v in mapping.items()):
        raise ValueError("nonempty string keys and signed 64-bit integers required")
    return {"entries":[{"key":k,"decimal":str(mapping[k])} for k in sorted(mapping)]}

def decode(obj):
    if type(obj) is not dict or set(obj)!={"entries"} or type(obj["entries"]) is not list or len(obj["entries"])>512:
        raise ValueError("bounded entry array required")
    result={}
    for row in obj["entries"]:
        if type(row) is not dict or set(row)!={"key","decimal"} or not valid_key(row["key"]) or row["key"] in result:
            raise ValueError("unique key and exact field roster required")
        value=row["decimal"]
        if type(value) is not str or len(value)>20 or not NUMBER.fullmatch(value):raise ValueError("canonical integer string required")
        v=int(value)
        if not LOW<=v<=HIGH:raise ValueError("signed 64-bit range required")
        result[row["key"]]=v
    return result

def decode_json(raw):
    """Verify raw JSON as well as entry-key uniqueness, before normalization."""
    import json
    if type(raw) not in (str,bytes) or len(raw)>2*1024*1024:raise ValueError("raw JSON budget")
    def unique(pairs):
        result={}
        for k,v in pairs:
            if k in result:raise ValueError("duplicate JSON member")
            result[k]=v
        return result
    return decode(json.loads(raw,object_pairs_hook=unique))
