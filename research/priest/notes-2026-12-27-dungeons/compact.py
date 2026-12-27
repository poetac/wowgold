import subprocess,sys,re
out=subprocess.run(['python3','/tmp/work/dump.py']+sys.argv[1:],capture_output=True,text=True).stdout
cur=None
for line in out.splitlines():
    if line.startswith('## '):
        if cur: print(cur)
        m=re.match(r'## (.*?) \((\d+)\) L(\S+)\s+(\S*)\s*hp~(\d+) deaths (\d+)',line)
        cur=f"{m.group(1)} L{m.group(3)} hp{int(m.group(5))//1000}k d{m.group(6)}:"
    else:
        m=re.match(r'\s+(\d+) (.*?) \[(\d+)\] (\S*) ?(\S*) ::',line)
        if m: 
            tag='/'.join(x for x in (m.group(4),m.group(5)) if x)
            cur+=f" {m.group(2)}x{m.group(1)}"+(f"[{tag}]" if tag else '')+";"
print(cur)
