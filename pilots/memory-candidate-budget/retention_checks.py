"""Independent exhaustive line-boundary oracle for required UTF-8 ranges."""
import itertools
from review import retention

def count_oracle(raw,span):
    # Enumerate all real byte-starts; no sentinel or byte-count shortcut.
    out=0
    for start in range(len(raw)):
        end=start+len(span)
        if (start==0 or raw[start-1:start]==b"\n") and raw[start:end]==span:
            if span.endswith(b"\n") or end==len(raw) or raw[end:end+1]==b"\n":
                out+=1
    return out

def main():
    anchors=[b"a\n",b"a",b"a\na\n","界\n".encode(),"界".encode()]
    n=0
    for size in range(5):
        for parts in itertools.product((b"a",b"aa",b"", "界".encode()),repeat=size):
            for end in (b"",b"\n"):
                raw=b"\n".join(parts)+end
                expected=[count_oracle(raw,x) for x in anchors]
                missing,duplicate=retention(raw,anchors)
                assert missing==[i for i,x in enumerate(expected) if x==0],(raw,missing,expected)
                assert duplicate==[i for i,x in enumerate(expected) if x>1],(raw,duplicate,expected)
                n+=len(anchors)
    print(f"{n} independent exact line-boundary controls")
if __name__=="__main__":main()
