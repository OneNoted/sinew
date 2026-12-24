import re,sys,math
rows=[];ev=[]
for l in open(sys.argv[1]):
    m=re.search(r'AT 0 (\S+) (\S+) (\S+) yaw=(\S+) keys=(\d+) us=(\d+)',l)
    if m: rows.append(tuple(map(float,m.groups())))
    else: ev.append((len(rows),l.strip()[:260]))
for t,n in ev: print(t,n)
s=[t for t,n in ev if 'started' in n]
if s:
    w=rows[s[0]:ev[-1][0]]
    d=sum(math.hypot(b[0]-a[0],b[2]-a[2]) for a,b in zip(w,w[1:])); turn=[abs((b[3]-a[3]+180)%360-180) for a,b in zip(w,w[1:])]
    us=sorted(r[5] for r in w); mv=sum(1 for r in w if r[4]>0)
    print('ticks',len(w),'dist %.1f'%d,'per moving tick %.3f'%(d/max(mv,1)),'deg per block %.1f'%(sum(turn)/max(d,1)),'us median',us[len(us)//2],'p95',us[int(len(us)*.95)],'max',us[-1])
