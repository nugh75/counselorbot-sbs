import json,httpx,time
B='docs/audit/conversazioni-simulate/modelli/'
cases=json.load(open('calib_sidebar_ids.json'))
ANS={"question":"Does `counselor_reply` already answer `candidate`, so that asking it would get the same information again?","counts":["the reply explains the same point the candidate asks about"],"does_not_count":["the reply only mentions the topic without explaining it"]}
ASKED="Has the student already asked `candidate`, in their own words, in `student_message`?"
PICK="Which of these questions would this student most likely want to ask next, given `student_message` and `counselor_reply`?"
def post(model,state,q):
    t=time.monotonic()
    a=httpx.post('http://localhost:11434/v1/systemone',json={"model":model,"state":state,"questions":q,"keep_alive":"10m"},timeout=120).json()['answers']
    return a,(time.monotonic()-t)
for c in cases:
    tr=json.load(open(B+c['file']))['transcript']; c['student']=tr[c['i']-1]['content']; c['bot']=tr[c['i']]['content']
    dm={}
    for m in ['d1','tev1:4b-q4_K_M']:
        dm[m]={'answered':[],'asked':[],'pick':None,'ms':0}
        for q in c['cands']:
            a,s=post(m,{"counselor_reply":c['bot'][:3000],"candidate":q},{"a":{"type":"noul","instructions":ANS}}); dm[m]['answered'].append(round(a['a']['noul'],3)); dm[m]['ms']+=s
            a,s=post(m,{"student_message":c['student'][:1500],"candidate":q},{"a":{"type":"noul","instructions":ASKED}}); dm[m]['asked'].append(round(a['a']['noul'],3)); dm[m]['ms']+=s
        n=len(c['cands']); tot=[0]*n
        for order in [list(range(n)),list(range(n))[::-1]]:
            a,s=post(m,{"student_message":c['student'][:1500],"counselor_reply":c['bot'][:3000]},{"p":{"type":"choice","instructions":PICK,"criteria":{f"q{k}":c['cands'][j] for k,j in enumerate(order)}}}); dm[m]['ms']+=s
            for k,j in enumerate(order): tot[j]+=a['p']['probabilities'][f"q{k}"]/2
        dm[m]['pick']=[round(x,3) for x in tot]; dm[m]['ms']=round(dm[m]['ms']*1000)
    c['dm']=dm; print(c['ins'],c['step'],flush=True)
json.dump(cases,open('calib_sidebar_dm.json','w'),indent=1,ensure_ascii=False)
print('fatto')
