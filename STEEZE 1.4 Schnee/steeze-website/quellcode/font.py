# STEEZE Brush: narrower, heavier cut made from "Protest Revolution" (SIL Open Font License 1.1)
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.merge import Merger
import pyclipper,sys
d='/tmp/ft/node_modules/@fontsource/protest-revolution/files/protest-revolution-latin-400-normal.woff2'
SX,OF,TR=float(sys.argv[1]),float(sys.argv[2]),float(sys.argv[3])
f=TTFont(d);f.flavor=None;gs=f.getGlyphSet();U=f['head'].unitsPerEm;of=OF*U/1000;out={}
for n in f.getGlyphOrder():
    p=DecomposingRecordingPen(gs);gs[n].draw(p);C=[];c=[]
    for op,a in p.value:
        if op=='moveTo':c=[a[0]]
        elif op=='lineTo':c.append(a[0])
        elif op=='qCurveTo':
            q=list(a);s=c[-1] if c else None
            if q[-1] is None:
                o=q[:-1];st=((o[-1][0]+o[0][0])/2,(o[-1][1]+o[0][1])/2);c=[st];s=st;q=o+[st]
            for i in range(len(q)-1):
                k=q[i];e=q[i+1] if i==len(q)-2 else ((q[i][0]+q[i+1][0])/2,(q[i][1]+q[i+1][1])/2)
                m=max(abs(s[0]-2*k[0]+e[0]),abs(s[1]-2*k[1]+e[1]));N=1 if m<3 else 2 if m<14 else 4
                for j in range(1,N+1):t=j/N;c.append(((1-t)**2*s[0]+2*t*(1-t)*k[0]+t*t*e[0],(1-t)**2*s[1]+2*t*(1-t)*k[1]+t*t*e[1]))
                s=e
        elif op=='curveTo':
            s=c[-1];b1,b2,e=a
            for j in range(1,6):t=j/5;c.append(tuple((1-t)**3*s[i]+3*t*(1-t)**2*b1[i]+3*t*t*(1-t)*b2[i]+t**3*e[i] for i in (0,1)))
        elif op in('closePath','endPath'):
            if len(c)>2:C.append([(x*SX,y) for x,y in c])
    g=TTGlyphPen(None);w,_=f['hmtx'][n]
    if C:
        S=pyclipper.scale_to_clipper(C,64);S=pyclipper.SimplifyPolygons(S,pyclipper.PFT_NONZERO);o=pyclipper.PyclipperOffset(2,.25*64);o.AddPaths(S,pyclipper.JT_ROUND,pyclipper.ET_CLOSEDPOLYGON);R=o.Execute(of*64);R=pyclipper.CleanPolygons(R,1.6*64)
        for r in R:
            if len(r)<3:continue
            q=[(round(x/64+of+TR*U/2000),round(y/64)) for x,y in r][::-1];g.moveTo(q[0]);[g.lineTo(z) for z in q[1:]];g.closePath()
    out[n]=(g.glyph(),round(w*SX+2*of+TR*U/1000) if w else 0)
from fontTools.ttLib import newTable
for t in('CFF ','CFF2','VORG','fpgm','prep','cvt ','gasp','hdmx','GPOS','DSIG'): 
    if t in f: del f[t]
gl=newTable('glyf');gl.glyphs={};gl.glyphOrder=f.getGlyphOrder()
for n,(g,w) in out.items(): gl[n]=g
f['glyf']=gl;f['loca']=newTable('loca');f['head'].glyphDataFormat=0;f.sfntVersion='\0\1\0\0'
mx=f['maxp'];mx.tableVersion=0x00010000
for a in('maxZones','maxTwilightPoints','maxStorage','maxFunctionDefs','maxInstructionDefs','maxStackElements','maxSizeOfInstructions','maxComponentElements','maxPoints','maxContours','maxCompositePoints','maxCompositeContours','maxComponentDepth'): setattr(mx,a,1 if a=='maxZones' else 0)
for n,(g,w) in out.items(): g.recalcBounds(gl);f['hmtx'][n]=(w,getattr(g,'xMin',0) or 0)
for r in f['name'].names:
    if r.nameID in(1,3,4,6,16): r.string='STEEZE Brush' if r.nameID!=6 else 'STEEZEBrush'
f.flavor='woff2';f.save('pub/steeze.woff2');c=f.getBestCmap();print([ch for ch in 'äöüÄÖÜßéè–…·’„“×°0123456789+-→%' if ord(ch) not in c])
