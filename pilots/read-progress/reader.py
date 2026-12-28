"""A bounded local byte reader for one explicitly approved immutable snapshot."""
from receipt import decode,sha,uint,MAX

class ApprovedReader:
    """No shell; retain this receiver-owned instance across retry/context turns.

    Refusals do not consume admitted-call budget. The separate request cap
    returns a terminal request-budget signal; the outer runner must stop.
    """
    def __init__(self,plan_raw,source,pin):
        if type(source) is not bytes or len(source)>MAX or sha(plan_raw)!=pin:
            raise ValueError("source budget or plan pin")
        c=decode(plan_raw)
        if type(c) is not dict or set(c)!={"source_sha256","start","end","max_calls","max_zero_gain_streak","max_total_return_bytes","max_requests"}:
            raise ValueError("plan shape")
        self.start=c["start"];self.end=c["end"]
        if sha(source)!=c["source_sha256"] or not uint(self.start,len(source)) or not uint(self.end,len(source)) or self.start>=self.end:
            raise ValueError("source identity or range")
        for k in ("max_calls","max_zero_gain_streak","max_requests"):
            if not uint(c[k],100000):raise ValueError("plan limits")
        if not 1<=c["max_calls"]<=c["max_requests"] or not uint(c["max_total_return_bytes"],64*1024*1024) or not c["max_total_return_bytes"]:
            raise ValueError("plan limits")
        self._c=c;self._source=source;self._covered=bytearray(self.end-self.start)
        self.calls=0;self.requests=0;self.returned=0;self.zero=0;self.covered=0
    def read(self,offset,length):
        if self.requests>=self._c["max_requests"]:
            return "request_budget",b""
        self.requests+=1
        if not uint(offset,self.end) or not uint(length,self.end) or offset<self.start or offset+length>self.end or not length:
            return "outside_range",b""
        if self.calls>=self._c["max_calls"]:
            return "call_budget",b""
        if self.returned+length>self._c["max_total_return_bytes"]:
            return "return_byte_budget",b""
        a=offset-self.start;b=a+length
        gain=length-sum(self._covered[a:b])
        if gain==0 and self.zero>=self._c["max_zero_gain_streak"]:
            return "no_progress_budget",b""
        out=self._source[offset:offset+length]
        self._covered[a:b]=b"\x01"*length
        self.calls+=1;self.returned+=length;self.covered+=gain
        self.zero=0 if gain else self.zero+1
        return "admitted",out
    def status(self):
        return {"requests":self.requests,"calls":self.calls,"returned_bytes":self.returned,
                "covered_bytes":self.covered,"required_bytes":self.end-self.start,
                "complete":self.covered==self.end-self.start}
