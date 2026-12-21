import unittest
from unittest.mock import patch
import os
import base64
import linkedin as li

from pathlib import Path
import struct
image=b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR'+struct.pack('>II',1200,1200)+b'IEND\xaeB\x60\x82'
meta=dict(body='Retail '+('pandas checks the quality of each incoming file. '*11),alt='A retail analytics illustration',hashtags=['#Python','#Analytics'])

@patch.object(li,'upload',new=lambda author,image:'urn:li:digitalmediaAsset:mock')
class PostTests(unittest.TestCase):
    def setUp(self):
        self.repo=dict(id=83,name='Retail',full_name='Usaidprogramz/Retail',owner={'login':li.OWNER},private=False,archived=False,fork=False,size=100,default_branch='main',description='What happens when a sales report has missing orders?')
        self.item=(self.repo,'','https://github.com/Usaidprogramz/Retail','repos/Usaidprogramz/Retail')

    def test_publish_and_deduplicate(self):
        state={'enabled':True,'member':li.digest('abc'),'projects':{},'sources':[]}
        with patch.dict(os.environ,MODE='scheduled'), patch.object(li,'STATE') as path, patch.object(li,'inventory',return_value={'K':self.item}),patch.object(li,'draft',return_value=('Example','F',image,meta['alt'])),patch.object(li,'save') as saved,patch.object(li,'linkedin',side_effect=[{'name':'Muhammad Usaid','sub':'abc'},'urn:li:share:123']) as api:
            path.read_text.side_effect=lambda:li.json.dumps(state)
            saved.side_effect=lambda s:state.update(s)
            li.main()
            li.main()
            self.assertEqual(api.call_count,2)
            self.assertEqual(api.call_args.args[0]['author'],'urn:li:person:abc')
            self.assertEqual(api.call_args.args[0]['specificContent']['com.linkedin.ugc.ShareContent']['shareMediaCategory'],'IMAGE')
            self.assertEqual(state['image_posts']['K']['urn'],'urn:li:share:123')
            self.assertEqual(state['projects']['K'],'published')

    def test_uncertain_submission(self):
        state={'projects':{},'sources':[]}
        with patch.object(li,'save'),patch.object(li,'linkedin',side_effect=TimeoutError), self.assertRaises(TimeoutError):
            li.publish(state,'K','abc','post','F',image,meta['alt'])
        self.assertEqual(state['projects']['K'],'reserved')

    def test_eligibility(self):
        for fields in [dict(fork=True),dict(private=True),dict(topics=['linkedin-hide']),dict(topics=['portfolio-hide'])]:
            self.assertTrue(li.hidden({**self.repo,**fields}))
        with patch.object(li,'linkedin',return_value={'name':'Different User','sub':'other'}),self.assertRaises(RuntimeError):
            li.member()

    def test_reject_bad_media(self):
        for picture,info in [(b'bad',meta),(image,{**meta,'body':meta['body']+'https://example.com'})]:
            with self.assertRaises(ValueError):
                li.validate_media(picture,info,'Retail',self.item[2])

    def test_draft(self):
        tree={'truncated':False,'tree':[dict(path='README.md',size=800,type='blob',sha='a'),dict(path='project.py',size=1000,type='blob',sha='b')]}
        data={'content':base64.b64encode(b"df=pd.read_csv('sales.csv')\n"*30).decode()}
        with patch.object(li,'get',side_effect=[self.repo,{'sha':'head'},tree,data,data]):
            self.assertIsNone(li.draft(self.item))
        tree['tree'].extend(dict(path='linkedin.'+x,size=1000,type='blob',sha=x) for x in ['png','json'])
        assets=[{'content':base64.b64encode(x).decode()} for x in (image,li.json.dumps(meta).encode())]
        with patch.object(li,'get',side_effect=[self.repo,{'sha':'head'},tree,data,data,*assets]):
            text,_,_,_=li.draft(self.item)
            self.assertIn('pandas',text)
            self.assertIn(self.item[2],text)
            self.assertNotIn('sales.csv',text)

if __name__=='__main__':
    with patch.object(li,'report'):
        unittest.main()
