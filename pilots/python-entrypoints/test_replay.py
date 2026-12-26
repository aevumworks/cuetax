import unittest
from replay import replay


class EntryPointTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.results=replay()["cases"]
    def test_script_sibling_and_environment(self):
        r=self.results["script"]
        self.assertEqual([r[x]["helper"] for x in ("default","no_site","ignore_env","safe_path","isolated",
                                                  "safe_path_no_site","ignore_env_no_site","isolated_no_site")],
                         ["sibling","sibling","sibling","environment","missing","environment","sibling","missing"])
        self.assertTrue(all(r[x]["probe_started"] for x in r))
        self.assertEqual(r["isolated"]["exit"],7)
    def test_site_and_module_invocation_are_different(self):
        r=self.results["script"];m=self.results["module"]
        self.assertTrue(r["default"]["synthetic_site_hook"])
        self.assertTrue(r["safe_path"]["synthetic_site_hook"])
        for name in ("no_site","ignore_env","isolated","safe_path_no_site","ignore_env_no_site","isolated_no_site"):
            self.assertFalse(r[name]["synthetic_site_hook"])
        for name in ("default","no_site","ignore_env","ignore_env_no_site"):
            self.assertTrue(m[name]["probe_started"])
            self.assertEqual(m[name]["helper"],"sibling")
        for name in ("safe_path","isolated","safe_path_no_site","isolated_no_site"):
            self.assertFalse(m[name]["probe_started"])
            self.assertEqual(m[name]["exit"],1)


if __name__=="__main__":unittest.main()
