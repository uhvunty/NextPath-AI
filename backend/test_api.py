"""Flask API, SQLite CRUD, repeat-safe seeding, and chronological ML tests."""
import tempfile, unittest
from pathlib import Path
import app
import seed_test_visits

class ApiTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.tmp=tempfile.TemporaryDirectory(); app.DB_PATH=Path(cls.tmp.name)/'test.sqlite3'; cls.client=app.app.test_client()
 @classmethod
 def tearDownClass(cls): cls.tmp.cleanup()
 def setUp(self):
  db=app.connect(); db.execute('DELETE FROM visits'); db.commit(); db.close()
 def test_health_and_crud(self):
  self.assertEqual(self.client.get('/api/health').status_code,200)
  r=self.client.post('/api/visits',json={'place':'Cubbon Park','category':'Park','at':'2026-12-27T09:00:00+05:30','lat':12.9763,'lng':77.5929,'duration':45,'notes':'test'}); self.assertEqual(r.status_code,201); vid=r.json['visit']['id']
  self.assertEqual(len(self.client.get('/api/history').json['history']),1)
  self.assertEqual(self.client.put('/api/visits/'+vid,json={'place':'Lalbagh','category':'Park','at':'2026-12-27T10:00:00+05:30'}).status_code,200)
  self.assertEqual(self.client.delete('/api/visits/'+vid).status_code,200)
  self.assertEqual(len(self.client.get('/api/history').json['history']),0)
 def test_validation_and_not_found(self):
  self.assertEqual(self.client.post('/api/visits',json={'place':''}).status_code,400)
  self.assertEqual(self.client.post('/api/visits',json={'place':'Somewhere','at':'bad-date'}).status_code,400)
  self.assertEqual(self.client.post('/api/visits',json={'place':'x','lat':91,'lng':0}).status_code,400)
  self.assertEqual(self.client.delete('/api/visits/missing').status_code,404)
 def test_seed_repeat_safe_and_preserves_personal_data(self):
  db=app.connect(); db.execute("INSERT INTO visits(id,place,category,at) VALUES('personal','My place','Personal','2026-01-01T10:00:00+05:30')"); db.commit()
  first=seed_test_visits.seed_database(db); count1=db.execute('SELECT COUNT(*) FROM visits').fetchone()[0]
  second=seed_test_visits.seed_database(db); count2=db.execute('SELECT COUNT(*) FROM visits').fetchone()[0]
  self.assertEqual(first,(24,0)); self.assertEqual(second,(0,24)); self.assertEqual(count1,count2)
  self.assertEqual(db.execute("SELECT COUNT(*) FROM visits WHERE id='personal'").fetchone()[0],1); db.close()
 def test_sync_analytics_recommendations_and_clear(self):
  self.assertEqual(self.client.post('/api/sync',json={'history':'bad'}).status_code,400)
  sync=self.client.post('/api/sync',json={'history':[{'id':'legacy-1','place':'BMS College of Engineering','category':'Education','at':'2026-11-01T09:00:00+05:30','lat':12.94152,'lng':77.56591}]})
  self.assertEqual(sync.status_code,200)
  analytics=self.client.get('/api/analytics'); self.assertEqual(analytics.status_code,200); self.assertEqual(analytics.json['total_visits'],1)
  rec=self.client.post('/api/recommendations',json={'location':[12.94152,77.56591],'top_k':3}); self.assertEqual(rec.status_code,200)
  self.assertEqual(self.client.delete('/api/history').status_code,200)
  self.assertEqual(self.client.get('/api/history').json['history'],[])
 def test_models_chronological_and_predictions(self):
  seq=seed_test_visits.SEQUENCE
  places=seed_test_visits.PLACES
  for i,idx in enumerate(seq):
   n,c,lat,lng=places[idx]; self.client.post('/api/visits',json={'place':n,'category':c,'at':f'2026-11-{3+i//2:02d}T{8+(i%2)*5:02d}:00:00+05:30','lat':lat,'lng':lng})
  m=self.client.get('/api/models').json; self.assertEqual(m['evaluation']['split']['training'],19); self.assertEqual(m['evaluation']['split']['testing'],5)
  self.assertEqual(m['evaluation']['random_forest']['status'],'evaluated'); self.assertEqual(m['evaluation']['markov_chain']['status'],'evaluated')
  p=self.client.post('/api/predict',json={'location':[12.9415,77.5659],'top_k':3,'at':'2026-12-28T17:00:00+05:30'}); self.assertEqual(p.status_code,200); self.assertTrue(p.json['models']['random_forest']['trained']); self.assertTrue(p.json['models']['markov_chain']['trained'])
if __name__=='__main__': unittest.main()
