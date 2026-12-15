#!/usr/bin/env python3
"""Build 'Beat the Clock' (ep06): timeline from TTS + voiceover.mp3 + index.html (new design, from scratch)."""
import json
import numpy as np, soundfile as sf, lameenc

SR = 44100
meta = json.load(open("tts/segments_meta.json"))
D = {int(k): v["dur"] for k, v in meta.items()}
W = {int(k): v["words"] for k, v in meta.items()}

def seg(n, t0):
    raw, sr = sf.read(f"tts/seg{n:02d}.wav")
    if raw.ndim > 1: raw = raw.mean(axis=1)
    return raw.astype(np.float64), t0

# ---------------- timeline ----------------
t1 = 0.4
hook_end = t1 + D[1] + 1.2

QUESTIONS = [
    dict(topic="ASTHMA ATTACK", img="q1_asthma.jpg",
         alt="Man using an asthma inhaler",
         correct="b",
         ans="B &mdash; Sit upright, keep calm",
         why="Upright opens the chest. Lying flat makes it worse. No improvement \u2192 911."),
    dict(topic="SNAKE BITE", img="q2_snake.jpg",
         alt="Cobra with raised hood",
         correct="c",
         ans="C &mdash; Leg still, below the heart",
         why="Movement pumps venom. Never cut, suck, or ice the bite."),
    dict(topic="POISON SWALLOWED", img="q3_poison.jpg",
         alt="Colorful cleaning product bottles",
         correct="a",
         ans="A &mdash; Call Poison Control",
         why="Never induce vomiting \u2014 it burns twice. Call first, follow instructions."),
    dict(topic="ABOUT TO FAINT", img="q4_faint.jpg",
         alt="Woman looking dizzy and unwell",
         correct="d",
         ans="D &mdash; Legs up, head down",
         why="Legs up sends blood back to the brain. Falling is the real danger."),
]

qs = []
prev_end = hook_end
for i, q in enumerate(QUESTIONS, 1):
    n_q, n_o, n_c, n_r = 4*(i-1)+2, 4*(i-1)+3, 4*(i-1)+4, 4*(i-1)+5
    qStart = prev_end
    tQ = qStart + 0.9
    tO = tQ + D[n_q] + 0.5
    tC = tO + D[n_o] + 0.4
    drain = D[n_c] + 1.6
    reveal = tC + D[n_c] + 1.5
    end = reveal + D[n_r] + 1.2
    letters = {}
    li = 0
    for w in W[n_o]:
        if li < 4 and w["w"].upper() == "ABCD"[li]:
            letters["abcd"[li]] = round(tO + w["t"] + 0.05, 2)
            li += 1
    assert len(letters) == 4, (i, letters)
    qs.append(dict(n=i, q=q, qStart=qStart, tQ=tQ, tO=tO, tC=tC, drain=drain,
                   reveal=reveal, end=end, letters=letters,
                   segs=(n_q, n_o, n_c, n_r), d=(D[n_q], D[n_o], D[n_c], D[n_r])))
    prev_end = end

score_start = prev_end
t18 = score_start + 0.3
score_end = t18 + D[18] + 1.6
outro_start = score_end
t19 = outro_start + 0.3
TOTAL = round(t19 + D[19] + 1.4, 2)

# ---------------- voiceover.mp3 ----------------
total_samples = int((TOTAL + 1.0) * SR)
mix = np.zeros(total_samples)
def place(raw, t0):
    i = int(t0 * SR)
    j = min(i + len(raw), total_samples)
    mix[i:j] += raw[:j - i]

place(*seg(1, t1))
for q in qs:
    for n, t0 in zip(q["segs"], (q["tQ"], q["tO"], q["tC"], q["reveal"])):
        place(*seg(n, t0))
place(*seg(18, t18))
place(*seg(19, t19))

peak = np.abs(mix).max()
if peak > 0.89: mix *= 0.89 / peak
sf.write("tts/voiceover_full.wav", mix.astype(np.float32), SR)
enc = lameenc.Encoder()
enc.set_bit_rate(192); enc.set_in_sample_rate(SR); enc.set_channels(1); enc.set_quality(2)
pcm16 = (np.clip(mix, -1, 1) * 32767).astype(np.int16).tobytes()
mp3 = enc.encode(pcm16) + enc.flush()
open("assets/voiceover.mp3", "wb").write(mp3)
print(f"voiceover.mp3: {len(mp3)/1024:.0f} KB, TOTAL={TOTAL:.2f}s")

json.dump(dict(t1=t1, hook_end=hook_end, TOTAL=TOTAL, qs=qs,
               score_start=score_start, t18=t18, score_end=score_end,
               outro_start=outro_start, t19=t19),
          open("tts/timeline.json", "w"), indent=1, default=float)

# ---------------- index.html (new design, built from scratch) ----------------
CSS = """
*{margin:0;padding:0;box-sizing:border-box}
:root{
  --paper:#F5EFE3; --ink:#171310; --red:#E23B3B; --green:#1E8E5A; --amber:#F2B33D;
}
html,body{width:1080px;height:1920px;overflow:hidden;background:var(--paper);
  font-family:'Inter',sans-serif;color:var(--ink);-webkit-font-smoothing:antialiased}
#stage{position:relative;width:1080px;height:1920px;overflow:hidden;background:var(--paper)}
.cross-bg{position:absolute;font-size:520px;line-height:1;color:var(--red);opacity:0.07;
  font-weight:900;user-select:none}
.cb1{top:-120px;right:-90px}.cb2{bottom:-140px;left:-110px}
.clip{position:absolute;inset:0;opacity:0;visibility:hidden}
.watermark{position:absolute;top:46px;left:50px;width:150px;height:150px;object-fit:contain;
  border:4px solid var(--ink);border-radius:26px;background:#fff;padding:8px;z-index:5;
  box-shadow:8px 8px 0 var(--ink)}
/* hook */
.hook-shell{position:absolute;top:340px;left:80px;right:80px;text-align:center}
.hook-badge{display:inline-block;background:var(--red);color:#fff;font-weight:900;
  font-size:44px;letter-spacing:4px;padding:20px 44px;border:5px solid var(--ink);
  border-radius:20px;box-shadow:12px 12px 0 var(--ink);transform:rotate(-2deg)}
.hook-shell h1{font-size:150px;font-weight:900;line-height:1.02;margin-top:70px;letter-spacing:-3px}
.hook-shell h1 .dot{color:var(--red)}
.hook-sub{font-size:52px;font-weight:800;margin-top:44px;line-height:1.25}
.hook-strip{display:inline-block;background:var(--ink);color:#fff;font-weight:900;font-size:40px;
  letter-spacing:3px;padding:22px 40px;border-radius:16px;margin-top:60px;transform:rotate(1.5deg)}
/* question scene */
.qtop{position:absolute;top:64px;left:60px;right:60px;display:flex;justify-content:space-between;align-items:center}
.chip{font-weight:900;font-size:30px;letter-spacing:2px;padding:16px 28px;border-radius:14px;
  border:4px solid var(--ink);background:#fff;box-shadow:7px 7px 0 var(--ink)}
.chip.score{background:var(--amber)}
.chip .n{color:var(--ink)}
.qtitle{position:absolute;top:210px;left:70px;right:70px;font-size:72px;font-weight:900;
  line-height:1.12;letter-spacing:-1px}
.qtitle .hl{color:var(--red)}
.qtitle .under{display:inline-block;width:180px;height:14px;background:var(--red);
  border-radius:7px;margin-top:10px}
.photo-card{position:absolute;top:520px;left:110px;width:860px;height:600px;border:6px solid var(--ink);
  border-radius:24px;overflow:hidden;background:#fff;box-shadow:16px 16px 0 var(--ink);
  transform:rotate(-1.5deg)}
.photo-card img{width:100%;height:100%;object-fit:cover;display:block}
.watch{position:absolute;top:470px;right:48px;width:250px;height:250px;z-index:6}
.watch .face{position:absolute;inset:0;border-radius:50%;background:#fff;border:7px solid var(--ink);
  box-shadow:10px 10px 0 rgba(23,19,16,0.9)}
.watch svg{position:absolute;inset:0;transform:rotate(-90deg)}
.watch .num{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;
  font-size:86px;font-weight:900;color:var(--ink)}
.watch .lbl{position:absolute;left:50%;transform:translateX(-50%);top:26px;font-size:20px;
  font-weight:900;letter-spacing:2px;color:var(--red)}
.opts{position:absolute;left:70px;right:70px;top:1170px;display:flex;flex-direction:column;gap:20px}
.opt{display:flex;align-items:center;gap:24px;background:#fff;border:4px solid var(--ink);
  border-radius:16px;padding:16px 24px;box-shadow:8px 8px 0 var(--ink);min-height:96px}
.opt .lchip{width:66px;height:66px;border-radius:14px;background:var(--ink);color:#fff;
  display:flex;align-items:center;justify-content:center;font-size:38px;font-weight:900;flex:none}
.opt .otext{font-size:33px;font-weight:800;line-height:1.15}
.opt.dim{opacity:0.35}
.opt.right{background:var(--green);border-color:var(--green)}
.opt.right .otext,.opt.right .lchip{color:#fff}
.opt.right .lchip{background:#fff;color:var(--green)}
.ansbar{position:absolute;bottom:56px;left:70px;right:70px;background:var(--ink);color:#fff;
  border-radius:16px;padding:20px 30px;font-size:33px;font-weight:800;line-height:1.2;text-align:center;
  box-shadow:10px 10px 0 rgba(226,59,59,0.9);opacity:0}
.ansbar .ab-label{color:var(--amber);font-weight:900;margin-right:14px}
.stamp{position:absolute;top:640px;left:50%;z-index:8;font-size:74px;font-weight:900;color:var(--green);
  border:9px solid var(--green);border-radius:20px;padding:20px 46px;background:rgba(255,255,255,0.88);
  transform:translateX(-50%) rotate(-9deg);letter-spacing:2px;opacity:0;white-space:nowrap}
.flash{position:absolute;inset:0;background:#fff;opacity:0;z-index:9;pointer-events:none}
.conf{position:absolute;top:760px;left:50%;width:0;height:0;z-index:8;pointer-events:none}
.conf i{position:absolute;width:22px;height:14px;border-radius:4px;opacity:0;display:block}
/* score */
.score-shell{position:absolute;top:300px;left:80px;right:80px;text-align:center}
.score-shell h1{font-size:130px;font-weight:900;letter-spacing:-2px}
.score-shell h1 .dot{color:var(--red)}
.score-sub{font-size:52px;font-weight:800;margin-top:30px}
.score-grid{display:flex;gap:28px;margin-top:80px}
.score-card{flex:1;background:#fff;border:5px solid var(--ink);border-radius:20px;
  box-shadow:10px 10px 0 var(--ink);padding:36px 20px;transform:rotate(-1deg)}
.score-card:nth-child(2){transform:rotate(1.2deg)}
.score-card strong{display:block;font-size:56px;font-weight:900;color:var(--red);margin-bottom:14px}
.score-card:nth-child(3) strong{color:var(--green)}
.score-card span{font-size:27px;font-weight:700;line-height:1.3;display:block}
.score-cta{margin-top:80px;background:var(--ink);color:#fff;border-radius:20px;padding:34px;
  font-size:40px;font-weight:900;letter-spacing:1px;box-shadow:12px 12px 0 var(--red)}
.score-cta p{font-size:30px;font-weight:700;color:#cfc8bb;margin-top:14px}
/* outro */
.outro-card{position:absolute;top:520px;left:50%;transform:translateX(-50%) rotate(2deg);
  width:420px;height:420px;border:6px solid var(--ink);border-radius:30px;background:#fff;
  box-shadow:16px 16px 0 var(--ink);display:flex;align-items:center;justify-content:center}
.outro-card img{width:78%;height:78%;object-fit:contain}
.outro-copy{position:absolute;top:1030px;left:80px;right:80px;text-align:center}
.outro-copy h2{font-size:86px;font-weight:900;letter-spacing:-2px}
.outro-copy h2 .dot{color:var(--red)}
.outro-copy p{font-size:42px;font-weight:700;margin-top:26px;color:#5b5348}
.follow-btn{position:absolute;top:1330px;left:50%;transform:translateX(-50%) rotate(-1.5deg);
  background:var(--red);color:#fff;font-weight:900;font-size:44px;letter-spacing:3px;
  padding:30px 60px;border-radius:20px;border:5px solid var(--ink);box-shadow:12px 12px 0 var(--ink)}
/* subtitles */
.subtitle-layer{position:absolute;inset:0;z-index:20;pointer-events:none}
.subtitle{position:absolute;bottom:170px;left:50%;transform:translateX(-50%);max-width:920px;
  background:rgba(23,19,16,0.93);color:#fff;font-size:34px;font-weight:700;line-height:1.35;
  padding:22px 34px;border-radius:16px;text-align:center;opacity:0}
.subtitle .aqua{color:var(--amber)}
.subtitle .green{color:#5fe0a8}
/* start overlay */
#start-overlay{position:absolute;inset:0;background:var(--ink);z-index:50;display:flex;
  align-items:center;justify-content:center;flex-direction:column;gap:30px;cursor:pointer}
#start-overlay .play{width:150px;height:150px;border-radius:50%;background:var(--red);
  display:flex;align-items:center;justify-content:center;box-shadow:0 0 0 14px rgba(226,59,59,0.3)}
#start-overlay .play:after{content:'';border-left:44px solid #fff;border-top:27px solid transparent;
  border-bottom:27px solid transparent;margin-left:12px}
#start-overlay span{color:#fff;font-size:36px;font-weight:800;letter-spacing:2px}
"""

JS = """
const SCHED = __SCHED__;
const tl = gsap.timeline({paused:true});
if (window.__registerTimeline) window.__registerTimeline(tl);

/* ---------- audio ---------- */
let actx = null, vo = null;
function initAudio(){
  try{
    actx = new (window.AudioContext||window.webkitAudioContext)();
    vo = document.getElementById('voiceover');
  }catch(e){}
}
function env(vol,dur,att=0.008){
  const n = Math.max(1,Math.floor(att*actx.sampleRate));
  const N = Math.floor(dur*actx.sampleRate);
  const g = new Float32Array(N);
  for(let i=0;i<N;i++) g[i]=vol*Math.exp(-4.5*i/N);
  for(let i=0;i<n;i++) g[i]=vol*(i/n);
  return g;
}
function tone(freq,dur,vol,type='sine',slide=0){
  if(!actx) return;
  const N=Math.floor(dur*actx.sampleRate), buf=actx.createBuffer(1,N,actx.sampleRate), d=buf.getChannelData(0);
  const e=env(vol,dur);
  for(let i=0;i<N;i++){
    const t=i/actx.sampleRate, f=freq+slide*(t/dur);
    let s=Math.sin(2*Math.PI*f*t);
    if(type==='square') s=Math.sign(s);
    else if(type==='tri') s=2*Math.abs(2*((f*t)%1)-1)-1;
    d[i]=s*e[i];
  }
  const src=actx.createBufferSource(); src.buffer=buf; src.connect(actx.destination); src.start();
}
function noise(dur,vol,fc=900){
  if(!actx) return;
  const N=Math.floor(dur*actx.sampleRate), buf=actx.createBuffer(1,N,actx.sampleRate), d=buf.getChannelData(0);
  const e=env(vol,dur);
  let last=0;
  for(let i=0;i<N;i++){ const w=Math.random()*2-1; last=0.6*last+0.4*w; d[i]=last*e[i]; }
  const src=actx.createBufferSource(); src.buffer=buf;
  const flt=actx.createBiquadFilter(); flt.type='lowpass'; flt.frequency.value=fc;
  src.connect(flt); flt.connect(actx.destination); src.start();
}
function kick(){
  if(!actx) return;
  const dur=0.38, N=Math.floor(dur*actx.sampleRate), buf=actx.createBuffer(1,N,actx.sampleRate), d=buf.getChannelData(0);
  for(let i=0;i<N;i++){
    const t=i/actx.sampleRate, f=110*Math.exp(-9*t)+42;
    d[i]=Math.sin(2*Math.PI*f*t)*Math.exp(-7*t)*0.85;
  }
  const src=actx.createBufferSource();src.buffer=buf;src.connect(actx.destination);src.start();
}
function arp(notes,step,long=false){
  if(!actx) return;
  notes.forEach((f,k)=>setTimeout(()=>{
    tone(f,long?0.5:0.35,long?0.2:0.16,'sine');
    tone(f*2,long?0.4:0.28,0.05,'sine');
  },k*step*1000));
}
const sfx = {
  whoosh:()=>noise(0.4,0.2,600),
  slam:()=>kick(),
  tick:()=>{noise(0.02,0.1,6000);tone(1800,0.05,0.09,'sine');},
  alarm:()=>{tone(740,0.16,0.28,'square');tone(740,0.16,0.28,'square');tone(494,0.24,0.24,'square');},
  stamp:()=>{kick();tone(58,0.45,0.5,'sine',-24);},
  riser:()=>tone(280,0.9,0.09,'tri',900),
  pop:()=>tone(380,0.09,0.18,'sine',520),
  chime:()=>arp([523.25,659.25,783.99,1046.5],0.06),
  final:()=>arp([392,493.88,587.33,783.99],0.09,true)
};
function at(name,t){ tl.call(()=>{ if(actx) sfx[name](); }, null, t); }

/* ---------- helpers ---------- */
function showScene(sel,start,dur){
  tl.fromTo(sel,{autoAlpha:0},{autoAlpha:1,duration:0.3},start);
  tl.to(sel,{autoAlpha:0,duration:0.25},start+dur-0.25);
}
function showSubtitle(sel,start,dur){
  tl.fromTo(sel,{autoAlpha:0,y:24},{autoAlpha:1,y:0,duration:0.3},start);
  tl.to(sel,{autoAlpha:0,duration:0.25},start+dur-0.25);
}
function burst(sel,t){
  const root=document.querySelector(sel);
  const pieces=root.querySelectorAll('i');
  pieces.forEach((p,k)=>{
    const ang=(k/pieces.length)*Math.PI*2 + (k%3)*0.2;
    const dist=180+((k*53)%160);
    tl.fromTo(p,{x:0,y:0,autoAlpha:1,rotation:0},
      {x:Math.cos(ang)*dist,y:Math.sin(ang)*dist-80,rotation:(k%2?1:-1)*(220+((k*37)%180)),
       autoAlpha:0,duration:1.15,ease:'power2.out'},t);
  });
}

/* ---------- hook ---------- */
const H=SCHED.hook;
showScene('#scene-hook',0,H.end);
tl.fromTo('#scene-hook .hook-badge',{scale:0,rotation:-14},{scale:1,rotation:-2,duration:0.55,ease:'back.out(2)'},H.t1);
tl.fromTo('#scene-hook h1',{y:-90,autoAlpha:0},{y:0,autoAlpha:1,duration:0.6,ease:'back.out(1.4)'},H.t1+0.35);
tl.fromTo('#scene-hook .hook-sub',{y:60,autoAlpha:0},{y:0,autoAlpha:1,duration:0.5,ease:'power3.out'},H.t1+0.75);
tl.fromTo('#scene-hook .hook-strip',{scale:0.4,autoAlpha:0},{scale:1,autoAlpha:1,duration:0.5,ease:'back.out(1.8)'},H.t1+1.1);
at('whoosh',0.1); at('slam',H.t1); at('pop',H.t1+0.75); at('stamp',H.t1+1.1);

/* ---------- questions ---------- */
SCHED.qs.forEach((q,qi)=>{
  const s='#scene-q'+(qi+1);
  showScene(s,q.qStart,q.end-q.qStart);
  at('whoosh',q.qStart);
  tl.fromTo(s+' .chip.left',{x:-70,autoAlpha:0},{x:0,autoAlpha:1,duration:0.4,ease:'back.out(1.6)'},q.tQ);
  tl.fromTo(s+' .chip.score',{x:70,autoAlpha:0},{x:0,autoAlpha:1,duration:0.4,ease:'back.out(1.6)'},q.tQ+0.1);
  tl.fromTo(s+' .qtitle',{y:-60,autoAlpha:0},{y:0,autoAlpha:1,duration:0.5,ease:'back.out(1.3)'},q.tQ+0.05);
  tl.fromTo(s+' .photo-card',{y:110,autoAlpha:0,rotation:2},{y:0,autoAlpha:1,rotation:-1.5,duration:0.55,ease:'back.out(1.4)'},q.tQ+0.2);
  at('slam',q.tQ+0.2);
  ['a','b','c','d'].forEach((L,k)=>{
    tl.fromTo(s+' #opt-'+L,{x:-90,autoAlpha:0,rotation:-3},
      {x:0,autoAlpha:1,rotation:0,duration:0.45,ease:'back.out(1.8)'},q.letters[L]);
    at('slam',q.letters[L]);
  });
  /* watch pops, arc drains, number counts */
  tl.fromTo(s+' .watch',{scale:0,rotation:-30},{scale:1,rotation:0,duration:0.5,ease:'back.out(2)'},q.tC);
  at('pop',q.tC);
  const C=2*Math.PI*105;
  tl.fromTo(s+' .arc',{strokeDashoffset:0},{strokeDashoffset:C,duration:q.drain,ease:'none'},q.tC);
  const counter={v:10};
  const numEl=s+' .num';
  tl.to(counter,{v:0,duration:q.drain,ease:'none',
    onUpdate:function(){ const el=document.querySelector(numEl); if(el) el.textContent=Math.ceil(counter.v); }},q.tC);
  for(let k=1;k<=10;k++) at('tick',q.tC+q.drain*k/10 - 0.02);
  /* alarm + rumble at zero */
  at('alarm',q.tC+q.drain);
  tl.to('#stage',{keyframes:[{x:-14},{x:12},{x:-9},{x:7},{x:-4},{x:0}],duration:0.45,ease:'power1.inOut'},q.tC+q.drain);
  tl.to(s+' .watch .num',{color:'#E23B3B',duration:0.2},q.tC+q.drain);
  /* reveal */
  const rT=q.reveal;
  tl.fromTo(s+' .flash',{opacity:0},{opacity:0.9,duration:0.09,ease:'power1.in'},rT);
  tl.to(s+' .flash',{opacity:0,duration:0.22},rT+0.09);
  tl.fromTo(s+' .stamp',{scale:2.6,autoAlpha:0},{scale:1,autoAlpha:1,duration:0.4,ease:'back.out(2.2)'},rT+0.05);
  at('riser',rT-0.95);
  at('stamp',rT+0.05);
  tl.fromTo(s+' .ansbar',{y:60,autoAlpha:0},{y:0,autoAlpha:1,duration:0.45,ease:'power3.out'},rT+0.25);
  tl.to(s+' .opt.'+q.correct,{backgroundColor:'#1E8E5A',borderColor:'#1E8E5A',duration:0.3},rT+0.1);
  tl.to(s+' .opt.'+q.correct+' .otext',{color:'#fff',duration:0.3},rT+0.1);
  tl.to(s+' .opt.'+q.correct+' .lchip',{backgroundColor:'#fff',color:'#1E8E5A',duration:0.3},rT+0.1);
  ['a','b','c','d'].forEach(L=>{ if(L!==q.correct) tl.to(s+' .opt.'+L,{opacity:0.35,duration:0.3},rT+0.1); });
  burst(s+' .conf',rT+0.12);
  for(let k=0;k<5;k++) at('pop',rT+0.12+k*0.09);
  at('chime',rT+0.3);
  /* score chip update */
  tl.call(()=>{ const el=document.querySelectorAll('.chip.score .n')[qi]; if(el) el.textContent='SCORE '+(qi+1)+'/4'; },null,rT+0.35);
});

/* ---------- score ---------- */
const SC=SCHED.score;
showScene('#scene-score',SC.start,SC.end-SC.start);
at('whoosh',SC.start);
tl.fromTo('#scene-score h1',{scale:0.4,autoAlpha:0},{scale:1,autoAlpha:1,duration:0.55,ease:'back.out(1.9)'},SC.t18);
tl.fromTo('#scene-score .score-sub',{y:50,autoAlpha:0},{y:0,autoAlpha:1,duration:0.45},SC.t18+0.35);
tl.fromTo('#scene-score .score-card',{y:120,autoAlpha:0,rotation:0},{y:0,autoAlpha:1,duration:0.55,ease:'back.out(1.6)',stagger:0.18},SC.t18+0.6);
tl.fromTo('#scene-score .score-cta',{scale:0.5,autoAlpha:0},{scale:1,autoAlpha:1,duration:0.5,ease:'back.out(1.8)'},SC.t18+1.4);
at('stamp',SC.t18+0.6); at('pop',SC.t18+0.78); at('pop',SC.t18+0.96); at('riser',SC.t18+0.5); at('final',SC.t18+1.4);

/* ---------- outro ---------- */
const OU=SCHED.outro;
showScene('#scene-outro',OU.start,SCHED.TOTAL-OU.start);
tl.fromTo('#scene-outro .outro-card',{scale:0,rotation:20},{scale:1,rotation:2,duration:0.6,ease:'back.out(1.9)'},OU.t19);
tl.fromTo('#scene-outro .outro-copy h2',{y:60,autoAlpha:0},{y:0,autoAlpha:1,duration:0.5},OU.t19+0.4);
tl.fromTo('#scene-outro .outro-copy p',{y:40,autoAlpha:0},{y:0,autoAlpha:1,duration:0.45},OU.t19+0.6);
tl.fromTo('#scene-outro .follow-btn',{scale:0.4,autoAlpha:0},{scale:1,autoAlpha:1,duration:0.5,ease:'back.out(2)'},OU.t19+0.85);
at('pop',OU.t19+0.4); at('final',OU.t19+0.85);

/* ---------- subtitles ---------- */
SCHED.subs.forEach((sb,k)=>{
  showSubtitle('#s'+(k+1),sb[0],sb[1]);
});

/* ---------- start overlay ---------- */
document.getElementById('start-overlay').addEventListener('click',()=>{
  initAudio();
  const ov=document.getElementById('start-overlay');
  ov.style.transition='opacity 0.3s'; ov.style.opacity='0';
  setTimeout(()=>ov.remove(),320);
  if(vo){ vo.currentTime=0; vo.play().catch(()=>{}); }
  tl.play(0);
});
tl.to({},{duration:0.001},SCHED.TOTAL-0.001);
"""

CONF_COLORS = ["#E23B3B", "#1E8E5A", "#F2B33D", "#171310", "#ffffff"]

TITLES = [
 ('An asthma attack.<br><span class="hl">No inhaler.</span> What first?<span class="under"></span>'),
 ('A <span class="hl">snake bite</span> on the leg.<br>Right move?<span class="under"></span>'),
 ('A child swallowed a<br><span class="hl">cleaning product.</span> First?<span class="under"></span>'),
 ('Pale, sweaty, about to<br><span class="hl">pass out.</span> What do you do?<span class="under"></span>'),
]
OPT_TEXTS = [
 ["Coffee to open airways", "Sit upright, keep them calm", "Lie them down flat", "Cold water on the face"],
 ["Cut and suck out the venom", "Ice the bite", "Leg still and low, get help", "Run for help fast"],
 ["Call Poison Control right away", "Make them vomit", "Give milk", "Water to dilute it"],
 ["Water while standing", "Slap the cheeks", "Walk them around", "Head between knees / legs up"],
]

def opt_html(qi, letter):
    return (f'      <div class="opt" id="opt-{letter}"><div class="lchip">{letter.upper()}</div>'
            f'<div class="otext">{OPT_TEXTS[qi]["abcd".index(letter)]}</div></div>')

scenes = []
scenes.append(f'''<div id="scene-hook" class="clip">
  <div class="cross-bg cb1">+</div><div class="cross-bg cb2">+</div>
  <img class="watermark" src="assets/logo-transparent.png" alt="MedMind Daily">
  <div class="hook-shell">
    <div class="hook-badge">EMERGENCY QUIZ 5</div>
    <h1>BEAT THE<br>CLOCK<span class="dot">.</span></h1>
    <div class="hook-sub">4 emergencies. 10 seconds each.</div>
    <div class="hook-strip">MOST PEOPLE FREEZE ON THE LAST ONE</div>
  </div>
</div>''')

for qi, q in enumerate(qs):
    t = TITLES[qi]
    conf = "".join(f'<i style="background:{CONF_COLORS[k % 5]}"></i>' for k in range(26))
    opts = "\n".join(opt_html(qi, l) for l in "abcd")
    scenes.append(f'''<div id="scene-q{qi+1}" class="clip">
  <div class="cross-bg cb1">+</div><div class="cross-bg cb2">+</div>
  <img class="watermark" src="assets/logo-transparent.png" alt="MedMind Daily">
  <div class="qtop">
    <div class="chip left">{qi+1}/4 &middot; {q['q']['topic']}</div>
    <div class="chip score"><span class="n">SCORE 0/4</span></div>
  </div>
  <div class="qtitle">{t}</div>
  <div class="photo-card"><img src="assets/{q['q']['img']}" alt="{q['q']['alt']}"></div>
  <div class="watch">
    <div class="face"></div>
    <svg viewBox="0 0 250 250">
      <circle cx="125" cy="125" r="105" fill="none" stroke="#F0E8DA" stroke-width="16"/>
      <circle class="arc" cx="125" cy="125" r="105" fill="none" stroke="#E23B3B" stroke-width="16"
        stroke-linecap="round" stroke-dasharray="{2*3.14159*105:.1f}" stroke-dashoffset="0"/>
    </svg>
    <div class="lbl">SEC</div>
    <div class="num">10</div>
  </div>
  <div class="opts">
{opts}
  </div>
  <div class="stamp">SAVED &#10004;</div>
  <div class="conf">{conf}</div>
  <div class="flash"></div>
  <div class="ansbar"><span class="ab-label">&#10004; CORRECT:</span>{q['q']['ans']}</div>
</div>''')

scenes.append('''<div id="scene-score" class="clip">
  <div class="cross-bg cb1">+</div><div class="cross-bg cb2">+</div>
  <img class="watermark" src="assets/logo-transparent.png" alt="MedMind Daily">
  <div class="score-shell">
    <h1>TIME'S UP<span class="dot">.</span></h1>
    <div class="score-sub">How many did you save?</div>
    <div class="score-grid">
      <div class="score-card"><strong>0 &ndash; 1</strong><span>Worth a refresher. Save this reel.</span></div>
      <div class="score-card"><strong>2 &ndash; 3</strong><span>Solid instincts. Keep building.</span></div>
      <div class="score-card"><strong>4</strong><span>Perfect. Share it with someone.</span></div>
    </div>
    <div class="score-cta">COMMENT YOUR SCORE OUT OF 4
      <p>Then follow for the next round.</p>
    </div>
  </div>
</div>''')

scenes.append('''<div id="scene-outro" class="clip">
  <div class="cross-bg cb1">+</div><div class="cross-bg cb2">+</div>
  <div class="outro-card"><img src="assets/logo.jpg" alt="MedMind Daily"></div>
  <div class="outro-copy">
    <h2>Healthcare explained <span class="dot">simply.</span></h2>
    <p>Know the warning signs. Protect your health.</p>
  </div>
  <div class="follow-btn">FOLLOW MEDMIND DAILY</div>
</div>''')

SUBS = [
 'Beat the Clock! Four emergencies. Ten seconds each. <span class="aqua">Keep score.</span>',
 'Emergency one. An asthma attack, and the inhaler is gone. What do you do first?',
 'A. Coffee. B. Sit upright, keep calm. C. Lie them flat. D. Cold water.',
 'Ten seconds. What\u2019s your call?',
 'The answer is <span class="green">B.</span> Upright opens the chest. Lying flat makes it worse. No improvement, call 911.',
 'Emergency two. A snake bite on the leg. What\u2019s the right move?',
 'A. Cut and suck. B. Ice it. C. Leg still and low, get help. D. Run.',
 'Ten seconds. What\u2019s your call?',
 'The answer is <span class="green">C.</span> Movement pumps venom. Keep it still, below the heart, call 911.',
 'Emergency three. A child swallowed a cleaning product and is conscious. First move?',
 'A. Poison Control. B. Make them vomit. C. Milk. D. Water.',
 'Ten seconds. What\u2019s your call?',
 'The answer is <span class="green">A.</span> Never induce vomiting, it burns twice. Call first.',
 'Emergency four. Pale, sweaty, about to pass out. What do you do?',
 'A. Water standing. B. Slap the cheeks. C. Walk them. D. Head down, legs up.',
 'Ten seconds. What\u2019s your call?',
 'The answer is <span class="green">D.</span> Legs up sends blood back to the brain. Falling is the danger.',
 'Time\u2019s up! <span class="aqua">Comment your score out of four,</span> and follow for the next round.',
 'Healthcare explained <span class="aqua">simply.</span> Know the warning signs.',
]
assert len(SUBS) == 19

sub_times = [(t1, D[1] + 0.35)]
for q in qs:
    sub_times += [(q["tQ"], q["d"][0] + 0.35), (q["tO"], q["d"][1] + 0.35),
                  (q["tC"] + 0.05, q["d"][2] + 0.25), (q["reveal"] + 0.1, q["d"][3] + 0.4)]
sub_times += [(t18, D[18] + 0.4), (t19, D[19] + 0.4)]
assert len(sub_times) == 19

SCHED = dict(
    t1=t1, hook=dict(t1=t1, end=hook_end),
    qs=[dict(qStart=q["qStart"], tQ=q["tQ"], tO=q["tO"], tC=q["tC"], drain=q["drain"],
             reveal=q["reveal"], end=q["end"], letters=q["letters"],
             correct=q["q"]["correct"]) for q in qs],
    score=dict(start=score_start, t18=t18, end=score_end),
    outro=dict(start=outro_start, t19=t19),
    TOTAL=TOTAL, subs=[[round(s, 2), round(d, 2)] for s, d in sub_times],
)

subs_html = "\n".join(f'  <div class="subtitle" id="s{k+1}">{t}</div>'
                      for k, t in enumerate(SUBS))

html = f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>MedMind Daily | Beat the Clock</title>
<script src="https://cdnjs.cloudflare.com/ajax/libs/gsap/3.12.5/gsap.min.js"></script>
<style>{CSS}</style>
</head>
<body>
<div id="stage">
{chr(10).join(scenes)}

<div class="subtitle-layer">
{subs_html}
</div>

<div id="start-overlay"><div class="play"></div><span>TAP TO START &middot; SOUND ON</span></div>
</div>
<audio id="voiceover" src="assets/voiceover.mp3" preload="auto"></audio>
<script>{JS.replace("__SCHED__", json.dumps(SCHED))}</script>
</body>
</html>'''

open("index.html", "w").write(html)
print(f"index.html: {len(html)} bytes, TOTAL={TOTAL}s, scenes={len(scenes)}, subs=19")
