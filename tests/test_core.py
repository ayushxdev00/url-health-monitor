import tempfile, unittest, os
from monitor.core import Store, valid_url
class CoreTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.NamedTemporaryFile(delete=False); self.tmp.close(); self.store=Store(self.tmp.name)
 def tearDown(self): self.store.close(); os.unlink(self.tmp.name)
 def test_url_validation(self):
  self.assertTrue(valid_url('https://example.com/path')); self.assertFalse(valid_url('ftp://example.com')); self.assertFalse(valid_url('not a url'))
 def test_add_and_duplicate(self):
  item=self.store.add('https://example.com'); self.assertEqual(item['status'],'pending')
  with self.assertRaises(ValueError): self.store.add('https://example.com')
 def test_record_and_delete(self):
  item=self.store.add('https://example.org'); updated=self.store.record(item['id'],'up',200,31,None)
  self.assertEqual(updated['latency_ms'],31); self.assertTrue(self.store.delete(item['id'])); self.assertFalse(self.store.delete(item['id']))
if __name__=='__main__': unittest.main()
