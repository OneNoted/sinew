import re,sys
f=[];cur=[]
for l in open(sys.argv[1]):
    m=re.search(r'CAM (\d+) (\S+)',l)
    if m: f.append((int(m.group(1)),float(m.group(2)),'c')); continue
    if ' AT 0 ' in l: f.append((0,0,'t'))
seq=[];last=None;out=[]
for x in f:
    if x[2]=='t':
        if cur: out.append(cur)
        cur=[]
    else:
        if last is not None: cur.append(round(abs((x[1]-last+180)%360-180),1))
        last=x[1]
big=[t for t in out if sum(t)>8 and len(t)>=3]
print('ticks with a turn over 8 degrees',len(big)); print(big[:14])
allc=[v for t in out for v in t]; print('largest step in one frame',max(allc), 'frames',len(allc)); 
import statistics
print('mean share of the largest frame in a turning tick',round(statistics.mean(max(t)/sum(t) for t in big),2) if big else None)
