"""Generate native, uncompressed diagrams.net pages and matching standalone SVGs."""
import xml.etree.ElementTree as E
from pathlib import Path
from PIL import ImageFont
mx=E.Element('mxfile',host='app.diagrams.net',compressed='false')
navy='#112D46';teal='#00695F';blue='#23578D';muted='#415A70';amber='#8D4A0F'
white='#FFFFFF';bg='#F3F7F9'
def elem(node,kind,**vals):return E.SubElement(node,kind,{k:str(v) for k,v in vals.items()})
def page(name,file,title,subtitle):
    global g,svg,seq,boxes,filename
    filename=file;boxes={};seq=1
    diag=elem(mx,'diagram',name=name,id=file)
    g=elem(elem(diag,'mxGraphModel',page=1,pageWidth=1440,pageHeight=900,grid=1,gridSize=10,background=bg),'root')
    elem(g,'mxCell',id='0');elem(g,'mxCell',id='1',parent='0')
    svg=E.Element('svg',xmlns='http://www.w3.org/2000/svg',width='1440',height='900',viewBox='0 0 1440 900')
    elem(svg,'rect',width=1440,height=900,fill=bg)
    text(50,26,1330,28,'BITSIEVE    /    NMP DESIGN REVIEW                                        '+name.upper(),17,teal,1)
    text(50,65,1340,52,title,36,navy,1)
    text(50,123,1340,35,subtitle,20,muted)
def cell(x,y,w,h,label,style):
    global seq
    seq+=1
    c=elem(g,'mxCell',id=seq,value=label,style=style,vertex=1,parent=1)
    elem(c,'mxGeometry',x=x,y=y,width=w,height=h,**{'as':'geometry'})
    boxes[seq]=(x,y,w,h)
    return seq
def text(x,y,w,h,s,size,col=navy,b=0,align='left'):
    cell(x,y,w,h,s,f'text;html=0;strokeColor=none;fillColor=none;align={align};verticalAlign=middle;fontFamily=DejaVu Sans;fontStyle={b};fontSize={size};fontColor={col};')
    label(x,y,w,h,s,size,col,b,align)
def label(x,y,w,h,s,size,col,b,align):
    font=ImageFont.truetype('DejaVuSans'+('-Bold' if b else '')+'.ttf',size)
    lines=s.split('\n')
    for i,line in enumerate(lines):
        assert font.getlength(line)<=w-2,(line,font.getlength(line),w)
        elem(svg,'text',x=x+(w/2 if align=='center' else 2),y=y+h/2+.34*size+(i-(len(lines)-1)/2)*size*1.28,fill=col,**{'font-weight':700 if b else 400,'font-size':size,'font-family':'DejaVu Sans','text-anchor':'middle' if align=='center' else 'start'}).text=line
def box(x,y,w,h,s,fc=white,col=navy,size=18,b=0):
    i=cell(x,y,w,h,s,f'rounded=1;arcSize=9;whiteSpace=wrap;html=0;align=center;verticalAlign=middle;fontFamily=DejaVu Sans;fontStyle={b};fontSize={size};fontColor={col};strokeWidth=2;strokeColor={col if fc==white else fc};fillColor={fc};')
    elem(svg,'rect',x=x,y=y,width=w,height=h,rx=9,fill=fc,stroke=col if fc==white else fc,**{'stroke-width':2})
    label(x,y,w,h,s,size,col,b,'center')
    return i
def edge(a,b,c=muted):
    global seq
    x,y,w,h=boxes[a];X,Y,W,H=boxes[b]
    if x+w/2==X+W/2:
        u=.5;v=int(Y>y)
    else:
        assert y+h/2==Y+H/2
        u=int(X>x);v=.5
    seq+=1
    l=elem(g,'mxCell',id=seq,source=a,target=b,parent=1,edge=1,style=f'edgeStyle=orthogonalEdgeStyle;rounded=0;endArrow=block;endFill=1;strokeColor={c};strokeWidth=3;exitX={u};exitY={v};entryX={1-u};entryY={1-v};')
    elem(l,'mxGeometry',relative=1,**{'as':'geometry'})
    x+=w*u;y+=h*v;X+=W*(1-u);Y+=H*(1-v)
    dx=2*u-1;dy=2*v-1
    elem(svg,'line',x1=x,y1=y,x2=X-8*dx,y2=Y-8*dy,stroke=c,**{'stroke-width':3})
    elem(svg,'polygon',points=f'{X},{Y} {X-12*dx+6*dy},{Y-12*dy+6*dx} {X-12*dx-6*dy},{Y-12*dy-6*dx}',fill=c)
def save():
    E.ElementTree(svg).write(filename+'.svg',encoding='utf-8',xml_declaration=True)
page('01   Placement','placement','Which bytes cross the host link?','Matched N4.0 decode scenario   /   4,096 positions   /   one active cluster   /   9.6 GB/s payload')
for x,w,t in [(50,330,'HOST'),(440,260,'LINK'),(760,330,'MEMORY ENDPOINT'),(1150,240,'SHARED DDR4')]:
    text(x,180,w,28,t,16,muted,1,'center')
for y,col,name,desc,words in [
(273,blue,'A    Host execution','67.011 ms', ['Vector operations\nPlan + compute + reduce','Selected lines to host\n620,206,528 B','Gather sequencer\nC12 admission','620,020,736 B\nforeground']),
(541,teal,'B    Near-memory execution','60.404 ms',['Vector operations\nSend x and commands','Compact results\n1,949,120 B total','Plan + gather + compute\nReduce + greedy winner','620,020,736 B\nforeground'])]:
    text(50,y-50,1000,36,name+'     /     '+desc,22,col,1)
    blocks=[box(x,y,w,110,t,col if i==(0 if col==blue else 2) else white,white if i==(0 if col==blue else 2) else col,18,int(i==(0 if col==blue else 2))) for i,((x,w),t) in enumerate(zip([(50,330),(440,260),(760,330),(1150,240)],words))]
    for i in (3,2,1):edge(blocks[i],blocks[i-1],col)
    text(50,y+119,1340,35,('Host sends the selection plan. The endpoint returns selected weights, scales and KV data.' if col==blue else 'Host sends activations and queries. The endpoint returns packed projections, attention vectors and one winning ID.'),18,muted)
box(50,746,1340,108,'Arrows show the read and return path. Link totals include both directions. Both scenarios include KV append.\nKV260 would emulate the boundary in PL. The PS controller still serves external DDR. No in-DRAM arithmetic.',navy,white,19)
save()
page('02   Datapath','datapath','Four slices share a bounded memory interface','Projection and greedy-head path   /   240 MHz assumed   /   one cycle equals five DDR controller ticks')
words=[
['01   Command gate','02   Activation plan','03   Address issue','04   DDR service'],
['08   Group banks','07   Pair decoder','06   Two input slots','05   Ordered return'],
['09   Scale and drain','10   Tile reduction','11   Result staging','12   Commit']]
notes=[
['Validate descriptor\nand image bounds','Tier counts and runs\n4,128 × 32 bits','XOR pages, RR bursts\n12 foreground lines','256 B burst\n4 × 64 B reads'],
['2 × 1,024 × 22 bits\n32 banks per copy','32 rows per cycle\n32 cycles per pair','2 × 512 B per slice\nP0 + P1 or R0 + R1','8 burst slots per slice\n4-line FIFO per slice'],
['4 rows per cycle\n36-bit partial sums','4 slices to 4 rows\n260 cycles per tile','Pack 4 × 36 bits\nor rank scaled logits','Drain, report status\nthen release storage']]
grid=[]
for j,y in enumerate((217,414,611)):
    text(405 if j==2 else 50,y-38,900,30,['COMMAND AND MEMORY     →','REPLICATED FOUR TIMES     ←','DRAIN AND RETURN     →'][j],16,[blue,teal,muted][j],1)
    row=[]
    for k,x in enumerate((50,405,760,1115)):
        c=[blue,teal,navy][j]
        row.append(box(x,y,275,116,words[j][k]+'\n'+notes[j][k],c if j==1 else white,white if j==1 else c,18))
    grid.append(row)
    for i in range(3):edge(row[i+1],row[i],teal) if j==1 else edge(row[i],row[i+1])
edge(grid[0][3],grid[1][3]);edge(grid[1][0],grid[2][0])
box(50,770,1340,88,'Full slots stop FIFO consumption. Outstanding bursts retain their credits until the last response is forwarded.\nAn error stops new work. Drain accepted transfers and discard all output before changing mode.',navy,white,18)
save()
page('03   Ownership','ownership','When can a command release its storage?','One command owns the active scratch regions. Release requires both compute and transport retirement.')
for j,(y,col,items) in enumerate([
(240,blue,['Validate command\nCheck layout and bounds','Load inputs\nBuild or receive plan','Issue and consume\nTrack every tagged read','Finish reductions\nHold result locally']),
(468,teal,['Change mode\nInvalidate old ownership','Return status\nCommit only on success','Pack result or ID\nHold until accepted','Wait for all reads\nand drains to complete'])]):
    row=[box(x,y,275,112,t,white,col,18) for x,t in zip((50,405,760,1115),items)]
    for i in range(3):edge(row[i],row[i+1],col) if not j else edge(row[i+1],row[i],col)
    if not j:top=row
    else:edge(top[-1],row[-1])
text(50,189,1000,34,'SUCCESS PATH     /     Command → memory → compute',18,blue,1)
text(50,405,1000,34,'RETIREMENT     /     Storage remains live while the receiver stalls',18,teal,1)
text(50,638,1200,38,'FAULT PATH     /     A response error invalidates the entire command',18,amber,1)
row=[box(x,705,275,108,t,white,amber,17) for x,t in zip((50,405,760,1115),['Stop new requests\nLatch command error','Drain accepted reads\nDiscard computed data','Report failure\nNo valid output','Release after quiescence\nor isolate on timeout'])]
for i in range(3):edge(row[i],row[i+1],amber)
text(50,832,1330,34,'An unreturned transfer blocks reuse. A watchdog and safe isolation remain system-level requirements.',17,muted)
save()
E.ElementTree(mx).write('BitSieve.drawio',encoding='utf-8',xml_declaration=True)
for d in E.parse('BitSieve.drawio').findall('diagram'):
    ids=[x.get('id') for x in d.iter('mxCell')]
    assert len(ids)==len(set(ids))
    for x in d.iter('mxCell'):
        if x.get('edge'):assert x.get('source') in ids and x.get('target') in ids
