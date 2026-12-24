from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit
from pathlib import Path
import csv
for k,v in [('R',''),('B','-Bold')]:
    fm.registerFont(TTFont(k,'/usr/share/fonts/truetype/dejavu/DejaVuSans'+v+'.ttf'))
def data(file):
    return list(csv.DictReader(open(file+'.csv')))
comp=data('comparison'); serv=data('service')
navy='#112F48'; blue='#235FA1'; teal='#006D65'; gold='#A14519'; gray='#456071'; ink='#19364A'; light='#EEF4F7';white='#FFFFFF'
c=Canvas('BitSieve_Design_Review.pdf',pagesize=(595,842),invariant=1)
c.setAuthor('BitSieve research study • prepared for Khalid');c.setTitle('BitSieve | When does near-memory decoding pay off?')
def rect(x,y,w,h,col):
    c.setFillColor(HexColor(col));c.rect(x,842-y-h,w,h,stroke=0,fill=1)
def text(x,y,s,size=10,font='R',col=ink,right=False):
    c.setFont(font,size);c.setFillColor(HexColor(col));(c.drawRightString if right else c.drawString)(x,842-y,s)
def page(k,title,src):
    global y,kpage
    kpage=k
    if k>1:
        print(k-1,y);c.showPage()
    c.bookmarkPage('p'+str(k));c.addOutlineEntry(title,'p'+str(k))
    rect(0,0,595,6,teal);text(38,34,'BITSIEVE     /     NEAR-MEMORY PROCESSING',9,'B',teal)
    text(557,34,'DESIGN REVIEW     •     21 DEC 2026',8,'B',gray,True)
    text(38,73,title,21,'B',navy)
    assert fm.stringWidth(title,'B',21)<520,title
    rect(38,792,519,1,'#CCDADF');text(38,811,src,8,'R',gray);text(557,811,f'{k:02}   /   14',9,'B',teal,True)
    assert fm.stringWidth(src,'R',8)<460
    y=96
def p(s,size=10.3,col=ink,font='R',gap=9):
    global y
    size+=.35 if kpage in [1,4,5,7,8,9,11,12,14] else 0
    for line in simpleSplit(s,font,size,516):
        text(38,y+size,line,size,font,col);y+=size*1.43
    y+=gap
def h(s):
    global y
    text(38,y+14,s,12.4,'B',teal);y+=22
def tab(lines,widths,size=9.2,r=22):
    global y
    for i,line in enumerate(lines):
        row=line.split('|')
        assert len(row)==len(widths)
        rect(38,y,519,r,navy if not i else light if i%2 else '#FAFBFC')
        x=38
        for j,(s,w) in enumerate(zip(row,widths)):
            f='B' if not i or j==0 else 'R'
            z=min(size,(w-11)/max(.01,fm.stringWidth(s,f,1)))
            if z<7.2:print('small',s,z)
            text(x+6,y+r/2+z*.34,s,z,f,white if not i else navy if j==0 else ink);x+=w
        y+=r
    y+=12
def box(s):
    global y
    lines=simpleSplit(s,'B',10,487);height=22+len(lines)*14
    rect(38,y,519,height,'#E2F3EF');rect(38,y,3,height,teal)
    for i,a in enumerate(lines):text(51,y+19+14*i,a,10,'B',teal)
    y+=height+12
def fig(name):
    global y
    c.drawImage(name+'.png',38,842-y-324,519,324);y+=337
page(1,'When does near-memory decoding pay off?','Khalid   /   FYP research   •   Qwen3-0.6B   •   Batch one   •   Software evidence only')
p('BitSieve   /   Activation-steered weight fetching and local reduction',12,teal,'B')
p('Moving one accelerator across a constrained host link cuts payload by 99.69%. Whether that saves time depends on how quickly shared DDR can feed the accelerator. The host catches up when it can carry the selected stream as fast as memory supplies it.',11.6)
for i,(a,b) in enumerate([('1.141×','at 6.4 GB/s'),('0.996×','at 9.6 GB/s'),('0 B','foreground DDR saved')]):
    x=38+175*i;rect(x,y,169,72,navy if i!=1 else '#234C68');text(x+12,y+32,a,21,'B',white);text(x+12,y+54,b,9,'R',white)
y+=86
h('Decision for Khalid')
box('Keep A3.1 frozen. Retain the three-burst (B3) endpoint as a research reference. Hold RTL approval until the physical boundary, shared-client service and implementation costs are resolved.')
p('N4.0 assigns four weight bits on average, trading skipped columns for higher precision on others. Both sites use identical decisions, arithmetic and local capacity. At 4,096 cached positions, modeled token latency falls from 98.807 to 86.581 ms on the slower link. The activation-steered projections account for 3.564 ms of the 12.226 ms gain. Dense attention and the vocabulary head supply the rest.')
h('What the last experiment changed')
p('The tested crossover narrowed to 6.982–7.680 GB/s. Equal competing work preserved the reversal. A bank-concentrated client passed all six solo checks at 2.743 GB/s yet failed all six alongside either engine. Three outstanding bursts cannot guarantee isolation.')
p('These are cold-command projections with saved activation plans. A KV260 could emulate this link in programmable logic. Ordinary access to PS DDR provides no physical near-bank compute. No board timing, measured power or hardware fit is claimed.')
h('Reading guide')
p('02–04   Boundary, frozen evidence and placement crossover\n05–07   Traffic, shared service and rejected mechanisms\n08–11   Model quality, microarchitecture, ownership and a worked operation\n12–14   Capacity, prior art, reproducibility and the final decision',9.9,gray)
page(2,'Move the same compute cluster','Sources   /   12/DESIGN.md, 13/REVIEW.md, 13/BitSieve_B3.drawio, AMD UG1085 [8]')
fig('placement')
h('Controlled experiment')
p('The host always owns the residual path, normalization, rotary transforms, nonlinearities, KV production and command sequencing. In each configuration a single cluster executes projection, attention and head commands. Both get the same controller-side gather engine, four slices, local storage allowance, layout, arbitration and precision.')
p('Host execution sends a plan once. A capable accelerator consumes tagged selected lines as they arrive, with no request round trip per line. Near-memory execution sends INT8 activations or queries and a descriptor. The endpoint constructs the plan and returns reduced rows, an attention vector or one greedy winner. Weights remain resident in DDR.')
h('Where this can be physical')
p('A memory module or attached-memory device would need its own local datapath on the memory side of a real host bottleneck. The model assumes that separation. On KV260 a rate limiter inside PL could represent it, while the PS still controls external DDR. HP1 and HP2 share XPI 4. Four logical ports cannot establish four independent paths.')
box('Placement changes the host-link stream. Changing the weight policy can also change DDR traffic. The two effects are evaluated separately.')
page(3,'Reconstruct the frozen baseline','Sources   /   docs/astra/EVIDENCE.md, 01/functional.json, 01/REPORT.md, 14/replay.txt')
h('One saved QKV operation')
p('The archived layer-0 test has 1,024 inputs and 2,048 output rows. D4 fetches every base nibble. N3.0 skips 293 columns, keeps 694 base-only and refines 37. Each 1,024-row tile reads two 256 B planes per selected nibble, plus a 1,024 B scale block per active group. Both policies read 16,384 B of scales.')
tab(['Metric|D4|N3.0','Total selected DDR bytes|1,064,960|802,816','64 B completed reads|16,640|12,544','Archived simulated cycles, seed 1|18,644|14,458','Useful GB/s at assumed 250 MHz|14.06|13.60','Relative L2 vs all-refined integer y|0.09194|0.11424'],[270,120,129])
p('The historical 1.290× cycle ratio comes from reading fewer bytes. Useful selected bandwidth fell. Run 01 independently reconstructed both streams and matched the saved N3.0 golden output. No hardware simulation was run during this study.')
h('Three DDR4-2400 mappings, replayed in Run 14')
tab(['Address mapping|D4 ticks|N3.0 ticks|Ratio|N3.0 conflicts','RoBaRaCoCh|88,354|62,193|1.421×|81','ChRaBaRoCo|108,704|84,937|1.280×|187','MOP4CLXOR|70,040|52,481|1.335×|1,284'],[154,85,92,74,114])
p('The first two N3.0 replays each had 12,348 row hits. The third finished fastest despite more conflicts. Bank parallelism and request scheduling matter. Each run stopped after all read callbacks. The one-line control took 37 controller ticks.')
h('Why the historical token estimate differs')
p('The earlier eight-token study modeled all 112 projection calls at 14.59 versus 11.59 ms, or 1.259×. Adding an unchanged 9.85 ms INT8 head yields 24.44 versus 21.44 ms, or 1.140×. That scope omitted work included here. All three ratios on this page change precision. None isolates the placement gain.')
box('Keep archived accelerator cycles, 1.2 GHz controller ticks and modeled token milliseconds in separate columns.')
page(4,'Find the host-link crossover','Evidence   /   14/comparison.csv, 14/delta.csv, 14/commands.csv   •   Lower time is better')
p('Both sites use B3 admission, N4.0, a 4,096-position key/value (KV) cache, four ordered ports, a 240 MHz accelerator and 4.8 GB/s of competing read demand during active kernels.',10.5)
def chart():
    global y
    def X(x):return 85+448*(x-6.4)/3.2
    def Y(a):return y+10+139*(100-a)/16
    text(38,y,'ms / token',8,'B',gray)
    for n in (84,88,92,96,100):
        rect(85,Y(n),448,.65,'#CDDAE1');text(74,Y(n)+3,str(n),8,'R',gray,True)
    for col,k,label,xx in [(blue,'host','Host accelerator',270),(teal,'near','Memory endpoint',413)]:
        rect(xx-14,y-7,10,3,col);text(xx,y,label,8.5,'B',col)
        prev=None
        for a in comp[:5]:
            x=X(float(a['GBps']));v=Y(float(a[k]))
            c.setStrokeColor(HexColor(col));c.setFillColor(HexColor(col));c.setLineWidth(1.7)
            if prev:c.line(prev[0],842-prev[1],x,842-v)
            c.circle(x,842-v,2.7,fill=1,stroke=0);prev=x,v
            if k=='near':text(x-10,y+165,'%.2f'%float(a['GBps']),8,'R',gray)
    text(230,y+180,'Host payload rate  (GB/s)',8.7,'B',gray)
    y+=192
chart()
tab(['GB/s|Host ms|Near ms|Host / near|Faster projections']+['%.3f|%.3f|%.3f|%.4f×|%s / 112'%(float(a['GBps']),float(a['host']),float(a['near']),float(a['speed']),b['faster']) for a,b in zip(comp[:5],data('delta')[::3])],[80,92,92,111,144],9,20)
p('All 112 projections win at 6.982 GB/s and all lose at 7.680 GB/s. The lines connect discrete simulations. No exact crossing is inferred. At 6.982 GB/s an additional 30.10 µs per near read command, averaged over 141 commands, consumes the remaining 4.244 ms margin.')
h('Could a perfect streaming host remove the gain?')
p('At 6.4 GB/s even perfect overlap needs 620,206,528 / 6.4 billion seconds, or 96.907 ms, to transfer the host payload. Against 86.581 ms near memory this gives a conditional 1.119× lower bound. At 7.16 GB/s, or with roughly 66.1 MB less host traffic at 6.4 GB/s, this bound ceases to decide the comparison. Direct attachment changes the question.')
box('Sustained demand stops at foreground completion. With identical competing work instead, the gain survives at 6.4 GB/s and still disappears at 9.6 GB/s.')
p('The measured-in-model ratios divide host time by endpoint time. Values above one favor the endpoint. Each local trace is reused across rates and repriced for its activation, command and result frames. Only the host path streams weights over this link.',9.4,gray)
page(5,'Account for every foreground byte','Evidence   /   10/append.csv, 13/ledger.py, 14/tokens.csv, 14/check.py   •   Decimal MB and GB/s')
h('N4.0 at 6.4 GB/s, one steady-state token')
def segment(s):
    a=[r for r in data('commands') if r['mode']=='rate' and r['rate']=='12' and r['side']==s]
    return [sum(int(q['link'])*float(q['weight']) for q in a if q['kind']==k) for k in ['projection','attention','head']]
H,N=segment('host'),segment('near')
tab(['Phase|DDR / AXI B|Host link B|Near link B|Host ms|Near ms']+[f'{k}|{d:,}|{H[i]:,.0f}|{N[i]:,.0f}|{t}|{u}' for i,(k,d,t,u) in enumerate([('Projections',223641600,'36.211','32.647'),('KV reads¹',238551040,'37.478','32.630'),('INT8 head',157763584,'24.655','20.841')])]+['Append|64,512|62,720|62,720|0.023|0.023','Vector + switch|0|0|0|0.440|0.440','Total|620,020,736|620,206,528|1,949,120|98.807|86.581'],[100,100,97,88,67,67],8.8)
p('¹ Includes attention compute. Host constants are assumed resident. DDR counts include selected data and scales. The per-layer projections contain 15,728,640 weights. Across 28 layers, 220,200,960 base-equivalent bytes plus 3,440,640 scale bytes yield 223,641,600 B. Each masked KV append uses 36 aligned writes including four partially valid scale lines.',9.6)
h('What the timing includes')
p('The ledger charges 240 controller ticks per command, five translation ticks per read, planner work, communication and retirement. A 64 B payload uses a 66 B modeled frame. Each command and completion takes one frame. The link period already prices framing. Direction changes are serialized. The ledger includes 104,688 vector cycles and 58 mode changes at 16 cycles each. AXI sideband wires and initial model loading are excluded.')
p('Selected projection throughput rises from 6.18 to 6.85 GB/s. Mixed-client projection row hits rise from 84.08% to 84.76%, conflicts fall from 14.52% to 13.86% and mean queue occupancy rises from 5.88 to 6.36. These are consequences of changed backpressure on a shared channel.')
h('Energy sensitivity, link only')
p('The framed difference is 639,587,982 − 2,010,030 bytes. At 10 pJ/bit the avoided link energy is 51.01 mJ/token. The 1–20 pJ/bit range gives 5.10–102.01 mJ. Another 0.589 W during the near interval erases the central saving. No energy coefficient has been measured here. SRAM, compute, background DDR work and leakage could change the sign.')
box('A virtual PL link can test this traffic accounting. Its modeled bit energy cannot establish physical energy savings on KV260.')
page(6,'Can the other client still make progress?','Evidence   /   13/frontier.csv, 14/bank.csv, 14/service.csv and 14/comparison.csv')
p('The exploratory service rule requires each competing read stream to keep p99 at or below 512 ticks and at most 4% of bursts above 256 ticks. At 1.2 GHz these are 426.7 and 213.3 ns. No external service contract was supplied. The tests omit writes and idle phases.')
h('First control  /  match rate or total work')
tab(['Background model|Link GB/s|Host ms|Near ms|Speedup|BG MB, H / N']+[f"{'Sustained' if a['mode']=='rate' else 'Fixed quota'}|{float(a['GBps']):.1f}|{float(a['host']):.3f}|{float(a['near']):.3f}|{float(a['speed']):.3f}×|{int(a['host_bg'])/1e6:.1f} / {int(a['near_bg'])/1e6:.1f}" for a in [comp[0],comp[4],*comp[5:]]],[124,73,73,73,71,105],9,20)
p('All 142 ordinary read jobs passed at both sites in each case. Fixed quotas stop before the foreground finishes, exposing a quieter tail. The ratios answer different load questions. The slower link benefits in both tests.',9.9)
h('Second control  /  direct competing reads to one bank')
p('One burst per distinct row, seed 797. Six layer-13 output inputs determine six fixed quotas on the same stream. The two shared tests use a 6.4 GB/s host boundary. Entries show jobs passing both criteria out of six. Late shares pool all bursts.',9.8)
tab(['Demand GB/s|Solo|With host|With near|Solo late|Near late|Near p99¹']+[f"{float(a['GBps']):.3f}|{a['pass6']}/6|{d['pass6']}/6|{b['pass6']}/6|{float(a['late']):.2f}%|{float(b['late']):.2f}%|{b['p99']}" for a,b,d in zip(serv[::3],serv[1::3],serv[2::3])],[102,51,74,77,70,74,71],8.8,18)
p('¹ Maximum per-job p99 in ticks. At 4.8 GB/s the client already fails alone. At 2.743 GB/s the solo client passes six times and both shared configurations fail six times. This is direct evidence of interference. At 1.92 GB/s both pass. These are points on a single stream, not a safe operating range.',9.6)
box('B3 bounds requests in flight. It cannot promise a deadline. Require a real service contract and controlled admission before sharing with a latency-sensitive client.')
page(7,'Which mechanisms survived?','Experiments   /   03–08, 11–14   •   Each comparison below applies to its own operating point')
h('01   Reduce the vocabulary locally   /   keep for greedy decode')
p('A 149-tile INT8 projection can return the highest scaled score and ID instead of all 151,936 logits. In Run 04, loaded local processing with full scores took 14.8060 ms versus 14.8042 ms with local ranking. Link traffic fell from 608,896 to 1,216 B. Streaming already hid most return time. Keep the traffic benefit. Reject the extra stripe filter, which failed to beat a local heap. Sampling would require a different interface.')
h('02   Retain popular planes   /   reject persistent caching')
p('Run 05 found 74.15% adjacent N3.0 overlap, but a minimum 166.18 MB reuse distance. Fill-everything LRU had no hits through 128 MiB. Even dedicating 256 KiB to scale pinning saved just 0.1403% of held-out projection bytes. A host cache also avoids the link on hits. Spend the available SRAM on in-flight operands and partials instead.')
h('03   Schedule by predicted row locality   /   keep round robin')
p('Run 06 compared four eligible heads using occupancy, page history and age. In a loaded N3.0 case, conflicts fell from 29.20% to 28.88% while foreground latency rose from 211.58 to 215.65 ticks. Run 07 spread logical pages across banks with XOR. Eight-slot matched token time then fell from 37.42 to 28.45 ms on ChRaBaRoCo. Other mappings regressed. Make layout a property of the verified memory map.')
h('04   Change the credit-release event   /   choose B3 for review')
tab(['N4.0, 9.6 GB/s|Host ms|Near ms|Ratio|Near passes','12 callback lines (C12)|66.994|60.388|1.109×|106 / 142','C12 + ordered ports|67.002|60.392|1.109×|107 / 142','3 ordered bursts (B3)|86.186|86.560|0.996×|142 / 142','4 ordered bursts|68.027|68.080|0.999×|136 / 142','6 ordered bursts|66.983|60.009|1.116×|1 / 142'],[174,84,84,73,104],9,19)
p('C12 and B3 permit up to 768 B, but controller callbacks release line credits earlier than the final ordered beat releases a burst. Adding ports alone changes little. The admission event changes concurrency and the apparent winner. B3 buys ordinary service at a large absolute latency cost. A 5% late threshold would favor B5 among the tested burst limits.',9.8)
box('Selection rule for the review: qualify both sites on every ordinary job, then compare latency at the same limit. Do not select a different cap for each job using its observed completion time.'.replace('Selection rule for the review: qualify','For the review, qualify'))
page(8,'Separate quality from placement','Evidence   /   09/quality.csv, 09/churn.csv, 10/extended.csv, 11/functional.txt, 12/checks.txt, 13/tokens.csv')
h('Match each policy on both sides')
tab(['Policy|DDR MB|Host ms|Near ms|At 6.4 GB/s|At 9.6 GB/s','D4|620.021|97.834|84.084|1.164×|0.995×','N4.0|620.021|98.807|86.581|1.141×|0.996×','N3.0|564.970|90.227|78.998|1.142×|0.995×'],[80,88,78,76,99,98])
p('Times are at 6.4 GB/s. D4 uses all base weights. N4.0 trades low-importance bases for refined columns at equal selected bytes. D4 is faster here. N3.0 saves 55,050,240 DDR bytes through selection alone. Its 1.142× placement ratio compares two N3.0 executions.')
h('What happened when errors propagated through the model?')
p('Run 09 evaluated 48 next-token labels per passage at prefix lengths 17–32, 57–72 and 113–128. The six held-out passages cover English, Arabic, Malay, Python, mathematics and technical prose. The 112 quantized projections feed subsequent layers. The floating reference uses official BF16 values expanded to FP32. Lower loss is better.')
tab(['Path|NLL, nats|Sample PPL|KL vs FP|FP top match|Correct / 288']+['|'.join([a['policy'],f"{float(a['NLL']):.3f}",f"{float(a['PPL']):.2f}",f"{float(a['KL']):.3f}",a['fp_top'],a['correct']]) for a in data('../09/quality')[:6]],[82,78,88,77,97,97],9,19)
p('N4.0 improves D4 loss by 0.366 nats and still trails FP by 0.074. Removing any one passage leaves a 0.279–0.410 improvement over D4. R4.25 gets three more labels correct than N4.0. The 288 labels are correlated. Mean loss motivates the quality-oriented N4.0 reference. N3.0 remains a faster alternative when that loss penalty is acceptable.',9.8)
h('Limits on the claim')
p('With quantized KV, changing the attention block from 256 to 64 altered 60 of 384 later winners in Run 10. Keep 256. Run 11 matched 6,144 saved FP32 words per tested order and 33 synthetic cases. Run 14 repeated 18,432 projection output checks and 8,192 signed activation/code cases. Local agreement does not establish generated-text quality. The timing study pairs a position-128 Arabic plan with a separate 4,096-position traffic model. It cannot predict long-context accuracy.',9.8)
p('NLL is mean negative log likelihood and PPL is its exponential. KL measures divergence from the reference distribution. The Run 09 evaluation retains floating attention and residual operations. Its recorded gate overflow produced finite checked outputs. No new language samples were scored in Run 14.',9.2,gray)
page(9,'Build the endpoint around the dataflow','Specification   /   12/DESIGN.md, 12/scratch.csv, 13/REVIEW.md and 13/datapath.svg')
fig('datapath')
h('Plan and issue')
p('Across two passes of four INT8 activations per cycle, build magnitude histograms and emit decisions. Handle −128 in nine bits. Scan 15 bins, favoring lower indices on ties. For D = 2,048, N4.0 selects 1,781 bases and 267 refinements. Assign each entire 128-column group to the lightest estimated slice, resolving ties by index. Replay the assignment for each 1,024-row tile.',9.8)
h('Arithmetic and banking')
p('Each of four slices decodes 32 rows per cycle from two 8 B plane reads. Decode base t as sign-magnitude and residual r as signed two’s complement. Add 16xt for a base and xr for a refinement. A pair takes 32 cycles plus a three-cycle tail. Bank row i at i mod 32. Two alternating group copies permit a 256 + 3 cycle scale drain at four rows per cycle. Reduce four slices into four rows per cycle in 256 + 4 cycles using tile parity.',9.8)
p('Bound the unscaled group by 128 × 128 × 120 = 1,966,080. A U8 scale gives at most 501,350,400, or 16,043,212,800 across 32 groups. Keep signed 22, 30 and 36 bits respectively. Sign-extend explicitly. Never saturate early. Inactive slices contribute zero. Reject stale or incomplete pairs.',9.8)
page(10,'Protect ownership through backpressure','Specification   /   12/control.py, 13/bridge.py, 13/ownership.svg, 13/REVIEW.md')
fig('ownership')
h('Control contract')
p('Validate version, shape, alignment, budgets, image, ranges and payload before issue. One descriptor owns scratch through completion. An empty legal plan returns zero values. Round robin selects among eligible slices, giving due background traffic priority at burst boundaries. Lock the source through four accepted lines.',9.9)
p('Reserve a global credit on first acceptance. Four logical 128-bit ports accept lines in order per slice. Each 64 B line takes four 240 MHz cycles. Release the global credit only on transfer of the last beat of the fourth line. Retain a local slot until all data move onward. A full four-line FIFO backs up into eight 256 B response slots per slice. Hold data and tag stable until accepted.',9.9)
p('The default projection path stages all results, then packs low bits first into a 1,024-bit elastic buffer. The head ranks one FP32 score per cycle after applying final scales. In tile 148 mask 640 invalid rows. Lower ID wins ties. Drain the final 384 valid rows plus eight cycles.',9.9)
box('A fault stops issue and quarantines the result. Drain or isolate outstanding responses before reuse. Never retry an ambiguous KV append automatically. Change mode only after completion and tag retirement.')
page(11,'Memory map and a worked decode','Evidence   /   06/full_cases.json, 11/METHODS.md, 12/checks.txt, 14/commands.csv   •   Byte offsets')
tab(['Logical interval [start, end)|Contents','0 – 157,763,584|149 head tiles, group scales and FP16 row scales','157,763,584 – 601,606,144|112 projection matrices with space for both nibbles','637,534,208 – 901,775,360|KV cache, 9 MiB per layer, through 4,096 positions','Other space below 1 GiB|Reserved. Reject access.'],[200,319],9.1,20)
p('For tile t and column j of width D, fetch base + 512(tD+j), where base is N0 or N1. Each 256 B plane holds 1,024 two-bit codes in row order. Scale group g starts at SC + 1,024(tD/128+g). Skip empty groups. For logical z, r = z >> 17 and b = ((z >> 13) & 15) XOR (r & 15). Preserve z[12:0], place r at bit 13, b[3:2] at bit 28 and b[1:0] at bit 30. This needs a controlled 4 GiB aperture.',9.7)
h('Follow layer 13 through one token')
p('Normalize on the host, project QKV, apply rotary transforms and append K,V. Each 32-position slab has four 16,640 B records. Each record contains a 256 B scale block followed by 64 alternating head payloads of 128 K + 128 V bytes. For head h, slice k reads slabs 8b+k and 8b+k+4 of block b, restoring position order. The two-query attention pass takes 1,676 modeled cycles per head/block, including 520 each for QK and AV. Use signed 32-bit sums, U8 × INT8 AV, ordered FP32 normalization and masked tails.',9.7)
p('The output (O) projection uses the saved Arabic activation plan at position 128. Of 2,048 inputs, skip 267, use 1,514 base-only and refine 267. The 419 plan words describe 2,048 nibble pairs and 16 scale groups. The first plane at 368,060,416 maps to 1,633,617,920. The next follows 256 B later. Scale load takes 64 cycles. Fill A in cycles 64–95, issue A while filling B in 96–127 and reverse roles at 128, assuming no stalls.',9.7)
p('Row zero starts with (−43)(−80) = 3,440. Group zero produces −4,709 × 237 = −1,116,033. Four final slice totals −6,131,191, −4,019,039, 1,063,680 and 3,120,836 sum to −5,965,714. Return packed rows for host scaling, residual addition, gate/up, SiLU and down. Repeat through layer 27, normalize and rank the full head.',9.7)
tab(['B3, seed 31053|DDR B|Link B|Reduction ticks|Total ticks|µs','Host|1,064,960|1,066,816|204,055|211,938|176.615','Near|1,064,960|6,784|180,030|189,261|157.718'],[111,82,83,103,78,62],8.7,19)
p('Near total = 180,030 + 240 startup + 5 translation + 7,290 plan + 34 × 12 control/input + 1,288 packing and transfer. This operation uses the sustained 6.4 GB/s test.',9.2,gray)
p('One projection returns 1,024 signed 36-bit outputs, or 72 payload frames. The host consumes results only after completion. A failed response invalidates the whole command, including any rows already staged.',9.6,gray)
page(12,'Cost the proposal and try to break it','Evidence   /   11/scratch.csv, 12/scratch.csv, 12/kv_cycles.txt, 13/REVIEW.md, 14/retire.py')
h('Allocate 256 KiB once per cluster')
tab(['Local bytes|Projection / head owner|Port requirement or use','0 – 29,696|Responses, FIFO, tags, vector|8 KiB slots, 1 KiB FIFOs, 4 + 16 KiB','29,696 – 83,200|Input, plan, operand replicas|4,128 × 32-bit plan entries plus x and tiers','83,200 – 107,776|Group sums|2 × 32 banks per slice, padded 24-bit','107,776 – 148,736|Tile partials|2 × 4 banks per slice, padded 40-bit','148,736 – 176,384|Packed outputs or head queues|6,144 rows or two 1,024 × 52-bit queues','176,384 – 196,864|Group/row scales and planner|Separate fill and drain copies','196,864 – 201,088|Paired planes and packer|2 × 512 B per slice plus 128 B'],[112,182,225],8.6,20)
p('Projection/head uses 201,088 B including alignment, leaving 61,056 B. Attention aliases the arena after drain. It uses 188,480 B including 131,072 B for two KV slots. Tile t waits for t−2 before reusing data. Keep even-head scales through the odd partner. The slice product array provides 128 products/cycle plus 16 scale multipliers, 16 reduction inputs and a 16-lane vector path with reciprocal and exponential operations. Group banks alone need 2,816 live bits read and written per cycle. These are logical obligations. Port replication, RAM rounding, clock crossing and area remain open.',9.8)
h('Interface definition')
p('A little-endian 16-word command carries version/opcode/layout/flags and sequence in words 0–1. Words 2–6 specify the range and N0/N1/SC addresses. Words 7–9 carry dimensions, budgets and valid rows. Words 10–14 hold row-scale base, FP32 activation scale, layer/context, payload count and image ID. Word 15 is zero. Completion echoes sequence, status and counts. The outer interface leaves A3.1 unchanged.',9.8)
h('Run 14 alternative  /  return provisional rows early')
p('Feed four signed rows per cycle from reduction into the packer, finishing each tile at its logged timestamp. The host must quarantine provisional results until success. A 1,024-bit buffer peaks at 640 bits without stalls. A 40-tick initial block can overflow it. Returning early recovered 429,520 ticks, or 0.358 ms, per token. At 9.6 GB/s the result is still 86.202 ms versus 86.186 ms host. Even free packing leaves 86.201 ms. Retain staging and its simpler fault semantics.',9.8)
h('Which assumption matters most?')
p('Run 11’s layer-13 attention test used an earlier throughput model. Halving the arithmetic budget from 128 to 64 products per cycle reduced its placement ratio from 1.235× to 1.001×. A single buffer raised local time from 723 to 1,276 µs. These controls justify testing ports and compute capacity before relying on the B3 projection.',9.8)
page(13,'What can BitSieve claim?','Primary sources checked through 21 December 2026   •   Select a blue title to open the source')
box('The contribution is the controlled placement experiment. It measures how activation-selected traffic, ordered burst completion and local reduction interact across a constrained link. No priority claim is made for a component.')
refs=[
('GRINQH','https://arxiv.org/abs/2606.23419','Activation magnitude already guides weight-channel precision. BitSieve tests where an identical selected stream should be consumed.'),
('Sparsity in commercial PIM  /  SC26 poster','https://sc26.supercomputing.org/proceedings/posters/poster_pages/src_post129.html','Activation-aware column alignment and query-guided KV selection already target bank PIM. Here the endpoint uses four controller-side streams and reads all KV.'),
('LATTIX','https://spice.cs.umd.edu/2026_papers/LATTIX.pdf','Structured weight and activation pruning for a speculative draft model precedes this study. The present workload uses one ordinary token and variable group counts.'),
('CENT  /  PIM Is All You Need','https://arxiv.org/abs/2502.07578','CXL-attached PIM illustrates a physical boundary with local parallelism. One shared DDR channel cannot inherit its bandwidth or performance.'),
('NeuPIMs','https://arxiv.org/abs/2403.00579','Prior NPU/PIM scheduling separates attention from batched dense work. Our placement control uses one matched cluster, batch one and serialized modes.'),
('UMDAM','https://arxiv.org/abs/2511.03293','Joint layout and DRAM mapping are prior art. Here the mapping is also available to the host gather path. The credit event can reverse the placement decision.'),
('Li et al.  /  Embedded FPGA decoding','https://arxiv.org/abs/2502.10659','An optimized embedded accelerator is the relevant alternative to a slow CPU. Our host is a modeled streaming peer. There is no direct board comparison.'),
('AMD UG1085  /  PL–PS interfaces','https://docs.amd.com/r/en-US/ug1085-zynq-ultrascale-trm/PL-PS-Interface-Specifics','Shared controller paths limit physical interpretation. The virtual host link is an explicit experimental variable.'),
('Qwen3-0.6B  /  official model','https://huggingface.co/Qwen/Qwen3-0.6B','The software reference uses tied embeddings. Model identifiers, weight hashes and prompt records are retained in Runs 05 and 09.'),
('Ramulator 2.1  /  pinned source','https://github.com/CMU-SAFARI/ramulator2/tree/7bead6cb7c4b03e095c6d4769ae3181a8e0bf6da','The archived drain patch waits for read callbacks. Study extensions couple request admission to the consuming pipeline.')]
for i,(title,url,desc) in enumerate(refs,1):
    text(38,y+11,f'[{i}]   '+title,10.1,'B',blue)
    c.linkURL(url,(38,842-y-15,536,842-y),relative=0,thickness=0);y+=16
    p(desc,9.3,ink,'R',7)
p('The review covers primary papers, abstracts, a poster and documentation. The prior systems were not reimplemented. See 01/REPORT.md and 13/NOVELTY.md for additional links and source limitations.',9.2,gray)
page(14,'Reproduction and review decision','End of the 14-run study   /   Research and specifications only   •   A3.1 frozen')
h('What was repeated')
p('A fresh build of Ramulator 2.1 at 7bead6cb7c4b03e095c6d4769ae3181a8e0bf6da reproduced all six trace calibrations and the single-line control. All 426 sustained reference jobs and 12 shared bank probes matched archived values. The final run adds 984 configurations with 110,989,832 completed 64 B reads and no new writes. Every accepted request must drain. Repeated calibration and pilot captures are excluded.')
p('One DDR4-2400R x64 channel, one rank of 4 Gb x8 devices, FR-FCFS, open rows and all-bank refresh. B3 uses ChRaBaRoCo with the reversible XOR layout. Controller ticks are 1/1,200 µs, accelerator cycles 1/240 µs. The 112 projection seeds are 31000–31111, attention 41000–41027 and head 131 and 197. The token uses the mean of the two head times. The new tests vary the link period, competing quota and bank demand separately.',9.8)
p('The existing append model checks 36 WR issues per layer through recovery at final WR + 34 ticks. This assumes byte enables without read-modify-write. Read timing ends at reduction with costed setup and return. Pending competing reads drain for validation. Controller state restarts cold. No continuous mixed read/write queue, OS, page faults, prefill or sampling cost is included.',9.8)
h('Reproduce from the cumulative package')
p('Start with RESTORE.md and research/nmp/README.md. Run 14 contains REPLAY.md, the full experiment recipes, raw CSVs, assertions and this PDF generator. Run 13 contains three editable diagram pages. Run 12 specifies the datapath and Run 13 amends credit release. Run 14 supersedes earlier readiness recommendations. Original hardware plans are out of scope.',9.8)
h('Conditions for reconsidering RTL')
p('1   Identify a real host boundary and map. Verify accessible bank placement and actual shared service. Repeat with continuous mixed reads and writes, overheads and a direct-attached host control. Require a positive margin after all integration costs.',9.8)
p('2   Confirm physical memory ports, signed arithmetic, timing and power. Exercise every stalled beat, reset, bad tag, range error and timeout. Require exact output, no stale commits, unique credit ownership and a complete drain. See 13/REVIEW.md.',9.8)
p('3   Establish acceptable loss and latency on independent multilingual continuations with quantized KV and long contexts. Check first positions and adversarial inputs. Agree the service target with the actual co-tenant.',9.8)
box('Hold RTL approval. The movement reduction is defensible under the specified boundary. Speed and isolation remain conditional. Hardware work requires a later instruction from Khalid.')
print(14,y);c.save()
