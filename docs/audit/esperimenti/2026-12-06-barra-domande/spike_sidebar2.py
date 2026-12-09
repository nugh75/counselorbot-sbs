import json,httpx
res=json.load(open('spike_sidebar.json'))
ANS={"question":"Does `counselor_reply` already answer `candidate`, so that asking it would get the same information again?","counts":["the reply explains the same point the candidate asks about"],"does_not_count":["the reply only mentions the topic without explaining it"]}
ASKED="Has the student already asked `candidate`, in their own words, in `student_message`?"
PICK="Which of these questions would this student most likely want to ask next, given `student_message` and `counselor_reply`?"
def post(model,state,q):
    return httpx.post('http://localhost:11434/v1/systemone',json={"model":model,"state":state,"questions":q,"keep_alive":"5m"},timeout=120).json()['answers']
for r in res:
    m='d1'
    r['answered']=[round(post(m,{"counselor_reply":r['bot'],"candidate":c},{"a":{"type":"noul","instructions":ANS}})['a']['noul'],2) for c in r['cands']]
    r['asked']=[round(post('tev1:4b-q4_K_M',{"student_message":r['student'],"candidate":c},{"a":{"type":"noul","instructions":ASKED}})['a']['noul'],2) for c in r['cands']]
    a=post('tev1:4b-q4_K_M',{"student_message":r['student'],"counselor_reply":r['bot']},{"p":{"type":"choice","instructions":PICK,"criteria":{f"q{k}":c for k,c in enumerate(r["cands"])}}})['p']
    r['pick']=a.get('probabilities')
    print(r['file'].split('/')[-1],r['step'],'answered',r['answered'],'asked',r['asked'],'pick',r['pick'],flush=True)
json.dump(res,open('spike_sidebar2.json','w'),ensure_ascii=False,indent=1)
