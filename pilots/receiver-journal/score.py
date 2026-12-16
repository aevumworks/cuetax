import importlib.util, json, pathlib, tempfile, sys
cases=[
 ("clean",b'{"id":1}\n{"id":2}\n',[{"id":1},{"id":2}]),
 ("valid-unclosed",b'{"id":1}\n{"id":2}',[{"id":1}]),
 ("invalid-unclosed-utf8",b'{"id":1}\n\xf0\x9f',[{"id":1}]),
 ("european-and-crlf",'\r\n{"s":"汉\u2028字"}\r\n'.encode(),[{"s":"汉\u2028字"}]),
 ("bare-cr",b'{"id":1}\r{"id":2}',[]),
 ("bad-line",b'\r\n{"id":1}\n]\n',"line 3"),
 ("nonfinite",b'{"id":NaN}\n',"line 1"),
 ("bom",b'\xef\xbb\xbf{}\n',"line 1"),
]
p=pathlib.Path(sys.argv[1]); spec=importlib.util.spec_from_file_location("candidate",p); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
with tempfile.TemporaryDirectory() as d:
 f=pathlib.Path(d)/"trial"
 out={}
 for name,raw,expect in cases:
  f.write_bytes(raw)
  try: got=m.read_journal(f)
  except Exception as exc: got=str(exc) if isinstance(exc,m.JournalError) else type(exc).__name__
  out[name]=got==expect
 print(json.dumps(out,sort_keys=True))
