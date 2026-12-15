import pygame as pg
import random, re, time, json, asyncio, sys
from pathlib import Path

W,H=1280,720
DATA=[["Coffee",150,2],["Tea",100,3],["Cake",80,5],["Juice",120,4],["Bread",60,6]]
TASKS=[
 ('Total of all prices', 'SUM(B2:B6)', 'SUM adds numbers in a range.', 510),
 ('Average price', 'AVERAGE(B2:B6)', 'AVERAGE calculates the arithmetic mean.',102),
 ('Count numeric quantities', 'COUNT(C2:C6)', 'COUNT counts numeric cells.',5),
 ('Lowest price', 'MIN(B2:B6)', 'MIN finds the smallest value.',60),
 ('Highest quantity', 'MAX(C2:C6)', 'MAX finds the largest value.',6),
 ('Total quantity', 'SUM(C2:C6)', 'Add all quantities.',20),
 ('Count prices above 100', 'COUNTIF(B2:B6,">100")', 'COUNTIF counts cells matching a condition.',2),
 ('Sum prices above 100', 'SUMIF(B2:B6,">100")', 'SUMIF adds values matching a condition.',270),
 ('Return YES if B2 is above 100, otherwise NO', 'IF(B2>100,"YES","NO")', 'IF tests a condition and chooses one of two results.','YES'),
 ('Find the price of Tea using a lookup', 'VLOOKUP("Tea",A2:C6,2,FALSE)', 'VLOOKUP searches the first column and returns a value from another column.',100),
]
CELLS={f'{c}{i+2}':v for i,row in enumerate(DATA) for c,v in zip('ABC',row)}

def evaluate(s):
    # Deliberately limited spreadsheet grammar. Never executes Python code.
    if not s.strip().startswith('='): raise ValueError('Start with =')
    s=s.strip()[1:]; tokens=re.findall(r'"(?:[^"\n])*"|\d+(?:\.\d+)?|[A-Za-z]+\d*|>=|<=|<>|[(),;:+*/<>=-]',s)
    if re.sub(r'\s+','', ''.join(tokens)) != re.sub(r'\s+','',s): raise ValueError('Unknown symbol')
    p=0
    def peek(): return tokens[p] if p<len(tokens) else ''
    def pop():
        nonlocal p
        t=peek(); p+=1
        if not t: raise ValueError('Incomplete formula')
        return t
    def expect(t):
        if pop()!=t: raise ValueError('Expected '+t)
    def atom():
        t=pop(); u=t.upper()
        if t=='(': v=expr(); expect(')'); return v
        if t=='-': return -atom()
        if t.startswith('"'): return t[1:-1]
        if re.fullmatch(r'\d+(\.\d+)?',t): return float(t)
        if u in ('TRUE','FALSE'): return u=='TRUE'
        if u in CELLS:
            if peek()==':':
                pop(); end=pop().upper()
                if end not in CELLS: raise ValueError('Invalid range')
                return [[CELLS[f'{chr(c)}{r}'] for c in range(ord(u[0]),ord(end[0])+1)] for r in range(int(u[1:]),int(end[1:])+1)]
            return CELLS[u]
        if peek()=='(':
            pop(); args=[]
            if peek()!=')':
                args.append(expr())
                while peek() in (',',';'): pop(); args.append(expr())
            expect(')'); return call(u,args)
        raise ValueError('Unknown name: '+t)
    def term():
        v=atom()
        while peek() in ('*','/'):
            op=pop(); b=atom(); v=v*b if op=='*' else v/b
        return v
    def expr():
        v=term()
        while peek() in ('+','-'):
            op=pop(); b=term(); v=v+b if op=='+' else v-b
        if peek() in ('>','<','>=','<=','=','<>'):
            op=pop(); b=term(); return compare(v,op,b)
        return v
    def compare(a,op,b):
        if op=='=': return a==b
        if op=='<>': return a!=b
        if op=='>': return a>b
        if op=='<': return a<b
        if op=='>=': return a>=b
        return a<=b
    def flat(args): return [x for a in args for x in ([v for row in a for v in row] if isinstance(a,list) else [a])]
    def call(name,a):
        nums=[v for v in flat(a) if type(v) in (float,int)]
        if name=='SUM': return sum(nums)
        if name=='AVERAGE': return sum(nums)/len(nums)
        if name=='COUNT': return len(nums)
        if name=='MIN': return min(nums)
        if name=='MAX': return max(nums)
        if name=='IF' and len(a)==3: return a[1] if a[0] else a[2]
        if name in ('COUNTIF','SUMIF') and len(a)==2:
            m=re.fullmatch(r'(>=|<=|<>|>|<|=)?(-?\d+(?:\.\d+)?)',str(a[1]))
            if not m: raise ValueError('Use a numeric condition')
            values=[v for v in flat([a[0]]) if type(v) in (float,int) and compare(v,m[1] or '=',float(m[2]))]
            return len(values) if name=='COUNTIF' else sum(values)
        if name=='VLOOKUP' and len(a)==4 and a[3] is False and int(a[2])==a[2] and a[2]>=1:
            for row in a[1]:
                if str(row[0]).lower()==str(a[0]).lower(): return row[int(a[2])-1]
            raise ValueError('Value not found')
        raise ValueError('Unsupported function or arguments')
    result=expr()
    if p!=len(tokens): raise ValueError('Unexpected token')
    return result

MODES = [
    ('INTERN', 'Learn with hints. Foxes bite slowly.', 2, 2, 7000),
    ('ANALYST', 'Mistakes summon foxes. Protect the file.', 8, 4, 3500),
    ('MONTH-END', '180 seconds. Hungry foxes. No hints.', 12, 6, 2100),
]
LOTUS = ['        /\\', '    /\\ /  \\ /\\', '   /  V    V  \\', '  (    \\  /    )', "   `-.  \\/  .-'", "  <___`-..-'___>", "      `----'"]
GUIDE = [
 ('SUM(range)', 'Add all numbers in a range.', '=SUM(B2:B6)'),
 ('AVERAGE(range)', 'Find the arithmetic mean.', '=AVERAGE(B2:B6)'),
 ('COUNT(range)', 'Count numeric cells.', '=COUNT(C2:C6)'),
 ('MIN(range)', 'Find the smallest number.', '=MIN(B2:B6)'),
 ('MAX(range)', 'Find the largest number.', '=MAX(C2:C6)'),
 ('COUNTIF(range, condition)', 'Count cells matching a condition.', '=COUNTIF(B2:B6,">100")'),
 ('SUMIF(range, condition)', 'Add cells matching a condition.', '=SUMIF(B2:B6,">100")'),
 ('IF(test, true, false)', 'Choose a result based on a condition.', '=IF(B2>100,"YES","NO")'),
 ('VLOOKUP(key, range, column, FALSE)', 'Search first column; return matching value.', '=VLOOKUP("Tea",A2:C6,2,FALSE)'),
]

async def main():
    portrait='--portrait' in sys.argv
    web=sys.platform=='emscripten'
    if web:
        import platform
        try:
            win=platform.window
            doc=win.document
            meta=doc.querySelector('meta[name="viewport"]')
            if not meta:
                meta=doc.createElement('meta'); meta.name='viewport'; doc.head.appendChild(meta)
            meta.content='width=device-width, initial-scale=1, viewport-fit=cover'
            await asyncio.sleep(0)
            portrait=float(win.innerWidth)<float(win.innerHeight)
        except Exception:
            pass
    W,H=(540,960) if portrait else (1280,720)
    pg.init(); display=pg.display.set_mode((W,H), 0 if web else pg.RESIZABLE); screen=pg.Surface((W,H)); pg.display.set_caption('#REF! FOX'); clock=pg.time.Clock()
    if web:
        try:
            # Keep the actual canvas aspect ratio and use the available viewport.
            win=platform.window
            canvas=win.document.getElementById('canvas')
            canvas.style.setProperty('position','fixed','important')
            canvas.style.setProperty('left','50%','important')
            canvas.style.setProperty('top','50%','important')
            canvas.style.setProperty('transform','translate(-50%, -50%)','important')
            canvas.style.setProperty('width',f'min(100vw, {W/H*100:.5f}dvh)','important')
            canvas.style.setProperty('height',f'min(100dvh, {H/W*100:.5f}vw)','important')
            canvas.style.setProperty('touch-action','none','important')
            canvas.style.setProperty('image-rendering','auto','important')
            win.document.documentElement.style.setProperty('background','#171d21','important')
            win.document.body.style.setProperty('background','#171d21','important')
            win.document.body.style.setProperty('overflow','hidden','important')
        except Exception as exc:
            print('Viewport styling:',exc)
    fonts={n:pg.font.SysFont('consolas',n) for n in (16,20,24,32,44)}
    def text(t,x,y,n=20,color='#d4ded7'):
        screen.blit(fonts[n].render(str(t),True,color),(x,y))
    # Cache the ASCII artwork; all visible scene marks are font glyphs.
    art_font=pg.font.SysFont('consolas', 14)
    art=pg.Surface((1152,522)); art.fill('#171d21')
    scene=json.loads(Path(__file__).with_name('office_ascii.json').read_text())
    glyph_cache={}
    for ay,row in enumerate(scene):
        for ax,(char,rgb) in enumerate(row):
            if char==' ': continue
            color=tuple(min(255,int(v*1.35)) for v in rgb)
            key=(char,color)
            if key not in glyph_cache: glyph_cache[key]=art_font.render(char,True,color)
            art.blit(glyph_cache[key],(ax*8,ay*9))
    if portrait:
        art=pg.transform.smoothscale(art,(520,236))
    def box(rect,c): pg.draw.rect(screen,c,rect,border_radius=5)
    def fox(x,y,frame,kind):
        # Pixel sprite, with a tiny alternating tail and paws.
        palette={'o':['#df783d','#b95736','#e9a94f'][kind],'w':'#f6dfbd','d':'#422e35'}
        sprite=['o     o   ','oo   oo   ','ooooooo   ','owooowo   ','owdwdwo oo',' owww oooo','  ooooooo ','  oo oo   ']
        for r,line in enumerate(sprite):
            for c,ch in enumerate(line):
                if ch!=' ': pg.draw.rect(screen,palette[ch],(int(x+c*4),int(y+r*4+(frame%2 if r==7 else 0)*2),4,4))
    def reset(): return 0,'',0,[],set(),0,'Type a formula and press ENTER.',0,False
    level,entry,hint,foxes,eaten,damage,msg,last_bite,finished=reset(); active=True
    menu=True; selected=0; mode=0; guide=False; guide_index=0; started=0
    pg.key.stop_text_input()
    keyboard=False
    def present():
        dw,dh=display.get_size(); scale=min(dw/W,dh/H)
        size=(max(1,int(W*scale)),max(1,int(H*scale)))
        display.fill('#171d21'); display.blit(screen if size==(W,H) else pg.transform.smoothscale(screen,size),((dw-size[0])//2,(dh-size[1])//2)); pg.display.flip()
    def point(pos):
        dw,dh=display.get_size(); scale=min(dw/W,dh/H)
        return ((pos[0]-(dw-int(W*scale))//2)/scale,(pos[1]-(dh-int(H*scale))//2)/scale)
    def button(rect,label,enabled=True):
        box(rect,'#42594a' if enabled else '#293635'); surf=fonts[20].render(label,True,'#d4ded7' if enabled else '#81958c'); screen.blit(surf,surf.get_rect(center=pg.Rect(rect).center))
    controls=[((42,674,190,40),'HINT',pg.K_F1),((244,674,190,40),'GUIDE',pg.K_TAB),((446,674,190,40),'CHECK',pg.K_RETURN),((648,674,190,40),'KEYBOARD',None),((850,674,190,40),'MENU',pg.K_ESCAPE)]
    if portrait:
        controls=[((12,846,166,48),'HINT',pg.K_F1),((187,846,166,48),'GUIDE',pg.K_TAB),((362,846,166,48),'CHECK',pg.K_RETURN),((12,902,254,48),'KEYBOARD',None),((274,902,254,48),'MENU',pg.K_ESCAPE)]
    menu_rects=[(20,380+i*104,500,86) if portrait else (450,286+i*28,330,28) for i in range(3)]
    guide_rects=[((12,790,166,60),pg.K_LEFT),((187,790,166,60),pg.K_RIGHT),((362,790,166,60),pg.K_TAB)] if portrait else [((310,475,190,55),pg.K_LEFT),((535,475,190,55),pg.K_RIGHT),((760,475,190,55),pg.K_TAB)]
    finish_rects=[(16,606,246,52),(278,606,246,52)] if portrait else [(770,300,210,48),(990,300,230,48)]
    input_rect=(12,730,516,76) if portrait else (38,560,1204,62)
    keys=[list('1234567890'),list('QWERTYUIOP'),list('ASDFGHJKL'),list('ZXCVBNM'),['=',':','(',')',',',';','"','>','<','+','-','*','/','.'],['SPACE','DEL','CLEAR','DONE']]
    if portrait:
        keys=[list('1234567890'),list('QWERTYUIOP'),list('ASDFGHJKL'),list('ZXCVBNM'),['=',':','(',')',',',';','"'],['>','<','+','-','*','/','.'],['SPACE','DEL','CLEAR','DONE']]
    keyrects=[]
    for r,row in enumerate(keys):
        kw=min(125 if portrait else 100,(W-20 if portrait else 1140)//len(row)); start=(W-kw*len(row))//2
        for i,k in enumerate(row): keyrects.append((pg.Rect(start+i*kw,(490+r*64 if portrait else 330+r*47),kw-5,(58 if portrait else 43)),k))
    while active:
        await asyncio.sleep(0)
        now=pg.time.get_ticks(); dt=clock.tick(60)/1000
        for ev in pg.event.get():
            if ev.type==pg.VIDEORESIZE:
                
                if not web: display=pg.display.set_mode(ev.size,pg.RESIZABLE)
                continue
            if ev.type==pg.MOUSEBUTTONDOWN and ev.button==1:
                x,y=point(ev.pos); key=None
                if menu:
                    for i in range(3):
                        if pg.Rect(menu_rects[i]).collidepoint(x,y): selected=i; key=pg.K_RETURN; break
                elif guide:
                    for rect,k in guide_rects:
                        if pg.Rect(rect).collidepoint(x,y): key=k
                elif keyboard and not finished:
                    for rect,k in keyrects:
                        if rect.collidepoint(x,y):
                            if k=='DONE': keyboard=False
                            elif k=='DEL': entry=entry[:-1]
                            elif k=='CLEAR': entry=''
                            else: entry=(entry+(' ' if k=='SPACE' else k))[:120]
                            break
                elif finished:
                    if pg.Rect(finish_rects[0]).collidepoint(x,y): key=pg.K_r
                    elif pg.Rect(finish_rects[1]).collidepoint(x,y): key=pg.K_m
                else:
                    if pg.Rect(input_rect).collidepoint(x,y): keyboard=True
                    for rect,label,k in controls:
                        if pg.Rect(rect).collidepoint(x,y):
                            if label=='KEYBOARD': keyboard=True
                            else: key=k
                if key is None: continue
                ev=pg.event.Event(pg.KEYDOWN,key=key)
            if keyboard and not menu and not guide and ev.type==pg.KEYDOWN and ev.key==pg.K_ESCAPE:
                keyboard=False; continue
            if menu:
                if ev.type==pg.QUIT: active=False
                if ev.type==pg.KEYDOWN:
                    if ev.key==pg.K_ESCAPE: active=False
                    elif ev.key in (pg.K_UP,pg.K_w): selected=(selected-1)%3
                    elif ev.key in (pg.K_DOWN,pg.K_s): selected=(selected+1)%3
                    elif ev.key in (pg.K_1,pg.K_2,pg.K_3): selected=ev.key-pg.K_1
                    elif ev.key==pg.K_RETURN:
                        mode=selected; menu=False; guide=False; guide_index=0; started=now
                        level,entry,hint,foxes,eaten,damage,msg,last_bite,finished=reset()
                        if not (web and portrait): pg.key.start_text_input()
                continue
            if guide:
                if ev.type==pg.QUIT: active=False
                if ev.type==pg.KEYDOWN:
                    if ev.key in (pg.K_TAB,pg.K_ESCAPE):
                        guide=False; last_bite=now
                        if not (web and portrait): pg.key.start_text_input()
                    elif ev.key in (pg.K_RIGHT,pg.K_DOWN): guide_index=(guide_index+1)%len(GUIDE)
                    elif ev.key in (pg.K_LEFT,pg.K_UP): guide_index=(guide_index-1)%len(GUIDE)
                continue
            if ev.type==pg.QUIT: active=False
            if ev.type==pg.TEXTINPUT and not finished: entry=(entry+ev.text)[:120]
            if ev.type==pg.KEYDOWN:
                if ev.key==pg.K_ESCAPE: menu=True; keyboard=False; pg.key.stop_text_input(); continue
                if ev.key==pg.K_TAB and not finished and mode!=2:
                    guide=True; keyboard=False; pg.key.stop_text_input(); continue
                if finished and ev.key==pg.K_m: menu=True; keyboard=False; pg.key.stop_text_input(); continue
                if finished and ev.key==pg.K_r: level,entry,hint,foxes,eaten,damage,msg,last_bite,finished=reset(); started=now
                elif not finished:
                    if ev.key==pg.K_BACKSPACE: entry=entry[:-1]
                    if ev.key==pg.K_F1 and mode!=2: hint=min(3,hint+1)
                    if ev.key==pg.K_RETURN:
                        if not entry.strip(): continue
                        try:
                            val=evaluate(entry); target=TASKS[level][3]
                            if isinstance(val,bool) or val!=target: raise ValueError('Wrong result: '+str(val))
                            # Do not let a literal answer bypass the learning task.
                            if not re.search(r'[A-C][2-6]',re.sub(r'"[^"]*"','',entry),re.I): raise ValueError('Use the table cells in your formula')
                            if level in (6,7,8,9) and not re.search(r'\b'+TASKS[level][1].split('(')[0]+r'\s*\(',entry,re.I): raise ValueError('Use the function from the hint')
                            level+=1; keyboard=False; entry=''; hint=0; foxes=[]; eaten=set(); msg='Correct. Foxes have fallen asleep.'; finished=level==len(TASKS)
                        except (ValueError,TypeError,IndexError,ZeroDivisionError,OverflowError) as e:
                            kind=1 if isinstance(e,ZeroDivisionError) else (2 if 'name' in str(e) else 0)
                            foxes.append([random.uniform(95,630),random.uniform(200,460),random.choice([-1,1])*75,kind]); damage+=MODES[mode][2]; last_bite=now; msg=str(e)+' — a fox appeared!'
                            if damage>=100: finished=True
        if menu and portrait:
            screen.fill('#171d21'); text('#REF! FOX',18,18,44,'#e7ae76'); text('SPREADSHEET RECOVERY SYSTEM',20,76,20,'#81958c')
            screen.blit(art,(10,112)); text('SELECT SHIFT',20,350,24,'#e7ae76')
            for i,(name,desc,*_) in enumerate(MODES):
                x,y,w,h=menu_rects[i]; box((x,y,w,h),'#42594a' if selected==i else '#293635'); text(name,x+12,y+9,24,'#e7ae76'); text(desc,x+12,y+45,16)
            text('TAP A MODE TO BEGIN',20,720,24,'#91a89b'); present(); continue
        if menu:
            screen.fill('#171d21'); text('#REF! FOX',38,24,44,'#e7ae76'); text('SPREADSHEET RECOVERY SYSTEM',42,82,16,'#81958c')
            screen.blit(art,(64,112))
            # Menu is drawn over the empty CRT screen area.
            text('SELECT SHIFT',474,264,16,'#81958c')
            for i,(name,desc,*_) in enumerate(MODES):
                text(('> ' if i==selected else '  ')+str(i+1)+'. '+name,462,290+i*28,20,'#e7ae76' if i==selected else '#d4ded7')
            text(MODES[selected][1],64,644,20)
            text('TAP A MODE / UP - DOWN + ENTER',64,681,16,'#91a89b'); present(); continue
        if mode==2 and not finished and now-started>=180000: finished=True; damage=100; msg='Deadline missed.'
        if foxes and not finished and not guide and now-last_bite>max(600,MODES[mode][4]//len(foxes)):
            last_bite=now; damage+=MODES[mode][3]
            choices=list(set(CELLS)-eaten)
            if choices: eaten.add(random.choice(choices))
            if damage>=100: finished=True
        if portrait:
            import textwrap
            def lines(t,x,y,width=40,n=20,color='#d4ded7'):
                for i,line in enumerate(textwrap.wrap(str(t),width)): text(line,x,y+i*(n+4),n,color)
            screen.fill('#171d21'); text('#REF! FOX',12,10,32,'#e7ae76'); text(MODES[mode][0]+(f' / {max(0,180-(now-started)//1000)}s' if mode==2 else ''),14,49,20,'#91a89b')
            text(f'INTEGRITY {max(0,100-damage)}% / FOXES: {len(foxes)}',14,80,20); box((14,110,512,12),'#35423f'); box((14,110,max(0,int(512*(100-damage)/100)),12),'#af6652' if damage>55 else '#84a78b')
            box((12,136,516,330),'#232c30')
            for j,c in enumerate('ABC'): text(c,112+j*154,142,20,'#91a89b')
            for i,row in enumerate([['Product','Price','Qty']]+DATA):
                y=172+i*47; text(i+1,22,y+10,20,'#91a89b')
                for j,v in enumerate(row):
                    x=48+j*158; box((x,y,152,42),'#34413e' if i==0 else '#293635'); key=f'{chr(65+j)}{i+1}'; text('###' if key in eaten else v,x+9,y+8,24,'#d87556' if key in eaten else '#d4ded7')
            for f in foxes:
                if not finished and not guide:
                    f[0]+=f[2]*dt
                    if f[0]<90 or f[0]>675: f[2]*=-1; f[0]=max(90,min(675,f[0]))
                fox(48+(f[0]-90)*.72,190+(f[1]-200)*.91,now//180,f[3])
            box((12,476,516,244),'#232c30')
            if not finished:
                text(f'TASK {level+1:02d} / {len(TASKS)}',24,488,24,'#e7ae76'); lines(TASKS[level][0],24,522,39,20)
                shown=max(hint,1) if mode==0 else hint
                if mode!=2 and shown: lines(TASKS[level][2],24,588,40,16,'#e7ae76')
                if mode!=2 and shown>=2: text(TASKS[level][1].split('(')[0]+'(...)',24,638,16,'#e7ae76')
                if mode!=2 and shown>=3: text('='+TASKS[level][1],24,660,16,'#e7ae76')
                if mode==2: text('No hints. Good luck.',24,588,20,'#91a89b')
            else:
                text('REPORT SAVED' if level==len(TASKS) else 'REPORT DEVOURED',24,500,32,'#e7ae76'); text('Shift complete.' if level==len(TASKS) else 'The foxes demand overtime.',24,548,20); button(finish_rects[0],'RESTART'); button(finish_rects[1],'MENU')
            lotus_color='#84a78b' if damage<50 else '#d6a36e' if damage<80 else '#d87556'
            if mode==1 and not finished and now//650%2: lotus_color='#465a53'
            for i,line in enumerate(LOTUS):
                if mode==2 and not finished and (now//320+i*3)%11 < 2+damage//25: line=line.replace('/', '#').replace(chr(92),'%')
                text(line,392,620+i*13,16,lotus_color)
            box(input_rect,'#293635'); text('FORMULA INPUT ::',22,738,16,'#e7ae76'); text(entry[-35:]+('|' if not finished and now//500%2==0 else ''),22,765,24)
            lines(msg[:100],14,808,50,16,'#e7ae76')
            for rect,label,k in controls: button(rect,label,not finished and (mode!=2 or label not in ('HINT','GUIDE')))
            if keyboard and not finished and not guide:
                box((8,380,524,576),'#171d21'); text('FORMULA KEYBOARD',20,392,24,'#e7ae76'); text(entry[-35:]+'|',20,430,24)
                for rect,k in keyrects: button(rect,k)
            if guide:
                box((8,136,524,800),'#171d21'); pg.draw.rect(screen,'#81958c',(8,136,524,800),2,border_radius=5)
                name,desc,example=GUIDE[guide_index]; text(f'FORMULA GUIDE / {guide_index+1:02d} OF {len(GUIDE):02d}',22,155,24,'#e7ae76'); lines(name,22,220,35,24); lines(desc,22,320,40,20); lines(example,22,430,34,24,'#84a78b'); lines('B2 = column B, row 2. B2:B6 = all cells from B2 through B6.',22,560,40,20,'#91a89b')
                for (rect,k),label in zip(guide_rects,['PREV','NEXT','CLOSE']): button(rect,label)
            present(); continue
        screen.fill('#171d21'); text('#REF! FOX',38,24,44,'#e7ae76'); text('SPREADSHEET RECOVERY SYSTEM',42,82,16,'#81958c'); text(MODES[mode][0]+(f' / {max(0,180-(now-started)//1000)}s' if mode==2 else ''),42,104,16,'#81958c')
        text('FILE INTEGRITY',780,30,20); box((780,58,450,16),'#35423f'); box((780,58,max(0,int(450*(100-damage)/100)),16),'#af6652' if damage>55 else '#84a78b'); text(f'{max(0,100-damage)}%   /   FOXES: {len(foxes)}',780,82,20)
        box((38,126,695,420),'#232c30'); box((750,126,492,420),'#232c30')
        for j,c in enumerate(['','A','B','C']): text(c,55 if j==0 else 91+(j-1)*211+94,143,20,'#91a89b')
        for i,row in enumerate([['Product','Price','Qty']]+DATA):
            y=180+i*54; text(i+1,55,y+12,20,'#91a89b')
            for j,v in enumerate(row):
                x=91+j*211; box((x,y,205,49),'#34413e' if i==0 else '#293635'); key=f'{chr(65+j)}{i+1}'; text('░░░' if key in eaten else v,x+12,y+12,20,'#d87556' if key in eaten else '#d4ded7')
        for f in foxes:
            if not finished and not guide:
                f[0]+=f[2]*dt
                if f[0]<90 or f[0]>675: f[2]*=-1; f[0]=max(90,min(675,f[0]))
            fox(f[0],f[1],now//180,f[3])
        if not finished:
            text(f'TASK {level+1:02d} / {len(TASKS)}',770,149,24,'#e7ae76')
            def wrap(t,x,y,width=40,color='#d4ded7'):
                import textwrap
                for i,line in enumerate(textwrap.wrap(t,width)): text(line,x,y+i*27,20,color)
            wrap(TASKS[level][0],770,190)
            if mode!=2:
                text('F1: hint   TAB: formula guide',770,265,16,'#91a89b')
                shown=max(hint,1) if mode==0 else hint
                if shown: wrap(TASKS[level][2],770,290,37,'#e7ae76')
                if shown>=2: text(TASKS[level][1].split('(')[0]+'(...)',770,355,20,'#e7ae76')
                if shown>=3: text('='+TASKS[level][1],770,385,16,'#e7ae76')
            else: text('No hints. Good luck.',770,265,20,'#91a89b')
        else:
            text('REPORT SAVED' if level==len(TASKS) else 'REPORT DEVOURED',770,170,32,'#e7ae76'); text('Shift complete.' if level==len(TASKS) else 'The foxes demand overtime.',770,240,20); button((770,300,210,48),'RESTART'); button((990,300,230,48),'MENU')
        # Lotus is a live integrity indicator. No rapid full-screen flashes.
        lotus_color='#84a78b' if damage<50 else '#d6a36e' if damage<80 else '#d87556'
        if mode==1 and not finished and now//650%2: lotus_color='#465a53'
        for i,line in enumerate(LOTUS):
            if mode==2 and not finished and (now//320+i*3)%11 < 2+damage//25:
                line=line.replace('/', '#').replace('\\','%'); offset=(i%3-1)*5
            else: offset=0
            text(line,1060+offset,405+i*17,16,lotus_color)
        box((38,560,1204,62),'#293635'); text('FORMULA INPUT ::',52,580,20,'#e7ae76'); text(entry[-66:]+('|' if not finished and now//500%2==0 else ''),260,580,24)
        text(msg[:100],42,640,20,'#e7ae76')
        for rect,label,k in controls: button(rect,label,not finished and (mode!=2 or label not in ('HINT','GUIDE')))
        if keyboard and not finished and not guide:
            box((38,248,1204,426),'#171d21'); text('FORMULA KEYBOARD / DONE to return',60,266,20,'#e7ae76'); text(entry[-75:]+'|',60,300,24)
            for rect,k in keyrects: button(rect,k)
        if guide:
            box((290,150,700,400),'#171d21'); pg.draw.rect(screen,'#81958c',(290,150,700,400),2,border_radius=5)
            name,desc,example=GUIDE[guide_index]
            text(f'FORMULA GUIDE / {guide_index+1:02d} OF {len(GUIDE):02d}',320,180,24,'#e7ae76')
            text(name,320,250,24); text(desc,320,310,20); text(example,320,380,24,'#84a78b'); button((310,475,190,55),'PREV'); button((535,475,190,55),'NEXT'); button((760,475,190,55),'CLOSE')
        present()
    pg.quit()

if __name__=='__main__': asyncio.run(main())
