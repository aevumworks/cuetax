import io
import unittest
from zipfile import ZipFile
from audit import audit, BASE


class AuditTest(unittest.TestCase):
    def test_schema_nesting(self):
        buf = io.BytesIO()
        with ZipFile(buf, "w") as z:
            for m,c,fields in [
                ("createmodelinteraction", "CreateModelInteractionParam", ["model","input"]),
                ("videocontent", "VideoContentParam", ["type","uri","processing"]),
                ("staticmediaprocessing", "StaticMediaProcessingParam", ["type","fps"])
            ]:
                z.writestr(BASE+m+".py", f"class {c}:\n"+"\n".join(f"    {n}: str" for n in fields))
        with ZipFile(buf) as z:
            direct = audit("client.interactions.create(model=M,input=[{'type':'video','uri':U,'fps':2}])", z)
            nested = audit("client.interactions.create(model=M,input=[{'type':'video','uri':U,'processing':{'type':'static','fps':2}}])", z)
            old = audit("client.interactions.create(model=M,input=[{'type':'video','uri':U}],video_metadata=x)", z)
            self.assertEqual(direct["unknown_video_fields"], ["fps"])
            self.assertEqual(nested["unknown_video_fields"], [])
            self.assertEqual(nested["unknown_static_processing_fields"], [])
            self.assertEqual(old["unknown_request_fields"], ["video_metadata"])

    def test_reject_dynamic_shape(self):
        with ZipFile(io.BytesIO(), "w") as z:
            with self.assertRaises(ValueError):
                audit("client.interactions.create(model=M,input=[{'type':'video', **x}])", z)
