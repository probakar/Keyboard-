#!/usr/bin/env node
/**
 * Node.js / SVG motion-design renderer for the Astra concept film.
 * It produces every frame as vector artwork, rasterizes with sharp, and pipes
 * frames into the bundled FFmpeg encoder. No generated-image models are used.
 */
import sharp from 'sharp';
import { spawn, spawnSync } from 'node:child_process';
import { once } from 'node:events';
import fs from 'node:fs';
import path from 'node:path';
import process from 'node:process';

const ROOT = path.resolve(import.meta.dirname, '..');
const OUT = path.join(ROOT, 'artifacts');
const DURATION = 23;
const BOUNDARIES = [2.22, 6.25, 10.66, 15.12, 19.86];
const COLORS = {
  paper: '#f8f8f6', ink: '#151719', slate: '#626a70', blue: '#809bca',
  pale: '#e6edf6', pale2: '#f0f3f6', line: '#dfe2e1', night: '#171b22',
};
const esc = x => String(x).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const clamp = x => Math.max(0, Math.min(1, x));
const ease = x => { x=clamp(x); return x*x*(3-2*x); };
const remap = (t,a,b) => ease((t-a)/(b-a));
const n = x => Number(x).toFixed(2);
const text = (x,y,str,size=24,fill=COLORS.ink,weight=400,extra='') => `<text x="${n(x)}" y="${n(y)}" fill="${fill}" font-family="DejaVu Sans, Arial, sans-serif" font-size="${size}" font-weight="${weight}" ${extra}>${esc(str)}</text>`;
const mono = (x,y,str,size=15,fill=COLORS.slate,extra='') => `<text x="${n(x)}" y="${n(y)}" fill="${fill}" font-family="DejaVu Sans Mono, monospace" font-size="${size}" letter-spacing="1.7" ${extra}>${esc(str)}</text>`;
const rr = (x,y,w,h,r,fill,stroke='none',sw=1,extra='') => `<rect x="${n(x)}" y="${n(y)}" width="${n(w)}" height="${n(h)}" rx="${r}" fill="${fill}" stroke="${stroke}" stroke-width="${sw}" ${extra}/>`;
const circle = (x,y,r,fill,opacity=1,stroke='none',sw=1) => `<circle cx="${n(x)}" cy="${n(y)}" r="${n(r)}" fill="${fill}" opacity="${n(opacity)}" stroke="${stroke}" stroke-width="${sw}"/>`;
const line = (x1,y1,x2,y2,stroke,width=1,opacity=1,extra='') => `<path d="M${n(x1)} ${n(y1)}L${n(x2)} ${n(y2)}" fill="none" stroke="${stroke}" stroke-width="${width}" opacity="${n(opacity)}" stroke-linecap="round" ${extra}/>`;
const pill = (x,y,label,fill='#ffffff',ink='#555c62',w=label.length*9+30) => `${rr(x,y,w,34,17,fill,'#dfe2e1')}<text x="${x+w/2}" y="${y+22}" text-anchor="middle" fill="${ink}" font-family="DejaVu Sans Mono, monospace" font-size="12" letter-spacing="1.1">${esc(label)}</text>`;

function defs(){return `<defs>
  <linearGradient id="paper" x2=".9" y2="1"><stop stop-color="#fbfbf9"/><stop offset="1" stop-color="#f0f1ef"/></linearGradient>
  <linearGradient id="night" x2="1" y2="1"><stop stop-color="#171b22"/><stop offset=".55" stop-color="#222a35"/><stop offset="1" stop-color="#101317"/></linearGradient>
  <linearGradient id="glass" x2="1" y2="1"><stop stop-color="#dde7f6"/><stop offset="1" stop-color="#c5d4e9"/></linearGradient>
  <linearGradient id="land" x2=".8" y2="1"><stop stop-color="#dfcbb4"/><stop offset=".52" stop-color="#aebcb5"/><stop offset="1" stop-color="#667d76"/></linearGradient>
  <radialGradient id="halo"><stop stop-color="#afc3e3" stop-opacity=".45"/><stop offset="1" stop-color="#afc3e3" stop-opacity="0"/></radialGradient>
  <filter id="shadow" x="-20%" y="-30%" width="140%" height="170%"><feDropShadow dx="0" dy="22" stdDeviation="25" flood-color="#151a22" flood-opacity=".15"/></filter>
  <filter id="glow" x="-100%" y="-100%" width="300%" height="300%"><feGaussianBlur stdDeviation="22"/></filter>
  <clipPath id="preview"><rect x="1000" y="374" width="554" height="396" rx="18"/></clipPath>
  <clipPath id="media"><rect x="504" y="256" width="1130" height="500" rx="28"/></clipPath>
</defs>`;}

function footer(label, idx, light=true){
 const c=light?'#808582':'#aab1ba';
 return `${mono(150,1014,label.toUpperCase(),13,c)}${mono(1703,1014,`${String(idx).padStart(2,'0')} / 06`,13,c)}`;
}
function orb(x,y,r,t,color=COLORS.blue){
 const breathe=1+.045*Math.sin(t*2.0);
 return `${circle(x,y,r*2.3,'url(#halo)',.75)}${circle(x,y,r*1.42,'none',1,'#aabbd4',1)}${circle(x,y,r*breathe,color)}${circle(x,y,r*.31,'#fff',.92)}`;
}
function scene1(t){
 const a=remap(t,.08,.72); const ox=1475-185*remap(t,.2,1.85), oy=397+27*Math.sin(t*1.12);
 let s=`<rect width="1920" height="1080" fill="url(#paper)"/>`;
 s+=`<path d="M0 540H1920" stroke="#e7e9e6" stroke-width="1"/>`;
 for(const r of [105,194,287]) s+=circle(ox,oy,r,'none',.62,'#dfe4e6',1.2);
 s+=orb(ox,oy,11,t);
 s+=`<g opacity="${n(a)}" transform="translate(0 ${n((1-a)*22)})">`;
 s+=mono(180,242,'OPENAI  /  FRONTIER MODEL',15,'#6e7475');
 s+=text(176,390,'GPT-6.3',105,COLORS.ink,650,'letter-spacing="-5"');
 s+=text(176,505,'Astra',105,COLORS.ink,650,'letter-spacing="-5"');
 s+=line(181,552,276,552,COLORS.blue,3,.9);
 s+=text(180,608,'A new frontier for the work ahead.',24,'#707679',400);
 s+='</g>';
 return s+footer('GPT-6.3 Astra',1);
}
function scene2(t){
 const u=t-BOUNDARIES[0];
 let s=`<rect width="1920" height="1080" fill="#f2f3f1"/>`;
 s+=`<ellipse cx="1300" cy="580" rx="710" ry="490" fill="url(#halo)" opacity=".55"/>`;
 s+=mono(150,115,'BUILT FOR THE WORK THAT DOESN’T FIT',15,'#70777a');
 const a=remap(u,.03,.6);
 s+=`<g opacity="${n(a)}" transform="translate(0 ${n(18*(1-a))})">`;
 s+=text(150,220,'Beyond the',58,COLORS.ink,620,'letter-spacing="-2"');
 s+=text(150,292,'prompt.',58,COLORS.ink,620,'letter-spacing="-2"');
 s+=text(153,347,'One request can open into a larger line of work.',19,'#6f7779',400);
 s+='</g>';
 // A single intent fans out into distinct, connected work artifacts.
 const cy=618, px=207, py=cy-73;
 s+=`<g filter="url(#shadow)" opacity="${n(remap(u,.16,.72))}">`;
 s+=rr(px,py,346,146,20,'#fff','#e3e5e2');
 s+=circle(px+31,py+34,6,COLORS.ink);
 s+=text(px+53,py+41,'“Make this real.”',20,'#252a2c',500);
 s+=text(px+30,py+93,'IDEA  →  WORK',12,'#838b8c',500,'letter-spacing="1.5"');
 s+='</g>';
 const nodes=[{x:812,label:'Understand',glyph:'⌕'},{x:1120,label:'Create',glyph:'✳'},{x:1428,label:'Refine',glyph:'↗'}];
 const pathEnd=nodes.map(q=>`${q.x-108},${cy}`).join(' ');
 s+=`<path d="M${px+346} ${cy} C650 ${cy},700 ${cy},${nodes[0].x-112} ${cy}" fill="none" stroke="#aab7ca" stroke-width="2" opacity=".85"/>`;
 s+=`<path d="M${nodes[0].x+112} ${cy} C1000 ${cy},1015 ${cy},${nodes[1].x-112} ${cy} M${nodes[1].x+112} ${cy} C1310 ${cy},1320 ${cy},${nodes[2].x-112} ${cy}" fill="none" stroke="#c6cfd7" stroke-width="2"/>`;
 for(let i=0;i<nodes.length;i++){
   const q=nodes[i], reveal=remap(u,.38+i*.15,.95+i*.15), lift=(1-reveal)*22;
   s+=`<g opacity="${n(reveal)}" transform="translate(0 ${n(lift)})" filter="url(#shadow)">`;
   s+=rr(q.x-112,cy-90,224,180,22,'#fff','#e1e4e2');
   s+=circle(q.x,cy-26,28,'#edf2f8');
   s+=text(q.x,cy-17,q.glyph,30,'#50658a',500,'text-anchor="middle"');
   s+=mono(q.x-78,cy+51,`0${i+1}`,12,'#a1a8a8');
   s+=text(q.x-52,cy+52,q.label,18,'#2b3031',500);
   s+='</g>';
 }
 s+=footer('Intent → outcome',2);
 return s;
}
function scene3(t){
 const u=t-BOUNDARIES[1];
 let s=`<rect width="1920" height="1080" fill="url(#night)"/>`;
 s+=`<ellipse cx="1510" cy="320" rx="500" ry="460" fill="url(#halo)" opacity=".27"/>`;
 s+=mono(150,104,'PROJECT CONTEXT  /  CODE → WORKING SOFTWARE',15,'#aeb6c0');
 s+=text(150,183,'Follow the codebase.',41,'#f4f5f6',600,'letter-spacing="-1.3"');
 s+=text(150,237,'Build the next thing.',41,'#f4f5f6',600,'letter-spacing="-1.3"');
 const slide=1-remap(u,.05,.55);
 // Interface is explicitly an illustrative visualization, not a purported product capture.
 s+=`<g transform="translate(${n(24*slide)} ${n((1-remap(u,.08,.85))*18)})" opacity="${n(remap(u,.1,.76))}" filter="url(#shadow)">`;
 s+=rr(215,319,1490,548,24,'#20242a','#434b54');
 s+=rr(215,319,1490,56,24,'#2a2e35');
 s+=`<path d="M215 347Q215 319 243 319H1677Q1705 319 1705 347V375H215Z" fill="#2a2e35"/>`;
 for(let i=0;i<3;i++) s+=circle(249+i*22,347,5,['#ec8881','#e4bd74','#81b696'][i]);
 s+=mono(325,352,'project / site.tsx',13,'#aeb5bd');
 s+=mono(1495,352,'ILLUSTRATIVE UI',11,'#9ea9b8');
 s+=`<path d="M875 375V867" stroke="#454b52"/>`;
 // Code panel, with one smoothly advancing highlight.
 s+=mono(258,424,'01',13,'#7d8995');
 const code=[['const',' project = inspectCodebase();'],['const',' rules = followConventions(project);'],['const',' page = build(brief, rules);'],['await',' runTests(page);']];
 for(let i=0;i<code.length;i++){
   const y=438+i*55, frac=remap(u,.38+i*.23,1.15+i*.23), w=390+(i%2)*32;
   s+=`<g opacity="${n(.45+.55*frac)}">`;
   s+=mono(305,y,code[i][0],15,'#b4c7ee');
   s+=mono(371,y,code[i][1],15,'#d0d6dd');
   s+=`</g>`;
   s+=rr(303,y+15,w*frac,3,2,'#7488b4');
 }
 s+=rr(258,719,148,34,17,'#364154');
 s+=circle(278,736,5,'#9cccae');
 s+=mono(293,741,'tests passing',12,'#cad3de');
 // Created site preview with a composed editorial image, not stock/generative imagery.
 s+=rr(902,395,774,445,18,'#f7f6f2');
 s+=text(946,441,'FIELDNOTES',12,'#49524d',600,'letter-spacing="2.2"');
 s+=text(946,526,'A place to',29,'#212724',650,'letter-spacing="-.8"');
 s+=text(946,565,'think clearly.',29,'#212724',650,'letter-spacing="-.8"');
 s+=text(946,601,'A thoughtful space for your next idea.',14,'#707873');
 s+=rr(946,631,117,36,7,'#303c36');
 s+=text(969,655,'Explore',12,'#f6f7f3',500);
 s+=`<g clip-path="url(#preview)">`;
 s+=`<rect x="1162" y="395" width="514" height="445" fill="url(#land)"/>`;
 s+=circle(1480,473,45,'#e9c987',.92);
 s+=`<path d="M1150 692L1301 559L1390 628L1492 510L1685 667V840H1150Z" fill="#788e81"/>`;
 s+=`<path d="M1150 741L1314 626L1407 705L1547 595L1692 731V844H1150Z" fill="#536c63"/>`;
 s+=`<path d="M1154 782L1302 736L1395 757L1552 696L1690 766V844H1154Z" fill="#41574f" opacity=".88"/>`;
 s+=`<g opacity=".22" fill="#fff"><circle cx="1220" cy="453" r="2"/><circle cx="1260" cy="469" r="1.6"/><circle cx="1399" cy="442" r="1.7"/><circle cx="1604" cy="477" r="1.5"/><circle cx="1544" cy="445" r="2"/></g>`;
 s+='</g></g>';
 s+=footer('Illustrative workflow',3,false);
 return s;
}
function scene4(t){
 const u=t-BOUNDARIES[2];
 let s=`<rect width="1920" height="1080" fill="#f5f6f5"/>`;
 s+=`<ellipse cx="1190" cy="540" rx="740" ry="490" fill="url(#halo)" opacity=".38"/>`;
 s+=mono(150,112,'NATIVE AUDIO + VIDEO UNDERSTANDING',15,'#6d7579');
 s+=text(150,219,'Motion.',51,'#1b1f21',620,'letter-spacing="-1.5"');
 s+=text(150,279,'Sound.',51,'#1b1f21',620,'letter-spacing="-1.5"');
 s+=text(153,331,'Read the moment, not only the frame.',18,'#727a7d');
 const x=527,y=237,w=1115,h=515;
 s+=`<g filter="url(#shadow)">${rr(x,y,w,h,28,'#171b22','#343b44')}</g>`;
 // Time-linked frame strip: the same subject moves across each keyframe.
 for(let i=0;i<3;i++){
   const fx=x+34+i*350, fy=y+35, fw=322, fh=229;
   s+=rr(fx,fy,fw,fh,18,'#252c35');
   s+=`<path d="M${fx+14} ${fy+175}L${fx+76} ${fy+133}L${fx+144} ${fy+156}L${fx+212} ${fy+99}L${fx+306} ${fy+142}" fill="none" stroke="#66747d" stroke-width="5" stroke-linecap="round"/>`;
   const phase=u*1.65+i*.92, bx=fx+124+Math.sin(phase)*41, by=fy+102+Math.cos(phase*.8)*20;
   s+=`<circle cx="${n(bx)}" cy="${n(by)}" r="43" fill="#93a9ca" opacity=".18" filter="url(#glow)"/>`;
   s+=circle(bx,by,25,'#99b3d7',.98);
   s+=circle(bx,by,8,'#f4f2e8',1);
   s+=mono(fx+20,fy+209,`00:0${i+1}`,11,'#aeb6be');
 }
 // One flowing signal makes the sound waveform feel alive, not a static sticker.
 const mid=y+358;
 for(let i=0;i<95;i++){
   const xx=x+44+i*10.9;
   const env=.2+.8*Math.abs(Math.sin(i*.21+u*3.25))*(.72+.28*Math.sin(i*.075+u*1.3)**2);
   const hh=7+60*env;
   const opacity=.55+.45*Math.sin(i*.17+u*2)**2;
   s+=`<path d="M${n(xx)} ${n(mid-hh)}V${n(mid+hh)}" stroke="${i%7===0?'#c9d8ee':'#7794bd'}" stroke-width="3.5" stroke-linecap="round" opacity="${n(opacity)}"/>`;
 }
 s+=mono(x+36,y+456,'TIME',11,'#aeb6be');
 s+=text(153,702,'It connects movement,',20,'#3a4347',400);
 s+=text(153,736,'speech and sound.',20,'#3a4347',400);
 s+=footer('Motion + sound, in context',4);
 return s;
}
function scene5(t){
 const u=t-BOUNDARIES[3];
 let s=`<rect width="1920" height="1080" fill="#f3f3f0"/>`;
 s+=`<ellipse cx="960" cy="623" rx="770" ry="410" fill="url(#halo)" opacity=".27"/>`;
 s+=mono(150,110,'PERSISTENT MODE  /  CODEX + RESPONSES API',15,'#70777a');
 s+=text(150,204,'Keep going.',51,'#1a1d1f',620,'letter-spacing="-1.7"');
 s+=text(150,267,'Past the first answer.',51,'#1a1d1f',620,'letter-spacing="-1.7"');
 s+=text(153,322,'Test, learn, revisit assumptions, refine.',18,'#727a7d');
 // Iteration cycle with deliberate checkpoints and a steadily advancing review token.
 const cx=1035,cy=617,rx=350,ry=217;
 const p0=[cx,cy-ry],p1=[cx+rx*.89,cy-ry*.31],p2=[cx+rx*.55,cy+ry*.81],p3=[cx-rx*.55,cy+ry*.81],p4=[cx-rx*.89,cy-ry*.31];
 let path=`M${n(p0[0])} ${n(p0[1])}`;
 for(const p of [p1,p2,p3,p4,p0]) path+=` Q${n((cx+p[0])/2+((p[1]-cy)*.08))} ${n((cy+p[1])/2-((p[0]-cx)*.06))} ${n(p[0])} ${n(p[1])}`;
 s+=`<path d="${path}" fill="none" stroke="#d2d8dc" stroke-width="3" stroke-dasharray="2 10" stroke-linecap="round"/>`;
 // Progress arc advances continuously around the path.
 const theta=-Math.PI/2+(u*1.06)%(2*Math.PI);
 const hx=cx+rx*Math.cos(theta), hy=cy+ry*Math.sin(theta);
 s+=`<ellipse cx="${cx}" cy="${cy}" rx="${rx}" ry="${ry}" fill="none" stroke="#7087ad" stroke-width="4" stroke-dasharray="${n(2*Math.PI*rx*clamp((u*1.06)%(2*Math.PI)/(2*Math.PI)))} ${n(2*Math.PI*rx)}" transform="rotate(-90 ${cx} ${cy})" opacity=".72"/>`;
 const nodes=[['TRY',p0[0],p0[1]],['CHECK',p2[0],p2[1]],['REFINE',p4[0],p4[1]]];
 for(const [lab,x,y] of nodes){
   s+=circle(x,y,51,'#fff',1,'#d9dfe0',2);
   s+=mono(x-lab.length*4.2,y+5,lab,12,'#4d5f7a');
 }
 s+=circle(cx,cy,91,'#1c2023');
 s+=circle(cx,cy,106,'none',1,'#c8d1db',1.4);
 s+=text(cx,cy-3,'ASTRA',17,'#f4f5f3',500,'text-anchor="middle" letter-spacing="2"');
 s+=text(cx,cy+25,'at work',14,'#bbc3ca',400,'text-anchor="middle"');
 s+=circle(hx,hy,10,'#405b87');
 // Long-horizon detail is factual and attributed to the official announcement.
 const labelAlpha=remap(u,.7,1.4);
 s+=`<g opacity="${n(labelAlpha)}">${rr(500,916,920,57,15,'#e8edf3','#d8e0e9')}`;
 s+=text(960,952,'Can work independently for hours—sometimes more than a day.',15,'#43556f',500,'text-anchor="middle"');
 s+='</g>';
 s+=footer('Persistent mode',5);
 return s;
}
function scene6(t){
 const u=t-BOUNDARIES[4];
 const reveal=remap(u,.04,.7); const shift=(1-reveal)*24;
 let s=`<rect width="1920" height="1080" fill="#fbfbf9"/>`;
 s+=circle(960,310,167,'none',1,'#eceeeb',1.5);
 s+=circle(960,310,112,'none',1,'#f0f1ef',1.5);
 s+=orb(960,310,15,t,COLORS.ink);
 s+=`<g opacity="${n(reveal)}" transform="translate(0 ${n(shift)})">`;
 s+=text(960,570,'GPT-6.3 Astra',80,'#16191b',620,'text-anchor="middle" letter-spacing="-2.6"');
 s+=text(960,641,'Expand what you can build.',26,'#697175',400,'text-anchor="middle"');
 s+=line(865,700,1055,700,'#d9dddc',1.5);
 s+=mono(960,749,'OPENAI',14,'#70787a','text-anchor="middle"');
 s+=text(960,795,'Unofficial concept film · not an OpenAI production',13,'#969c9b',400,'text-anchor="middle"');
 s+='</g>';
 s+=footer('GPT-6.3 Astra',6);
 return s;
}
const scenes=[scene1,scene2,scene3,scene4,scene5,scene6];
function renderSvg(t){
 let idx=BOUNDARIES.filter(b=>t>=b).length;
 let body='';
 const window=.17;
 const near=BOUNDARIES.findIndex(b=>Math.abs(t-b)<=window);
 if(near>=0){
   const b=BOUNDARIES[near], alpha=clamp((t-(b-window))/(window*2));
   body=`<g opacity="${n(1-alpha)}">${scenes[near](t)}</g><g opacity="${n(alpha)}">${scenes[near+1](t)}</g>`;
 }else body=scenes[idx](t);
 const scale=1.012+.012*(t/DURATION), offX=960*(1-scale)+3*Math.sin(t*.2), offY=540*(1-scale)+2*Math.cos(t*.17);
 return `<svg xmlns="http://www.w3.org/2000/svg" width="1920" height="1080" viewBox="0 0 1920 1080">${defs()}<g transform="translate(${n(offX)} ${n(offY)}) scale(${n(scale)})">${body}</g></svg>`;
}
async function writeFrame(stream,frame){
 if(!stream.write(frame)) await once(stream,'drain');
}
async function main(){
 const draft=process.argv.includes('--draft');
 const width=draft?960:1920,height=draft?540:1080,fps=draft?12:24,count=Math.round(DURATION*fps);
 fs.mkdirSync(OUT,{recursive:true});
 const raw=path.join(OUT,draft?'astra_v2_draft_silent.mp4':'astra_v2_silent.mp4');
 const py=path.join(ROOT,'.venv/bin/python');
 const getff=spawnSync(py,['-c','import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())'],{encoding:'utf8'});
 if(getff.status!==0) throw new Error('imageio-ffmpeg not found; run .venv/bin/pip install imageio-ffmpeg');
 const ffmpeg=getff.stdout.trim();
 const args=['-y','-hide_banner','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',`${width}x${height}`,'-r',String(fps),'-i','-','-an','-c:v','libx264','-preset',draft?'ultrafast':'slow','-crf',draft?'26':'16','-pix_fmt','yuv420p','-movflags','+faststart',raw];
 const enc=spawn(ffmpeg,args,{stdio:['pipe','ignore','inherit']});
 try{
   for(let i=0;i<count;i++){
     const t=i/fps; const svg=renderSvg(t);
     let img=sharp(Buffer.from(svg)).resize(width,height,{fit:'fill'}).flatten({background:'#f8f8f6'}).removeAlpha().raw();
     const {data,info}=await img.toBuffer({resolveWithObject:true});
     if(info.channels!==3) throw new Error(`Unexpected RGB channel count ${info.channels}`);
     await writeFrame(enc.stdin,data);
   }
   enc.stdin.end();
   const code=await new Promise((resolve,reject)=>{enc.on('error',reject);enc.on('close',resolve);});
   if(code!==0) throw new Error(`FFmpeg encoder exited ${code}`);
 }catch(e){enc.kill('SIGTERM');throw e;}
 console.log(`Rendered ${count} ${width}×${height} frames at ${fps} fps: ${raw}`);
 const final=path.join(OUT,draft?'astra_v2_draft.mp4':'GPT-6.3_Astra_launch_film.mp4');
 const mix=spawnSync(py,[path.join(ROOT,'video-motion/audio_mix.py'),'--video',raw,'--voice',path.join(ROOT,'video-motion/assets/narration.wav'),'--output',final],{cwd:ROOT,stdio:'inherit'});
 if(mix.status!==0) throw new Error(`Audio finishing failed (${mix.status})`);
 console.log(`Finished mixed launch film: ${final}`);
}
main().catch(e=>{console.error(e);process.exit(1);});
