import json, glob, os
B=[(1,10),(11,50),(51,100),(101,200),(201,10**9)]
sums=[[0,0] for _ in B]; sess=0
for p in glob.glob(os.path.expanduser("~/.claude/projects/**/*.jsonl"), recursive=True):
    seen={}; 
    for line in open(p,encoding="utf-8",errors="ignore"):
        try: d=json.loads(line); m=d["message"]; u=m["usage"]
        except Exception: continue
        if d.get("isSidechain") or d.get("type")!="assistant": continue
        seen[(m.get("id"),d.get("requestId"))]=(d.get("timestamp",""),u)
    r=sorted(seen.values(),key=lambda x:x[0])
    if not r: continue
    sess+=1
    for i,(t,u) in enumerate(r,1):
        c=(u.get("input_tokens",0) or 0)+(u.get("cache_read_input_tokens",0) or 0)+(u.get("cache_creation_input_tokens",0) or 0)
        for k,(a,b) in enumerate(B):
            if a<=i<=b: sums[k][0]+=c; sums[k][1]+=1
print(f"TOKENS READ PER REPLY, by step in session ({sess} sessions)\n")
base=sums[0][0]/max(sums[0][1],1)
for (a,b),(s,n) in zip(B,sums):
    if not n: continue
    avg=s/n; lab=f"{a}-{b}" if b<10**9 else f"{a}+"
    print(f"Step {lab:<9}{avg:>10,.0f} tokens   x{avg/base:4.1f}   ({n:,} replies)")
