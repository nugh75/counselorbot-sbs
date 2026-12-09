import json,httpx,glob,sys
B='docs/audit/conversazioni-simulate/modelli/'
sugg=json.load(open('sugg.json'))
by={}
for x in sugg: by.setdefault((x['q'],x['s']),[]).append(x['t'])
files=['gemma4_12b-off-lettura/qsa-local-interessato.json','gemma4_12b-off-lettura/qsa-local-in-difficolta.json','gemma4_12b-off-lettura/qsa-local-consigli-subito.json']
files+= [f.split('modelli/')[1] for f in sorted(glob.glob(B+'qwen3.8_latest/q*-local-confuso.json'))[:3]]
Q_TXT={"question":"The student sees `candidate` as a ready-made question to send next. Would sending it still be useful now, given `conversation` and the student's profile described there?",
 "counts":["it asks about something the counselor has not explained yet","it fits the student's profile or what the student said"],
 "does_not_count":["the counselor's last reply already answers it","the student already asked it in their own words","it is about a problem the profile shows the student does not have"]}
res=[]
for f in files:
    d=json.load(open(B+f)); tr=d['transcript']; ins=d['instrument']
    steps=[]
    for i,t in enumerate(tr):
        if t['role']=='assistant' and t.get('kind')=='reply' and (ins,t['step']) in by and t['step'] not in [s for s,_ in steps]:
            steps.append((t['step'],i))
    for step,i in steps[1:3]:
        cands=[c for c in by[(ins,step)] if not c.endswith('…')]
        if not cands: continue
        conv=[{"role":x['role'],"text":x['content'][:1800]} for x in tr[i-2:i+1]]
        out={}
        for model in ['d1','tev1:4b-q4_K_M']:
            qs={f"c{k}":{"type":"noul","instructions":Q_TXT} for k in range(len(cands))}
            # candidate must be in state: one request per candidate
            ps=[]
            for c in cands:
                r=httpx.post('http://localhost:11434/v1/systemone',json={"model":model,"state":{"conversation":conv,"candidate":c},"questions":{"useful":{"type":"noul","instructions":Q_TXT}},"keep_alive":"5m"},timeout=120).json()
                ps.append(round(r['answers']['useful']['noul'],2))
            out[model]=ps
        res.append({"file":f,"step":step,"cands":cands,"p":out,"student":tr[i-1]['content'][:300],"bot":tr[i]['content'][:1500],"starters":[c for c in by[(ins,step)] if c.endswith('…')]})
        print(f,step,out,flush=True)
json.dump(res,open('spike_sidebar.json','w'),ensure_ascii=False,indent=1)
