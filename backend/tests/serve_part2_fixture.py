"""Explicit mock-only UI harness on port 8001; temporary database, no model/API calls.
Use ZIP 02108. Questions containing 'no-match' or 'reject' select those failure fixtures.
"""
import json
import os
from pathlib import Path
import sys
import tempfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app import models,local_hotels,chatbot
from app.main import app
import uvicorn
fixture=json.loads((Path(__file__).resolve().parents[2]/'docs/assignment2-part2/fixtures.json').read_text())
real_ask=chatbot.ask


def mocked_ask(question):
    case='disallowed' if 'reject' in question.lower() else 'no_match' if 'no-match' in question.lower() else 'success'
    def llm(instructions,payload,schema,name):
        if name=='hotel_query':value=fixture[case+'_plan']
        else:
            records=payload['grounding_records']
            value={'status':'answer' if records else 'no_matches','summary':'MOCK MODEL ONLY — simulated test data; no live OpenAI call.',
                   'recommendations':[{'hotel_id':r['hotel_id'],'reason':'Matches the synthetic fixture query.'} for r in records]}
        return value,{'response_id':'mock-'+name,'model':'mock-not-openai'}
    return real_ask(question,llm=llm)

chatbot.ask=mocked_ask
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as temp:
        os.environ['QUIKTRIP_DB']=str(Path(temp)/'fixture.sqlite3')
        models.initialize();local_hotels.initialize()
        for hotel in fixture['hotels']:local_hotels.save(hotel,fixture['center'])
        print('EXPLICIT MOCK MODEL HARNESS — NO LIVE CALLS; TEMPORARY DATA ONLY')
        uvicorn.run(app,host='127.0.0.1',port=8001)
