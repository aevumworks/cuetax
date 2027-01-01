import json,IPython
from IPython.core.interactiveshell import InteractiveShell
from IPython.utils.capture import capture_output
from notebook_receipt import current,review
def plan(rate,formula,note):
    return {"nbformat":4,"cells":[{"id":k,"cell_type":"code","source":s,"outputs":[]} for k,s in [
        ("a",f"rate={rate}"),("b",f"total=rate*{formula}\nprint(total)"),("c","print(total+1)"),("d","print(rate%2)"),("e",f"print({note!r})")]]}
p={"context_sha256":"a"*64,"cells":[{"id":k,"depends_on":v} for k,v in [("a",[]),("b",["a"]),("c",["b"]),("d",["a"]),("e",[])]]}
def execute(nb,shell,which):
    for cell in nb["cells"]:
        if cell["id"] not in which: continue
        with capture_output() as out: result=shell.run_cell(cell["source"],store_history=True)
        assert result.success
        cell["outputs"]=[{"output_type":"stream","name":"stdout","text":out.stdout}] if out.stdout else []
    return nb
ids=set("abcde"); records=[]
for n in [2,3,4,5]:
    for label,target,which in [("parameter",plan(n+2,3,"hi"),{"a"}),("formula",plan(n,5,"hi"),{"a","b"}),("rerun",plan(n+2,3,"hi"),set("abcd")),("independent",plan(n,3,"bye"),{"e"}),("unchanged",plan(n,3,"hi"),set())]:
        shell=InteractiveShell()
        original=execute(plan(n,3,"hi"),shell,ids)
        captured=current(original,p)
        for a,b in zip(target["cells"],original["cells"]): a["outputs"]=b["outputs"]
        execute(target,shell,which)
        new=current(target,p)
        for k in which: captured[k]=new[k]
        result=review(target,p,captured); stale=[x["id"] for x in result["cells"] if x["status"]!="match"]
        clone=plan(n+2 if label in ("parameter","rerun") else n,5 if label=="formula" else 3,"bye" if label=="independent" else "hi")
        clean=execute(clone,InteractiveShell(),ids)
        wrong=[a["id"] for a,b in zip(target["cells"],clean["cells"]) if a["outputs"]!=b["outputs"]]
        assert set(wrong)<=set(stale)
        assert stale==({"parameter":["b","c","d"],"formula":["c"]}.get(label,[]))
        records.append({"initial":n,"case":label,"stale":stale,"wrong":wrong})
print(json.dumps({"ipython":IPython.__version__,"records":records},indent=2))
