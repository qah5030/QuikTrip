"""Temporary databases + labeled model mocks; no provider quota consumed."""
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from app import models, local_hotels as local, chatbot as chat

CENTER={'zip':'02108','label':'SYNTHETIC test ZIP','latitude':42.36,'longitude':-71.06}
HOTEL={'place_id':'fixture-a','name':'Fixture hotel A','address':None,'latitude':42.361,'longitude':-71.061}

def plan(sql='SELECT hotel_id FROM saved_hotels LIMIT 30',start=None,end=None,rooms=1):
    return {'sql':sql,'check_in':start,'check_out':end,'rooms_required':rooms,'reason':'Mock plan'}

class LocalAndChatTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.path=str(Path(self.temp.name)/'test.sqlite3')
        models.initialize(self.path);local.initialize(self.path)
        with models.connect(self.path) as db:
            self.original={t:[tuple(r) for r in db.execute('SELECT * FROM '+t)] for t in ['hotels','trips','users','bookings']}
        local.save(HOTEL,CENTER,self.path)
    def tearDown(self):self.temp.cleanup()
    def test_additive_migration_and_process_restart(self):
        subprocess.run([sys.executable,'-c','from app import models,local_hotels; import sys; models.initialize(sys.argv[1]); local_hotels.initialize(sys.argv[1])',self.path],check=True)
        self.assertEqual(local.saved_ids(self.path),['fixture-a'])
        with models.connect(self.path) as db:
            for t,rows in self.original.items():self.assertEqual([tuple(r) for r in db.execute('SELECT * FROM '+t)],rows)
            self.assertEqual(db.execute('PRAGMA foreign_key_check').fetchall(),[])
    def test_duplicate_preserves_edited_rates_and_snapshot(self):
        with models.connect(self.path) as db:db.execute("UPDATE demo_hotel_nights SET nightly_rate_cents=500,rooms_available=10 WHERE stay_date='2026-10-10'")
        local.save({**HOTEL,'name':'Changed provider response'},CENTER,self.path)
        hotels=local.search('02108',self.path)['hotels']
        self.assertEqual(len(hotels),1);self.assertEqual(hotels[0]['name'],'Fixture hotel A')
        self.assertEqual(len(hotels[0]['nights']),5);self.assertEqual(hotels[0]['nights'][0]['nightly_rate_cents'],500)
        self.assertEqual(hotels[0]['nights'][0]['rooms_available'],10)
    def test_remove_cascades_and_preserves_other_records(self):
        local.save({**HOTEL,'place_id':'fixture-b'},CENTER,self.path);local.remove('fixture-a',self.path)
        with models.connect(self.path) as db:
            for t in ['demo_hotel_nights','saved_hotel_zips']:
                self.assertEqual(db.execute('SELECT count(*) FROM '+t+' WHERE hotel_id=?',('fixture-a',)).fetchone()[0],0)
            self.assertEqual(db.execute("SELECT count(*) FROM demo_hotel_nights WHERE hotel_id='fixture-b'").fetchone()[0],5)
    def test_empty_invalid_and_outside_radius(self):
        self.assertEqual(local.search('10001',self.path)['hotels'],[])
        with self.assertRaises(ValueError):local.search('2108',self.path)
        with self.assertRaises(ValueError):local.save({**HOTEL,'latitude':0},CENTER,self.path)
    def test_foreign_key_integer_and_nonnegative_constraints(self):
        for sql in ["INSERT INTO demo_hotel_nights VALUES ('missing','2026-10-10',10000,20)",
                    'UPDATE demo_hotel_nights SET rooms_available=-1','UPDATE demo_hotel_nights SET nightly_rate_cents=1.5']:
            with self.assertRaises(sqlite3.IntegrityError),models.connect(self.path) as db:db.execute(sql)
    def test_grouped_select(self):
        sql="""SELECT h.hotel_id,SUM(n.nightly_rate_cents) AS total FROM saved_hotels h
        JOIN demo_hotel_nights n ON n.hotel_id=h.hotel_id WHERE n.stay_date>='2026-10-10' AND n.stay_date<'2026-10-12'
        GROUP BY h.hotel_id HAVING COUNT(DISTINCT n.stay_date)=2 AND MIN(n.rooms_available)>=1 LIMIT 30"""
        rows,truncated=chat.execute_checked(sql,self.path)
        self.assertEqual(rows,[{'hotel_id':'fixture-a','total':20000}]);self.assertFalse(truncated)
    def test_disallowed_sql_cannot_mutate_or_read_original_tables(self):
        attacks=['DELETE FROM saved_hotels','UPDATE demo_hotel_nights SET rooms_available=0','DROP TABLE saved_hotels',
                 'PRAGMA table_info(saved_hotels)',"ATTACH DATABASE '/tmp/other.db' AS other",'SELECT * FROM users',
                 'SELECT * FROM sqlite_master',"SELECT load_extension('evil') AS hotel_id",'SELECT hotel_id FROM saved_hotels; DELETE FROM saved_hotels',
                 'WITH RECURSIVE x AS (SELECT 1) SELECT * FROM x','SELECT hotel_id FROM saved_hotels -- comment',
                 'SELECT randomblob(100000000) AS hotel_id FROM saved_hotels']
        for sql in attacks:
            with self.subTest(sql=sql),self.assertRaises(chat.ChatError):chat.execute_checked(sql,self.path)
        self.assertEqual(local.saved_ids(self.path),['fixture-a'])
        with models.connect(self.path) as db:
            for t,rows in self.original.items():self.assertEqual([tuple(r) for r in db.execute('SELECT * FROM '+t)],rows)
            self.assertEqual(db.execute('SELECT count(*) FROM demo_hotel_nights').fetchone()[0],5)
    def test_checkout_excluded_and_multiple_room_total(self):
        records,excluded=chat.canonical_records([{'hotel_id':'fixture-a'}],plan(start='2026-10-10',end='2026-10-12',rooms=2),self.path)
        self.assertEqual(records[0]['total_cost_cents'],40000)
        self.assertEqual([n['stay_date'] for n in records[0]['nights']],['2026-10-10','2026-10-11'])
        self.assertEqual(excluded,0)
    def test_missing_or_unavailable_nights_excluded(self):
        for sql in ["DELETE FROM demo_hotel_nights WHERE stay_date='2026-10-11'",
                    "UPDATE demo_hotel_nights SET rooms_available=0 WHERE stay_date='2026-10-10'"]:
            with models.connect(self.path) as db:db.execute(sql)
            self.assertEqual(chat.canonical_records([{'hotel_id':'fixture-a'}],plan(start='2026-10-10',end='2026-10-12'),self.path),([],1))
    def test_invalid_dates_rejected(self):
        for start,end in [('2026-10-12','2026-10-10'),('bad','2026-10-12'),('2026-10-10',None)]:
            with self.assertRaises(chat.ChatError):chat.canonical_records([],plan(start=start,end=end),self.path)
    def fake_llm(self,proposal=None,answer=None):
        self.calls=[]
        def call(instructions,payload,schema,name):
            self.calls.append((name,payload))
            if name=='hotel_query':return proposal or plan(),{'response_id':'mock-plan','model':'mock'}
            return answer or {'status':'answer','summary':'Simulated course data only.','recommendations':[{'hotel_id':'fixture-a','reason':'Matches local records.'}]},{'response_id':'mock-answer','model':'mock'}
        return call
    def test_two_requests_ground_second_request(self):
        result=chat.ask('Show saved hotels',self.path,self.fake_llm())
        self.assertEqual(len(self.calls),2);self.assertIn('schema',self.calls[0][1])
        self.assertEqual(self.calls[1][1]['grounding_records'][0]['hotel_id'],'fixture-a')
        self.assertTrue(result['trace']['query_validated'])
    def test_no_matches_still_uses_second_model_request(self):
        answer={'status':'no_matches','summary':'No matching saved records.','recommendations':[]}
        result=chat.ask('No matching hotels',self.path,self.fake_llm(plan('SELECT hotel_id FROM saved_hotels WHERE 0 LIMIT 30'),answer))
        self.assertEqual(len(self.calls),2);self.assertEqual(result['records'],[]);self.assertEqual(result['answer']['status'],'no_matches')
    def test_malicious_model_query_stops_before_second_call(self):
        with self.assertRaises(chat.ChatError) as error:chat.ask('Delete hotels',self.path,self.fake_llm(plan('DELETE FROM saved_hotels')))
        self.assertEqual(error.exception.code,'query_rejected');self.assertEqual(len(self.calls),1)
        self.assertEqual(local.saved_ids(self.path),['fixture-a'])
    def test_unknown_recommendation_rejected(self):
        with self.assertRaises(chat.ChatError) as error:
            chat.ask('Hotels?',self.path,self.fake_llm(answer={'status':'answer','summary':'Invented','recommendations':[{'hotel_id':'made-up','reason':'Bad'}]}))
        self.assertEqual(error.exception.code,'ungrounded_answer')


class ModelTransportTests(unittest.TestCase):
    def test_missing_key_is_explicit(self):
        from unittest.mock import patch
        with patch.object(chat.config,'setting',return_value=''),self.assertRaises(chat.ChatError) as error:
            chat.model_json('test',{},chat.PLAN_SCHEMA,'test')
        self.assertEqual(error.exception.code,'not_configured')

    def test_rate_limit_offline_and_refusal_are_failures(self):
        from unittest.mock import patch
        from urllib.error import HTTPError,URLError
        import io
        def setting(name,default=''):return 'fake-test-key' if name=='OPENAI_API_KEY' else default
        with patch.object(chat.config,'setting',side_effect=setting):
            for failure in [HTTPError('url',429,'quota',{},None),URLError('offline'),TimeoutError()]:
                with patch.object(chat,'urlopen',side_effect=failure),self.assertRaises(chat.ChatError) as error:
                    chat.model_json('test',{},chat.PLAN_SCHEMA,'test')
                self.assertNotIn('fake-test-key',str(error.exception))
            for payload in [b'{"status":"incomplete"}',b'{"status":"completed","output":[{"type":"message","content":[{"type":"refusal"}]}]}',b'not-json']:
                with patch.object(chat,'urlopen',return_value=io.BytesIO(payload)),self.assertRaises(chat.ChatError):
                    chat.model_json('test',{},chat.PLAN_SCHEMA,'test')

    def test_billing_quota_distinct_from_temporary_rate_limit(self):
        from unittest.mock import patch
        from urllib.error import HTTPError
        import io,json
        def setting(name,default=''):return 'fake-key' if name=='OPENAI_API_KEY' else default
        with patch.object(chat.config,'setting',side_effect=setting):
            for code in ['credit_balance_exhausted','insufficient_quota','project_spend_limit_exceeded']:
                failure=HTTPError('url',429,'quota',{},io.BytesIO(json.dumps({'error':{'code':code,'type':'insufficient_quota'}}).encode()))
                with patch.object(chat,'urlopen',side_effect=failure),self.assertRaises(chat.ChatError) as error:
                    chat.model_json('test',{},chat.PLAN_SCHEMA,'test')
                self.assertEqual(error.exception.code,'model_quota')
                self.assertEqual(error.exception.provider_code,code)

    def test_openrouter_free_model_body_and_separate_key(self):
        from unittest.mock import patch
        import io,json
        settings={'LLM_PROVIDER':'openrouter','OPENROUTER_API_KEY':'router-fake-key',
                  'OPENAI_API_KEY':'openai-key-must-never-be-sent','OPENROUTER_MODEL':chat.DEFAULT_OPENROUTER_MODEL}
        def setting(name,default=''):return settings.get(name,default)
        response={'id':'mock-router-response','model':chat.DEFAULT_OPENROUTER_MODEL,'choices':[{'finish_reason':'stop','message':{'content':json.dumps(plan())}}],'usage':{'total_tokens':10}}
        with patch.object(chat.config,'setting',side_effect=setting),patch.object(chat,'urlopen',return_value=io.BytesIO(json.dumps(response).encode())) as send:
            result,meta=chat.model_json('instructions',{'question':'fixture'},chat.PLAN_SCHEMA,'hotel_query')
        request=send.call_args.args[0];body=json.loads(request.data)
        self.assertEqual(request.full_url,'https://openrouter.ai/api/v1/chat/completions')
        self.assertEqual(request.get_header('Authorization'),'Bearer router-fake-key')
        self.assertNotIn('openai-key-must-never-be-sent',request.data.decode())
        self.assertTrue(body['model'].endswith(':free'));self.assertTrue(body['provider']['require_parameters'])
        self.assertEqual(body['response_format']['type'],'json_schema')
        self.assertEqual(result['sql'],plan()['sql']);self.assertEqual(meta['response_id'],'mock-router-response')

    def test_openrouter_cannot_silently_use_paid_model(self):
        from unittest.mock import patch
        settings={'LLM_PROVIDER':'openrouter','OPENROUTER_API_KEY':'router-fake-key','OPENROUTER_MODEL':'paid/model'}
        with patch.object(chat.config,'setting',side_effect=lambda n,default='':settings.get(n,default)),patch.object(chat,'urlopen') as send,self.assertRaises(chat.ChatError):
            chat.model_json('test',{},chat.PLAN_SCHEMA,'test')
        send.assert_not_called()
