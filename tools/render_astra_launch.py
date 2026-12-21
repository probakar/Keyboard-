#!/usr/bin/env python3
"""Render an unofficial 23-second GPT-6.3 Astra concept launch film."""
import argparse, math, os, subprocess, sys, wave
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

DURATION = 23.0
FONT_REG = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
FONT_BOLD = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
FONT_MONO = '/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf'

@lru_cache(maxsize=100)
def font(size, kind='reg'):
    return ImageFont.truetype({'reg': FONT_REG, 'bold': FONT_BOLD, 'mono': FONT_MONO}[kind], max(8, int(size)))

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def smooth(x):
    x=clamp(x); return x*x*(3-2*x)
def rise(t,a,b): return smooth((t-a)/(b-a))
def opacity(t,a,b,fade=.28): return clamp(min((t-a)/fade, (b-t)/fade, 1.0))
def mix(a,b,x): return tuple(round(a[i]*(1-x)+b[i]*x) for i in range(3))

class Film:
    def __init__(self, w=1920,h=1080):
        self.w,self.h=w,h
        self.s=w/1920
        self.margin=142
        self.noise=None
    def px(self,x): return int(x*self.s)
    def text(self, d, xy, txt, size, color, kind='reg', anchor=None, spacing=0, align='left'):
        x,y=xy
        x,y=self.px(x),self.px(y)
        if spacing:
            f=font(size*self.s,kind)
            for ch in txt:
                d.text((x,y),ch,font=f,fill=color,anchor=anchor)
                x += d.textlength(ch,font=f)+spacing*self.s
        else:
            d.text((x,y),txt,font=font(size*self.s,kind),fill=color,anchor=anchor,align=align)
    def rounded(self,d,box,r,fill,outline=None,width=1):
        d.rounded_rectangle(tuple(self.px(v) for v in box),radius=self.px(r),fill=fill,outline=outline,width=self.px(width))
    def line(self,d,pts,fill,width=1):
        d.line([(self.px(x),self.px(y)) for x,y in pts],fill=fill,width=max(1,self.px(width)),joint='curve')
    def ellipse(self,d,box,fill,outline=None,width=1):
        d.ellipse(tuple(self.px(v) for v in box),fill=fill,outline=outline,width=max(1,self.px(width)))
    def base(self, color, t):
        # Nearly imperceptible paper-like vignette and grain; keep the mark crisp.
        im=Image.new('RGB',(self.w,self.h),color)
        if self.w >= 1400:
            pix=np.asarray(im,dtype=np.int16).copy()
            yy,xx=np.mgrid[0:self.h,0:self.w]
            cx,cy=self.w*.51,self.h*.46
            rad=np.sqrt(((xx-cx)/(self.w*.75))**2+((yy-cy)/(self.h*.78))**2)
            shade=np.clip((rad-.35)*4.0,0,1)*3.5
            noise=np.random.default_rng(int(t*24)+83).normal(0,0.65,(self.h,self.w,1))
            pix=np.clip(pix-shade[...,None]+noise,0,255).astype('uint8')
            im=Image.fromarray(pix,'RGB')
        return im
    def point(self,d,x,y,r=10,color=(19,19,19),glow=True):
        if glow:
            self.ellipse(d,(x-r*3,y-r*3,x+r*3,y+r*3),(230,235,248))
        self.ellipse(d,(x-r,y-r,x+r,y+r),color)
    def header(self,d,eyebrow,title,t,color=(35,35,35)):
        a=opacity(t,0,DURATION,.5)
        self.text(d,(self.margin,90),eyebrow.upper(),16,color,'mono',spacing=2)
        self.text(d,(self.margin,144),title,28,color,'reg')
    def camera(self,im,t):
        # A single slow, continuous editorial push-in keeps the film feeling filmed,
        # while staying restrained enough for crisp interface typography.
        z=1.0+0.014*clamp(t/DURATION)
        nw,nh=round(self.w*z),round(self.h*z)
        im=im.resize((nw,nh),Image.Resampling.LANCZOS)
        dx=round((nw-self.w)/2+2*math.sin(t*.28)*self.s)
        dy=round((nh-self.h)/2+2*math.cos(t*.21)*self.s)
        return im.crop((dx,dy,dx+self.w,dy+self.h))
    def scene_frame(self,index,t):
        scenes=[self.scene_open,self.scene_expand,self.scene_build,self.scene_perceive,self.scene_persist,self.scene_end]
        return scenes[index](t)
    def render(self,t):
        t=max(0,min(DURATION,t))
        boundaries=[2.25,6.3,10.65,15.15,19.85]
        # Soft 10-frame dissolves replace hard chapter cuts; incoming visuals begin
        # precisely on their spoken beat, with no distracting flash or wipe.
        for i,b in enumerate(boundaries):
            if b-.18 <= t <= b+.18:
                old=self.scene_frame(i,t)
                new=self.scene_frame(i+1,t)
                im=Image.blend(old,new,rise(t,b-.18,b+.18))
                return self.camera(im,t)
        index=sum(t>b for b in boundaries)
        return self.camera(self.scene_frame(index,t),t)
    def scene_open(self,t):
        im=self.base((248,248,246),t); d=ImageDraw.Draw(im)
        cx,cy=960,507
        # Quiet orbiting point and pencil-thin grid.
        for rr,alpha in [(238,(227,229,228)),(330,(235,236,234))]:
            self.ellipse(d,(cx-rr,cy-rr,cx+rr,cy+rr),None,alpha,1)
        self.line(d,[(0,cy),(1920,cy)],(240,240,238),1)
        p=rise(t,.05,1.25)
        self.point(d,cx+math.cos(t*1.15)*145*p,cy+math.sin(t*1.15)*145*p,7+3*math.sin(t*2.7),(17,18,19))
        # Title assembles with restrained vertical drift.
        a=rise(t,.22,.8)
        self.text(d,(self.margin,230+18*(1-a)*self.s),'Meet',30,(74,75,75),'reg')
        name='GPT-6.3 Astra'
        self.text(d,(self.margin,284+24*(1-a)*self.s),name,94,(17,18,19),'bold')
        self.text(d,(self.margin,412),'A new frontier for the work ahead',22,(108,109,108),'reg')
        self.text(d,(self.margin,1003),'GPT-6.3 ASTRA',14,(118,119,117),'mono',spacing=1.8)
        self.text(d,(1777,1003),'01 / 06',14,(118,119,117),'mono')
        return im
    def scene_expand(self,t):
        u=t-2.25; im=self.base((238,239,237),t); d=ImageDraw.Draw(im)
        # Prompt grows into a field of connected work—no fake product UI, just a visual metaphor.
        self.text(d,(self.margin,102),'NOT JUST A PROMPT',16,(85,88,87),'mono',spacing=2)
        a=rise(u,.12,.55)
        self.text(d,(self.margin,172),'Work beyond',58,(20,21,21),'bold')
        self.text(d,(self.margin,244),'the prompt.',58,(20,21,21),'bold')
        # Three clear idea/output cards emerge from a single request.
        cy=534; sx=545
        self.rounded(d,(self.margin,cy-84,sx+225,cy+84),20,(251,251,249),(223,224,222),1)
        self.ellipse(d,(self.margin+22,cy-43,self.margin+32,cy-33),(26,28,29))
        self.text(d,(self.margin+55,cy-55),'Make this real.',21,(33,35,35),'reg')
        self.text(d,(self.margin+55,cy-14),'An idea, in plain language',14,(126,128,126),'reg')
        # connector
        self.line(d,[(sx+240,cy),(sx+330,cy)],(160,165,164),2)
        self.ellipse(d,(sx+317,cy-7,sx+331,cy+7),(30,31,31))
        cards=[('01','Understand'),('02','Create'),('03','Refine')]
        starts=[sx+370,sx+640,sx+910]
        for i,(n,label) in enumerate(cards):
            q=rise(u,.3+i*.18,.85+i*.18)
            x=starts[i]; y=cy-94+18*(1-q)
            self.rounded(d,(x,y,x+228,y+188),18,(250,250,248),(222,224,222),1)
            self.text(d,(x+20,y+22),n,13,(135,137,135),'mono')
            self.text(d,(x+20,y+123),label,20,(31,32,32),'reg')
            # Small bespoke glyphs, each representing a different mode of thought.
            if i==0:
                for k in range(3): self.line(d,[(x+24,y+70+k*12),(x+120+(k%2)*34,y+70+k*12)],(129,147,184),3)
            elif i==1:
                self.rounded(d,(x+27,y+59,x+72,y+97),8,(224,231,240),None)
                self.ellipse(d,(x+85,y+61,x+122,y+98),(227,218,202))
                self.line(d,[(x+134,y+78),(x+190,y+78)],(70,87,123),3)
            else:
                self.ellipse(d,(x+27,y+59,x+66,y+98),None,(92,109,138),3)
                self.line(d,[(x+56,y+92),(x+80,y+114)],(92,109,138),3)
                self.line(d,[(x+105,y+68),(x+191,y+68)],(143,158,179),3)
                self.line(d,[(x+105,y+83),(x+175,y+83)],(203,206,205),3)
        self.text(d,(self.margin,1003),'IDEA → OUTCOME',14,(118,119,117),'mono',spacing=1.6)
        self.text(d,(1777,1003),'02 / 06',14,(118,119,117),'mono')
        return im
    def scene_build(self,t):
        u=t-6.3; im=self.base((20,22,25),t); d=ImageDraw.Draw(im)
        # Subtle cobalt pools around a recreated, clearly illustrative product workflow.
        d.rectangle((0,0,self.w,self.h),fill=(20,22,25))
        # Glow, intentionally restrained.
        if self.w>=1400:
            yy,xx=np.mgrid[0:self.h,0:self.w]
            rad=((xx-self.w*.78)/(self.w*.65))**2+((yy-self.h*.43)/(self.h*.75))**2
            g=np.clip(1-rad,0,1)*10
            p=np.zeros((self.h,self.w,3),dtype=np.uint8); p[:,:,0]=13; p[:,:,1]=17; p[:,:,2]=(22+g).astype(np.uint8)
            im=Image.fromarray(p,'RGB'); d=ImageDraw.Draw(im)
        self.text(d,(self.margin,88),'FROM CONTEXT TO CREATION',15,(179,184,193),'mono',spacing=2)
        self.text(d,(self.margin,140),'Codebase to',39,(244,245,246),'bold')
        self.text(d,(self.margin,190),'working software.',39,(244,245,246),'bold')
        # Split-pane code editor and product preview, clean and readable at a glance.
        x0,y0=260,326; x1,y1=1660,864
        self.rounded(d,(x0,y0,x1,y1),20,(30,33,38),(59,63,70),1)
        self.rounded(d,(x0,y0,x1,y0+54),20,(37,40,45),None)
        d.rectangle((self.px(x0),self.px(y0+31),self.px(x1),self.px(y0+54)),fill=(37,40,45))
        for i,c in enumerate([(240,103,99),(241,186,76),(99,194,143)]): self.ellipse(d,(x0+22+i*22,y0+22,x0+31+i*22,y0+31),c)
        self.text(d,(x0+110,y0+16),'project / site.tsx',14,(171,177,184),'mono')
        self.text(d,(x1-214,y0+18),'ILLUSTRATIVE UI',10,(138,148,160),'mono',spacing=1)
        # Code pane
        self.line(d,[(x0+630,y0+54),(x0+630,y1)],(57,61,67),1)
        self.text(d,(x0+32,y0+91),'01',13,(105,113,121),'mono')
        code=[('const','  route = await inspectProject();'),('const','  layout = inferConventions(route);'),('return','  buildSite(layout, brief);')]
        for i,(kw,rest) in enumerate(code):
            y=y0+108+i*46
            self.text(d,(x0+74,y),kw,16,(170,183,235),'mono')
            self.text(d,(x0+145,y),rest,16,(211,216,220),'mono')
        # Slightly moving syntax cursor and completion indicator.
        q=rise(u,.2,2.7)
        cursor_x=x0+78+q*465
        self.rounded(d,(cursor_x,y0+244,cursor_x+7,y0+270),2,(153,176,242),None)
        self.text(d,(x0+32,y0+330),'03',13,(105,113,121),'mono')
        for i,w in enumerate([388,344,266]):
            self.rounded(d,(x0+74,y0+339+i*24,x0+74+w,y0+345+i*24),3,(69,79,91),None)
        # Preview pane: restrained invented illustrative website output.
        rx=x0+650; self.rounded(d,(rx,y0+76,x1-20,y1-22),14,(244,243,239),None)
        self.text(d,(rx+30,y0+98),'FIELDNOTES',12,(48,55,53),'bold',spacing=1.4)
        self.text(d,(rx+31,y0+166),'A place to',25,(34,38,37),'bold')
        self.text(d,(rx+31,y0+201),'think clearly.',25,(34,38,37),'bold')
        self.text(d,(rx+31,y0+247),'Gather the work. See the whole picture.',11,(112,115,111),'reg')
        self.rounded(d,(rx+31,y0+294,rx+166,y0+333),7,(36,46,42),None)
        self.text(d,(rx+52,y0+305),'Explore',11,(247,247,244),'reg')
        # Organic editorial image block, drawn as clean vector geometry.
        self.rounded(d,(rx+230,y0+108,x1-46,y1-52),12,(218,222,216),None)
        # abstract hillside / sky
        self.ellipse(d,(rx+303,y0+130,rx+353,y0+180),(227,187,121))
        self.line(d,[(rx+230,y0+315),(rx+340,y0+213),(rx+400,y0+265),(rx+485,y0+194),(x1-46,y0+305)],(120,137,119),19)
        self.line(d,[(rx+230,y0+360),(rx+363,y0+277),(rx+453,y0+343),(x1-46,y0+275)],(98,117,106),13)
        self.text(d,(self.margin,928),'FOLLOWS YOUR PROJECT. BUILDS THE NEXT THING.',14,(177,182,188),'mono',spacing=1.3)
        self.text(d,(1777,1003),'03 / 06',14,(160,165,171),'mono')
        return im
    def scene_perceive(self,t):
        u=t-10.65; im=self.base((246,247,246),t); d=ImageDraw.Draw(im)
        self.text(d,(self.margin,87),'A NEW WAY TO UNDERSTAND',15,(91,96,96),'mono',spacing=2)
        self.text(d,(self.margin,138),'Motion.',42,(24,25,26),'bold')
        self.text(d,(self.margin,190),'Sound.',42,(24,25,26),'bold')
        # Video object on an airy field; sampled time indicates motion, waveform shows sound.
        fx,fy,fw,fh=650,224,960,520
        self.rounded(d,(fx,fy,fx+fw,fy+fh),24,(23,26,31),None)
        # Three time slices with an animated luminous subject moving through the frame.
        pan=math.sin(u*1.25)*22
        for i in range(3):
            xx=fx+34+i*290; yy=fy+38
            self.rounded(d,(xx,yy,xx+270,yy+204),14,(37,42,48),None)
            # scenery bands
            self.line(d,[(xx+8,yy+158),(xx+86,yy+108),(xx+139,yy+142),(xx+200,yy+83),(xx+262,yy+126)],(72,86,91),8)
            # animated disc / subject traverses spatially and changes position across frames
            qx=xx+122+math.sin(u*1.8+i*.8)*42+pan*.28
            qy=yy+95+math.cos(u*1.5+i*.68)*21
            self.ellipse(d,(qx-24,qy-24,qx+24,qy+24),(139,169,207))
            self.ellipse(d,(qx-8,qy-8,qx+8,qy+8),(241,239,225))
            self.text(d,(xx+12,yy+174),f'00:0{i+1}',11,(164,169,173),'mono')
        # Sound waveform ticks breathe in pace with an imagined clip.
        mid=fy+335; count=72
        for i in range(count):
            x=fx+40+i*(fw-80)/(count-1)
            env=(.25+.75*abs(math.sin(i*.22+u*3.1)))*(.68+.32*math.sin(i*.09+u*1.5)**2)
            h=10+48*env
            self.rounded(d,(x-2,mid-h,x+2,mid+h),2,(114,147,198) if i%5 else (185,204,235),None)
        self.text(d,(fx+36,fy+425),'VIDEO + AUDIO',12,(163,170,179),'mono',spacing=1.2)
        # The decisive line stays short enough to read, mirrors VO exactly.
        self.text(d,(self.margin,820),'Not just words.',22,(43,46,47),'reg')
        self.text(d,(self.margin,858),'Not just frames.',22,(43,46,47),'reg')
        self.text(d,(self.margin,1003),'PERCEIVES MOTION + SOUND',14,(118,119,117),'mono',spacing=1.4)
        self.text(d,(1777,1003),'04 / 06',14,(118,119,117),'mono')
        return im
    def scene_persist(self,t):
        u=t-15.15; im=self.base((244,244,241),t); d=ImageDraw.Draw(im)
        self.text(d,(self.margin,89),'FOR THE LONG WAY THROUGH',15,(92,94,92),'mono',spacing=2)
        self.text(d,(self.margin,144),'Persistent mode.',49,(21,22,22),'bold')
        self.text(d,(self.margin,211),'Keep working. Keep getting closer.',22,(105,107,104),'reg')
        # Closed cycle with checkpoints; progress genuinely loops, not an endless fake spinner.
        cx,cy=960,566; rad=197
        # arc segments with a subtle, readable 3-step circular rhythm
        points=[]
        for i in range(121):
            ang=-math.pi/2+i/120*math.pi*2
            points.append((cx+rad*math.cos(ang),cy+rad*math.sin(ang)))
        self.line(d,points,(220,222,219),3)
        active=(u*1.45)%(math.pi*2)
        arc=[]
        for i in range(121):
            ang=-math.pi/2+i/120*math.pi*2
            arc.append((cx+rad*math.cos(ang),cy+rad*math.sin(ang)))
            if i/120*math.pi*2 <= active:
                pass
        active_pts=arc[:max(2,int(active/(math.pi*2)*120)+1)]
        if len(active_pts)>1: self.line(d,active_pts,(73,91,123),5)
        labels=[('TRY',-math.pi/2),('TEST',math.pi/6),('REFINE',5*math.pi/6)]
        for label,ang in labels:
            x=cx+rad*math.cos(ang); y=cy+rad*math.sin(ang)
            self.ellipse(d,(x-43,y-43,x+43,y+43),(248,248,246),(210,213,209),2)
            self.text(d,(x,y),label,12,(53,61,71),'mono',anchor='mm')
        a=-math.pi/2+active
        self.ellipse(d,(cx+rad*math.cos(a)-10,cy+rad*math.sin(a)-10,cx+rad*math.cos(a)+10,cy+rad*math.sin(a)+10),(46,59,77))
        self.ellipse(d,(cx-58,cy-58,cx+58,cy+58),(25,27,28))
        self.text(d,(cx,cy-8),'Astra',18,(250,250,248),'reg',anchor='mm')
        self.text(d,(cx,cy+18),'at work',12,(189,193,193),'reg',anchor='mm')
        # Quiet checkpoint bar / live trace.
        self.text(d,(self.margin,945),'QUESTION  →  TEST  →  LEARN  →  REFINE',13,(112,115,112),'mono',spacing=1.25)
        self.text(d,(1777,1003),'05 / 06',14,(118,119,117),'mono')
        return im
    def scene_end(self,t):
        u=t-19.85; im=self.base((250,250,248),t); d=ImageDraw.Draw(im)
        # A final point settles into a quiet, confident lockup.
        cx,cy=960,347
        self.ellipse(d,(cx-132,cy-132,cx+132,cy+132),None,(233,234,231),2)
        self.ellipse(d,(cx-87,cy-87,cx+87,cy+87),None,(239,240,237),1)
        self.point(d,cx,cy,15,(20,22,22))
        a=rise(u,.05,.65)
        name='GPT-6.3 Astra'
        self.text(d,(960,534+16*(1-a)*self.s),name,73,(19,20,20),'bold',anchor='mt')
        self.text(d,(960,647),'Expand what you can build.',27,(82,84,82),'reg',anchor='mt')
        self.text(d,(960,775),'OPENAI',14,(87,89,88),'mono',anchor='mt',spacing=2)
        self.line(d,[(860,823),(1060,823)],(216,217,214),1)
        self.text(d,(960,849),'Unofficial concept film · not an OpenAI production',12,(142,144,141),'reg',anchor='mt')
        self.text(d,(1777,1003),'06 / 06',14,(118,119,117),'mono')
        return im

def make_music(path,seconds=23,rate=48000):
    n=int(seconds*rate); t=np.arange(n,dtype=np.float64)/rate
    # Warm, restrained original ambient bed: open fifths, soft harmonics, gentle pulse and tiny glass ticks.
    chord_sets=[(110.00,164.81,220.00,261.63),(87.31,130.81,174.61,220.00),(130.81,196.00,261.63,329.63),(98.00,146.83,196.00,246.94)]
    chord_idx=np.minimum((t//5.75).astype(int),3)
    pad=np.zeros(n)
    for ci,tones in enumerate(chord_sets):
        mask=(chord_idx==ci).astype(float)
        # fade chord edges gracefully
        local=t-ci*5.75
        env=np.minimum(clamp(1),np.ones(n)) if False else np.ones(n)
        env*=np.clip(local/.8,0,1)*np.clip((5.75-local)/.8,0,1)
        for j,f in enumerate(tones):
            # slight beating yields a human, non-clinical warmth
            pad += mask*env*(np.sin(2*np.pi*f*t)+.24*np.sin(2*np.pi*(f*2.003)*t))*(.010/(1+j*.22))
    pulse=(np.sin(2*np.pi*55*t)+.30*np.sin(2*np.pi*82.4*t))
    beat=(np.sin(2*np.pi*(t%1.45)*2.3)**8)
    bass=pulse*beat*.016
    # Sparse soft glassy notes align with scene punctuation.
    pluck=np.zeros(n)
    for onset,f in [(0.25,523.25),(2.2,659.25),(6.35,783.99),(10.72,659.25),(15.2,587.33),(19.9,783.99),(21.05,1046.5)]:
        k=int(onset*rate); length=min(int(.7*rate),n-k)
        if length>0:
            q=np.arange(length)/rate
            pluck[k:k+length]+=.011*np.sin(2*np.pi*f*q)*np.exp(-q*5.0)*np.sin(np.pi*np.minimum(q/.7,1))
    mono=pad+bass+pluck
    fade=np.minimum(np.clip(t/.65,0,1),np.clip((seconds-t)/1.0,0,1))
    mono*=fade
    # gentle stereo width through phase-offset, quieter upper partial
    l=mono; r=mono*.96+np.sin(2*np.pi*329.63*t+0.2)*.003*fade
    stereo=np.stack([l,r],axis=1)
    pcm=np.clip(stereo*32767,-32768,32767).astype('<i2')
    with wave.open(path,'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(rate); w.writeframes(pcm.tobytes())

def render_video(output, w,h,fps, vo, draft=False):
    try:
        import imageio_ffmpeg
        ffmpeg=imageio_ffmpeg.get_ffmpeg_exe()
    except Exception as e:
        raise RuntimeError('imageio-ffmpeg is required to render the MP4') from e
    film=Film(w,h); count=round(DURATION*fps)
    cmd=[ffmpeg,'-y','-hide_banner','-loglevel','error','-f','rawvideo','-vcodec','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-r',str(fps),'-i','-','-an','-c:v','libx264','-preset','ultrafast' if draft else 'medium','-crf','26' if draft else '17','-pix_fmt','yuv420p','-movflags','+faststart',output]
    p=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    try:
        for i in range(count):
            t=i/fps
            p.stdin.write(np.asarray(film.render(t),dtype=np.uint8).tobytes())
        p.stdin.close()
        code=p.wait()
        if code: raise RuntimeError(f'ffmpeg video encoding failed ({code})')
    except Exception:
        p.kill(); raise

def mux_audio(video,vo,music,out):
    import imageio_ffmpeg
    ffmpeg=imageio_ffmpeg.get_ffmpeg_exe()
    cmd=[ffmpeg,'-y','-hide_banner','-loglevel','error','-i',video,'-i',vo,'-i',music,
         '-filter_complex','[1:a]volume=1.22,adelay=120|120[voice];[2:a]volume=0.9[bed];[voice][bed]amix=inputs=2:duration=longest:normalize=0,alimiter=limit=0.92,afade=t=out:st=22:d=1[a]',
         '-map','0:v:0','-map','[a]','-c:v','copy','-c:a','aac','-b:a','192k','-t',str(DURATION),'-movflags','+faststart',out]
    subprocess.run(cmd,check=True)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--draft',action='store_true')
    ap.add_argument('--final',action='store_true')
    ap.add_argument('--voice',default='artifacts/astra_vo.wav')
    args=ap.parse_args()
    os.makedirs('artifacts',exist_ok=True)
    music='artifacts/astra_music.wav'; make_music(music)
    if args.draft:
        raw='artifacts/astra_draft_video.mp4'
        render_video(raw,960,540,12,args.voice,True)
        mux_audio(raw,args.voice,music,'artifacts/astra_draft.mp4')
        print('Draft rendered: artifacts/astra_draft.mp4')
    if args.final or not args.draft:
        raw='artifacts/astra_final_video.mp4'
        render_video(raw,1920,1080,24,args.voice,False)
        mux_audio(raw,args.voice,music,'artifacts/GPT-6.3_Astra_launch_film.mp4')
        print('Final rendered: artifacts/GPT-6.3_Astra_launch_film.mp4')
if __name__=='__main__': main()
