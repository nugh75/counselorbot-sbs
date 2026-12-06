import json,httpx,re,collections
rows=[json.loads(l.replace('\\\\','\\')) for l in open('readings.jsonl')]
seen=set(); msgs=[]
for r in rows:
    u=(r['u'] or '').strip()
    if u and u[:60] not in seen: seen.add(u[:60]); msgs.append((u,r['r']['reading']))
Q={
 "rush":{"type":"noul","instructions":"Does `student_message` ask to go faster, skip the current part, or how much is left before the end?"},
 "subject":{"type":"noul","instructions":"Does `student_message` ask the counselor to solve, draw or explain a school exercise or subject content (for example a chemistry drawing, a maths formula, a history date), instead of talking about how the student studies?"},
 "progress":{"type":"noul","instructions":"Does the student in `student_message` report something that went well, a result they achieved, or a strategy they tried that worked?"},
 "distress2":{"type":"noul","instructions":{"question":"Does the student in `student_message` say they currently feel bad: anxious, afraid, stupid, sad, ashamed or overwhelmed?","does_not_count":["positive feelings such as relieved, understood, ready, curious, grateful","polite apologies like 'scusa se chiedo' with no negative feeling"]}},
}
out=[]
for u,old in msgs:
    r=httpx.post('http://localhost:11434/v1/systemone',json={"model":"tev1:4b-q4_K_M","state":{"student_message":u},"questions":Q,"keep_alive":"5m"},timeout=60).json()['answers']
    out.append({"u":u,"old_distress":old.get('distress'),**{k:round(v['noul'],2) for k,v in r.items()}})
json.dump(out,open('try_q.json','w'),ensure_ascii=False,indent=1)
print(len(out))
