"""Native Pydantic controls for explicit tags, no API calls."""
from typing import Annotated,Literal
from typing_extensions import TypeAliasType,TypedDict
import json
import pydantic
from pydantic import BaseModel,Field,RootModel,TypeAdapter,Discriminator,Tag,ValidationError,PydanticUserError
from explicit_discriminator import dispatcher

class A(BaseModel):
    kind: Literal["a"]|None
class B(BaseModel):
    kind: Literal["b"]
Alias=TypeAliasType("Alias",Literal["a"])
class C(BaseModel):
    kind: Alias
    other: Alias
class D(BaseModel):
    kind: Literal["d"]
TA=TypeAliasType("TA",Literal["t"])
class TD1(TypedDict):
    kind:TA
class TD2(TypedDict):
    kind:Literal["u"]
class Root(RootModel[Literal["r"]]):
    pass
class R1(BaseModel):
    kind:Root
    other:Root
class R2(BaseModel):
    kind:Literal["s"]

def replay():
    results=[]
    for name,left,right,routes,good in (
        ("nullable",A,B,{"a":"left",None:"left","b":"right"},[{"kind":"a"},{"kind":None},{"kind":"b"}]),
        ("alias",C,D,{"a":"left","d":"right"},[{"kind":"a","other":"a"},{"kind":"d"}]),
        ("typed-dict",TD1,TD2,{"t":"left","u":"right"},[{"kind":"t"},{"kind":"u"}]),
        ("root-ref",R1,R2,{"r":"left","s":"right"},[{"kind":"r","other":"r"},{"kind":"s"}]),
    ):
        try:
            TypeAdapter(Annotated[left|right,Field(discriminator="kind")])
            baseline="built"
        except PydanticUserError as exc:
            baseline=exc.code
        explicit=TypeAdapter(Annotated[Annotated[left,Tag("left")]|Annotated[right,Tag("right")],Discriminator(dispatcher("kind",routes))])
        outputs=[]
        for value in good:
            obj=explicit.validate_python(value)
            dumped=explicit.dump_python(obj,mode="json")
            assert dumped==value
            assert explicit.validate_python(dumped)==obj
            outputs.append(dumped)
        rejected=[]
        for value in ({},{"kind":"unknown"},{"kind":1},{"kind":[]},{"kind":False}):
            try:
                explicit.validate_python(value)
            except ValidationError:
                rejected.append(True)
            else:
                rejected.append(False)
        assert all(rejected)
        results.append({"case":name,"baseline":baseline,"accepted_roundtrips":outputs,"invalid_rejected":len(rejected)})
    return {"pydantic":pydantic.__version__,"results":results}
if __name__=="__main__":
    print(json.dumps(replay(),sort_keys=True,indent=2))
