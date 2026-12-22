import json, glob, os
seen={}
files=glob.glob(os.path.expanduser("~/.claude/projects/**/*.jsonl"), recursive=True)
for p in files:
    for line in open(p,encoding="utf-8",errors="ignore"):
        try: d=json.loads(line); m=d["message"]; u=m["usage"]
        except Exception: continue
        seen[(m.get("id"),d.get("requestId"))]=u
K=[("Cache re-reads","cache_read_input_tokens"),("Cache writes","cache_creation_input_tokens"),("Fresh input","input_tokens"),("Output (answers)","output_tokens")]
s={n:sum(u.get(k,0) or 0 for u in seen.values()) for n,k in K}
T=sum(s.values())
print("MY CLAUDE CODE USAGE, from local logs\n")
print(f"Session files : {len(files):,}\nModel replies : {len(seen):,}\nTotal tokens  : {T:,}\n")
for n,v in s.items(): print(f"{n:<18}{v:>16,}{v/T*100:7.1f}%")
