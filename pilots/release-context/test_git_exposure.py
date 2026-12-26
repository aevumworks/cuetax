import unittest
from git_exposure_replay import replay


class GitExposureTest(unittest.TestCase):
    def test_sparse_and_deleted_docs_are_still_recoverable_inside_repository(self):
        r=replay()
        keys=['working_file','head_path','parent_path','known_blob']
        for name,expected in [('full',[True,True,False,True]),
                              ('sparse_checkout',[False,True,False,True]),
                              ('deletion_commit',[False,False,True,True]),
                              ('fresh_root',[False,False,False,False])]:
            self.assertEqual([r[name][k] for k in keys],expected,name)
        self.assertEqual(len({r[name]['app_sha256'] for name in
                              ['full','sparse_checkout','deletion_commit','fresh_root']}),1)
