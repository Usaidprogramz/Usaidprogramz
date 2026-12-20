import unittest
from unittest.mock import patch
import os
import base64
import linkedin as li

class PostTests(unittest.TestCase):
    def setUp(self):
        self.repo=dict(id=83,name='Retail',full_name='Usaidprogramz/Retail',owner={'login':li.OWNER},private=False,archived=False,fork=False,size=100,default_branch='main',description='What happens when a sales report has missing orders?')
        self.item=(self.repo,'','https://github.com/Usaidprogramz/Retail','repos/Usaidprogramz/Retail')

    def test_publish_and_deduplicate(self):
        state={'enabled':True,'member':li.digest('abc'),'projects':{},'sources':[]}
        with patch.dict(os.environ,MODE='scheduled'), patch.object(li,'STATE') as path, patch.object(li,'inventory',return_value={'K':self.item}),patch.object(li,'draft',return_value=('Example','F')),patch.object(li,'save') as saved,patch.object(li,'linkedin',side_effect=[{'name':'Muhammad Usaid','sub':'abc'},'mock']) as api:
            path.read_text.side_effect=lambda:li.json.dumps(state)
            saved.side_effect=lambda s:state.update(s)
            li.main()
            li.main()
            self.assertEqual(api.call_count,2)
            self.assertEqual(api.call_args.args[0]['author'],'urn:li:person:abc')
            self.assertEqual(state['projects']['K'],'published')

    def test_uncertain_submission(self):
        state={'projects':{},'sources':[]}
        with patch.object(li,'save'),patch.object(li,'linkedin',side_effect=TimeoutError), self.assertRaises(TimeoutError):
            li.publish(state,'K','abc','post','F')
        self.assertEqual(state['projects']['K'],'reserved')

    def test_eligibility(self):
        for fields in [dict(fork=True),dict(private=True),dict(topics=['linkedin-hide']),dict(topics=['portfolio-hide'])]:
            self.assertTrue(li.hidden({**self.repo,**fields}))
        with patch.object(li,'linkedin',return_value={'name':'Different User','sub':'other'}),self.assertRaises(RuntimeError):
            li.member()

    def test_draft(self):
        tree={'truncated':False,'tree':[dict(path='README.md',size=800,type='blob',sha='a'),dict(path='project.py',size=1000,type='blob',sha='b')]}
        data={'content':base64.b64encode(b"df=pd.read_csv('sales.csv')\n"*30).decode()}
        with patch.object(li,'get',side_effect=[self.repo,{'sha':'head'},tree,data,data]):
            text,_=li.draft(self.item)
            self.assertIn('pandas',text)
            self.assertIn(self.item[2],text)
            self.assertNotIn('sales.csv',text)

if __name__=='__main__':
    with patch.object(li,'report'):
        unittest.main()
