import unittest
from memory_archive import validate_archive,find_memory
class ArchiveTest(unittest.TestCase):
    def test_match(self):
        m=validate_archive(['院子里种了一片茉莉花','我们周末放风筝'])
        self.assertEqual(find_memory('茉莉花',m)[0]['id'],'U01')
        self.assertFalse(find_memory('天气好吗',m))
    def test_validation(self):
        for value in [None,'not list',['x'*301],[''] ,['x']*21,[{'x':1}]]:
            with self.assertRaises(ValueError): validate_archive(value)
if __name__=='__main__': unittest.main()
