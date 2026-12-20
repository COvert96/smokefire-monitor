"""Plot a Weber GraphData.csv export using only the Python standard library."""
import csv
from datetime import datetime
from pathlib import Path
from xml.etree import ElementTree as ET

with open('GraphData.csv', encoding='utf-8-sig') as f:
    rows = [(datetime.strptime(r[0].rsplit(' ', 1)[0], '%d/%m/%Y, %H:%M:%S'), r)
            for r in list(csv.reader(f))[1:]]
start = rows[0][0]
def x(t):
    return 78 + (t-start).total_seconds()*830/(rows[-1][0]-start).total_seconds()

svg = ET.Element('svg', xmlns='http://www.w3.org/2000/svg', viewBox='0 0 960 620',
                 width='960', height='620', style='background:white;font:15px sans-serif;fill:#25364b')
def label(a,b,s,**attrs):
    ET.SubElement(svg,'text',x=str(a),y=str(b),**attrs).text=s

label(32,34,'SmokeFire EX6   /   20 December 2026   ·   CET',style='font:bold 21px sans-serif')
label(78,74,'Chamber  °C')
label(78,325,'Socket 1  °C',fill='#ac4800')
label(212,325,'Socket 2  °C',fill='#00756f')
for top,lo,hi,step,series in [(90,0,180,45,[(1,'#365ca7')]),(345,15,35,5,[(3,'#ac4800'),(4,'#00756f')])]:
    def y(v):
        return top+180*(hi-v)/(hi-lo)
    for v in range(lo,hi+1,step):
        label(39,y(v)+5,str(v))
        ET.SubElement(svg,'path',d=f'M78 {y(v)}h830',stroke='#dde4ea')
    for col,color in series:
        last=None
        path=[]
        for t,r in rows:
            if r[col]:
                op='M' if last is None or (t-last).total_seconds()>30 else 'L'
                path.append(f'{op}{x(t):.1f} {y(float(r[col])):.1f}')
                last=t
        ET.SubElement(svg,'path',d=' '.join(path),stroke=color,fill='none',style='stroke-width:2.5')
for (a,_),(b,_) in zip(rows,rows[1:]):
    if (b-a).total_seconds()>30:
        for top in (90,345):
            ET.SubElement(svg,'rect',x=str(x(a)),y=str(top),width=str(x(b)-x(a)),height='180',fill='#718197',opacity='.16')
for m in range(40,134,10):
    t=start.replace(hour=10+m//60,minute=m%60,second=0)
    label(x(t)-19,555,t.strftime('%H:%M'))
label(78,596,'Shaded areas indicate gaps over 30 seconds. No temperatures were interpolated across them.')
ET.ElementTree(svg).write('cook.svg',encoding='utf-8')
