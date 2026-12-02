"""Export labeled repeatable RAG traces using ONLY temporary data and mocked model calls."""
import json
from pathlib import Path
import sys
import tempfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app import models,local_hotels as local,chatbot


def run(output):
    fixture=json.loads((Path(__file__).resolve().parents[2]/'docs/assignment2-part2/fixtures.json').read_text())
    evidence={'label':'MOCK MODEL + SYNTHETIC DATA ONLY. No live OpenAI calls.','cases':{}}
    with tempfile.TemporaryDirectory() as temp:
        db=str(Path(temp)/'fixture.sqlite3');models.initialize(db);local.initialize(db)
        for hotel in fixture['hotels']:local.save(hotel,fixture['center'],db)
        for case in ['success','no_match','disallowed']:
            calls=[]
            def llm(instructions,payload,schema,name):
                calls.append(name)
                if name=='hotel_query':value=fixture[case+'_plan']
                else:
                    records=payload['grounding_records']
                    value={'status':'answer' if records else 'no_matches','summary':'MOCK MODEL: simulated course fixture only.',
                           'recommendations':[{'hotel_id':r['hotel_id'],'reason':'Matches the synthetic fixture query.'} for r in records]}
                return value,{'response_id':'mock-'+name,'model':'mock-not-openai'}
            before=local.saved_ids(db)
            try: result=chatbot.ask('Fixture question: '+case,db,llm)
            except chatbot.ChatError as error:result={'code':error.code,'message':error.message,'trace':error.trace}
            assert local.saved_ids(db)==before
            evidence['cases'][case]={'model_calls':calls,'database_unchanged':True,'result':result}
    Path(output).write_text(json.dumps(evidence,indent=2))
    print('Exported three labeled mock traces; disallowed query left database unchanged.')

if __name__=='__main__':run(sys.argv[1])
