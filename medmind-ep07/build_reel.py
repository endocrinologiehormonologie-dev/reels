#!/usr/bin/env python3
"""SOS Chat (ep07): timeline from TTS + voiceover.mp3 + index.html (iMessage-style chat quiz)."""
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

ROUNDS = [
    dict(topic="DROWNING",
         friend=["he was pulled out of the pool\u2026", "he\u2019s not breathing!! what do i do??"],
         chips=["Wait for the water to drain out", "911 on speaker + rescue breaths", "Hold him upside down"],
         correct=1,
         your="911 on speaker + rescue breaths. NOW",
         reply="he\u2019s coughing!! omg omg",
         verdict="THAT SAVED HIM \u2014 AIRWAY + 911"),
    dict(topic="LOW BLOOD SUGAR",
         friend=["i feel so shaky and sweaty\u2026", "i\u2019m diabetic and i can\u2019t think straight"],
         chips=["Juice or regular soda, NOW", "Take your insulin now", "Sleep it off, you\u2019re fine"],
         correct=0,
         your="Juice or soda. NOW. Sit down first",
         reply="ok\u2026 juice\u2026 already thinking clearer",
         verdict="FAST SUGAR SAVES \u2014 NEVER INSULIN HERE"),
    dict(topic="HYPOTHERMIA",
         friend=["fell through the ice\u2026 i made it out", "soaked and shivering SO hard"],
         chips=["Dry clothes + blanket, core first", "Rub arms and legs hard", "Hot coffee right away"],
         correct=0,
         your="Dry layer + blanket. Core first. No rubbing",
         reply="warming up\u2026 shaking less",
         verdict="WARM THE CORE \u2014 NEVER RUB LIMBS"),
    dict(topic="ANAPHYLAXIS",
         friend=["my throat is TIGHTENING\u2026", "ate something with nuts. hives spreading"],
         chips=["Antihistamine pill and wait", "Sip cold water slowly", "EpiPen outer thigh + 911"],
         correct=2,
         your="EpiPen. Outer thigh. Then 911. GO",
         reply="done\u2026 throat is opening up",
         verdict="EPINEPHRINE FIRST \u2014 ALWAYS, THEN 911"),
]

qs = []
prev_end = hook_end
for i, r in enumerate(ROUNDS, 1):
    n_q, n_o, n_c, n_r = 4*(i-1)+2, 4*(i-1)+3, 4*(i-1)+4, 4*(i-1)+5
    qStart = prev_end
    tQ = qStart + 0.9
    tO = tQ + D[n_q] + 0.5
    tC = tO + D[n_o] + 0.4
    drain = D[n_c] + 1.6
    reveal = tC + D[n_c] + 1.5
    end = reveal + D[n_r] + 1.2
    chips_t = {}
    ci = 0
    for w in W[n_o]:
        if ci < 3 and w["w"].lower() in ("one", "two", "three") and \
           ci == 0 or (ci < 3 and w["w"].lower() == ("one", "two", "three")[ci]):
            if ci < 3 and w["w"].lower() == ("one", "two", "three")[ci]:
                chips_t[ci] = round(tO + w["t"] + 0.05, 2)
                ci += 1
    assert len(chips_t) == 3, (i, chips_t, [w["w"] for w in W[n_o]])
    qs.append(dict(n=i, r=r, qStart=qStart, tQ=tQ, tO=tO, tC=tC, drain=drain,
                   reveal=reveal, end=end, chips_t=chips_t,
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

# ---------------- index.html (OLED chat UI, built from scratch) ----------------
CSS = """
*{margin:0;padding:0;box-sizing:border-box}
:root{
  --bg:#000; --panel:#0E0E11; --them:#1C1C1E; --me1:#E23B3B; --me2:#FF6B4A;
  --line:#232327; --txt:#F5F5F7; --dim:#8E8E93; --green:#1E8E5A; --lime:#30D158;
}
html,body{width:1080px;height:1920px;overflow:hidden;background:var(--bg);
  font-family:'Inter',sans-serif;color:var(--txt);-webkit-font-smoothing:antialiased}
#stage{position:relative;width:1080px;height:1920px;overflow:hidden;background:
  radial-gradient(900px 700px at 85% -5%, rgba(226,59,59,0.16), transparent 60%),
  radial-gradient(800px 600px at 0% 105%, rgba(255,107,74,0.10), transparent 60%), var(--bg)}
.clip{position:absolute;inset:0;opacity:0;visibility:hidden}
.glow{position:absolute;width:600px;height:600px;border-radius:50%;filter:blur(120px);opacity:0.16}
.g1{background:var(--me1);top:-200px;right:-180px}.g2{background:#7B2FF7;bottom:-220px;left:-160px}
/* status bar + chat chrome */
.statusbar{position:absolute;top:34px;left:60px;right:60px;display:flex;justify-content:space-between;
  align-items:center;font-weight:800;font-size:30px;color:var(--txt)}
.sig{display:flex;gap:6px;align-items:flex-end}
.sig i{width:10px;background:var(--txt);border-radius:3px;display:block}
.sig i:nth-child(1){height:12px}.sig i:nth-child(2){height:18px}.sig i:nth-child(3){height:24px}
.sig i:nth-child(4){height:30px;background:var(--dim)}
.batt{width:64px;height:30px;border:3px solid var(--dim);border-radius:9px;position:relative}
.batt:after{content:'';position:absolute;inset:4px 14px 4px 4px;background:var(--lime);border-radius:4px}
.chathead{position:absolute;top:110px;left:60px;right:60px;height:130px;display:flex;align-items:center;
  gap:26px;background:rgba(20,20,24,0.72);border:1px solid var(--line);border-radius:30px;
  padding:0 30px;backdrop-filter:blur(8px)}
.avatar{width:86px;height:86px;border-radius:50%;background:linear-gradient(135deg,var(--me1),var(--me2));
  display:flex;align-items:center;justify-content:center;font-weight:900;font-size:30px;letter-spacing:1px;flex:none}
.chathead .who{flex:1}
.chathead .name{font-size:34px;font-weight:900;letter-spacing:1px}
.chathead .st{font-size:24px;color:var(--lime);font-weight:700;display:flex;align-items:center;gap:10px}
.chathead .st b{width:14px;height:14px;border-radius:50%;background:var(--lime);display:inline-block;
  animation:none}
.savepill{font-weight:900;font-size:26px;padding:14px 22px;border-radius:16px;background:#17171B;
  border:1px solid var(--line);color:var(--txt)}
.savepill b{color:var(--lime)}
/* chat area */
.chat{position:absolute;top:272px;left:56px;right:56px;bottom:740px;display:flex;flex-direction:column;
  gap:26px;justify-content:flex-start}
.msg{max-width:640px;padding:26px 34px;font-size:35px;font-weight:600;line-height:1.3;
  border-radius:30px;position:relative}
.msg.them{align-self:flex-start;background:var(--them);border:1px solid var(--line);
  border-bottom-left-radius:8px}
.msg.me{align-self:flex-end;background:linear-gradient(135deg,var(--me1),var(--me2));
  border-bottom-right-radius:8px;font-weight:800;box-shadow:0 14px 40px rgba(226,59,59,0.35)}
.msg.rep{align-self:flex-start;background:var(--them);border:1px solid rgba(48,209,88,0.5);
  border-bottom-left-radius:8px}
.delivered{align-self:flex-end;font-size:22px;color:var(--dim);font-weight:700;margin-top:-14px}
.typing{align-self:flex-start;background:var(--them);border:1px solid var(--line);border-radius:26px;
  border-bottom-left-radius:8px;padding:26px 30px;display:flex;gap:12px}
.typing i{width:16px;height:16px;border-radius:50%;background:var(--dim);display:block}
/* reply chips */
.chiplabel{position:absolute;left:70px;top:1180px;font-size:27px;font-weight:900;letter-spacing:4px;
  color:var(--dim)}
.chips{position:absolute;left:56px;right:56px;top:1240px;display:flex;flex-direction:column;gap:20px}
.chip{display:flex;align-items:center;gap:22px;background:#141418;border:2px solid var(--line);
  border-radius:20px;padding:20px 26px;font-size:33px;font-weight:800}
.chip .cnum{width:58px;height:58px;border-radius:50%;background:#232329;color:var(--txt);flex:none;
  display:flex;align-items:center;justify-content:center;font-size:30px;font-weight:900}
.chip.chosen{background:linear-gradient(135deg,var(--me1),var(--me2));border-color:transparent;
  box-shadow:0 12px 34px rgba(226,59,59,0.4)}
.chip.fade{opacity:0.28}
/* input bar */
.inputbar{position:absolute;left:56px;right:56px;bottom:52px;height:120px;display:flex;gap:22px;
  align-items:center}
.field{flex:1;height:110px;border-radius:40px;background:#141418;border:2px solid var(--line);
  display:flex;align-items:center;padding:0 38px;color:var(--dim);font-size:32px;font-weight:700}
.send{width:110px;height:110px;border-radius:50%;position:relative;flex:none;
  background:linear-gradient(135deg,var(--me1),var(--me2));display:flex;align-items:center;
  justify-content:center}
.send svg{position:absolute;inset:-8px;transform:rotate(-90deg)}
.send:after{content:'';border-left:26px solid #fff;border-top:16px solid transparent;
  border-bottom:16px solid transparent;margin-left:8px}
/* verdict */
.verdict{position:absolute;left:56px;right:56px;top:1132px;background:rgba(30,142,90,0.16);
  border:2px solid var(--lime);color:var(--lime);border-radius:20px;padding:22px 30px;
  font-size:30px;font-weight:900;letter-spacing:1px;text-align:center;opacity:0}
/* hook */
.hook-shell{position:absolute;top:330px;left:80px;right:80px;text-align:center}
.hook-badge{display:inline-block;background:linear-gradient(135deg,var(--me1),var(--me2));color:#fff;
  font-weight:900;font-size:42px;letter-spacing:4px;padding:20px 44px;border-radius:22px;
  box-shadow:0 18px 50px rgba(226,59,59,0.45)}
.hook-shell h1{font-size:158px;font-weight:900;line-height:1.0;margin-top:66px;letter-spacing:-4px}
.hook-shell h1 .dot{color:var(--me1)}
.hook-sub{font-size:52px;font-weight:800;margin-top:40px;line-height:1.3;color:#D8D8DC}
.hook-strip{display:inline-block;background:#17171B;border:1px solid var(--line);color:var(--txt);
  font-weight:900;font-size:38px;letter-spacing:3px;padding:22px 40px;border-radius:18px;margin-top:56px}
.hook-bubble{position:absolute;left:90px;bottom:210px;background:var(--them);border:1px solid var(--line);
  border-radius:28px;border-bottom-left-radius:8px;padding:24px 32px;font-size:34px;font-weight:700;color:#C7C7CC}
.hook-bubble.me{left:auto;right:90px;bottom:330px;background:linear-gradient(135deg,var(--me1),var(--me2));
  color:#fff;border-bottom-left-radius:28px;border-bottom-right-radius:8px}
/* score */
.score-shell{position:absolute;top:300px;left:80px;right:80px;text-align:center}
.score-shell h1{font-size:126px;font-weight:900;letter-spacing:-3px;line-height:1.02}
.score-shell h1 .dot{color:var(--me1)}
.score-sub{font-size:50px;font-weight:800;margin-top:28px;color:#D8D8DC}
.score-grid{display:flex;gap:26px;margin-top:74px}
.score-card{flex:1;background:#121216;border:1px solid var(--line);border-radius:24px;padding:36px 20px}
.score-card strong{display:block;font-size:58px;font-weight:900;color:var(--me1);margin-bottom:14px}
.score-card:nth-child(3) strong{color:var(--lime)}
.score-card span{font-size:27px;font-weight:700;line-height:1.3;display:block;color:#C7C7CC}
.score-cta{margin-top:74px;background:linear-gradient(135deg,var(--me1),var(--me2));color:#fff;
  border-radius:24px;padding:34px;font-size:40px;font-weight:900;letter-spacing:1px;
  box-shadow:0 18px 50px rgba(226,59,59,0.4)}
.score-cta p{font-size:30px;font-weight:700;color:rgba(255,255,255,0.85);margin-top:14px}
/* outro */
.outro-card{position:absolute;top:520px;left:50%;transform:translateX(-50%);
  width:420px;height:420px;border-radius:44px;background:#121216;border:1px solid var(--line);
  display:flex;align-items:center;justify-content:center;box-shadow:0 24px 80px rgba(226,59,59,0.25)}
.outro-card img{width:74%;height:74%;object-fit:contain}
.outro-copy{position:absolute;top:1030px;left:80px;right:80px;text-align:center}
.outro-copy h2{font-size:86px;font-weight:900;letter-spacing:-2px}
.outro-copy h2 .dot{color:var(--me1)}
.outro-copy p{font-size:42px;font-weight:700;margin-top:26px;color:#A8A8AE}
.follow-btn{position:absolute;top:1330px;left:50%;transform:translateX(-50%);
  background:linear-gradient(135deg,var(--me1),var(--me2));color:#fff;font-weight:900;font-size:44px;
  letter-spacing:3px;padding:30px 60px;border-radius:24px;box-shadow:0 18px 50px rgba(226,59,59,0.4)}
/* subtitles (top, under header) */
.subtitle-layer{position:absolute;inset:0;z-index:20;pointer-events:none}
.subtitle{position:absolute;top:268px;left:50%;transform:translateX(-50%);max-width:980px;
  background:rgba(10,10,12,0.88);border:1px solid var(--line);color:#EDEDEF;font-size:30px;
  font-weight:700;line-height:1.3;padding:18px 30px;border-radius:18px;text-align:center;opacity:0}
.subtitle .aqua{color:var(--me2)}
.subtitle .green{color:var(--lime)}
#start-overlay{position:absolute;inset:0;background:#000;z-index:50;display:flex;
  align-items:center;justify-content:center;flex-direction:column;gap:30px;cursor:pointer}
#start-overlay .play{width:150px;height:150px;border-radius:50%;
  background:linear-gradient(135deg,var(--me1),var(--me2));
  display:flex;align-items:center;justify-content:center;box-shadow:0 0 0 14px rgba(226,59,59,0.25)}
#start-overlay .play:after{content:'';border-left:44px solid #fff;border-top:27px solid transparent;
  border-bottom:27px solid transparent;margin-left:12px}
#start-overlay span{color:#fff;font-size:36px;font-weight:800;letter-spacing:2px}
"""

JS = """
const SCHED = __SCHED__;
const tl = gsap.timeline({paused:true});
if (window.__registerTimeline) window.__registerTimeline(tl);

let actx = null, vo = null;
function initAudio(){
  try{
    actx = new (window.AudioContext||window.webkitAudioContext)();
    vo = document.getElementById('voiceover');
  }catch(e){}
}
function env(vol,dur,att=0.006,decay=5){
  const N = Math.floor(dur*actx.sampleRate);
  const g = new Float32Array(N);
  for(let i=0;i<N;i++) g[i]=vol*Math.exp(-decay*i/N);
  const n = Math.max(1,Math.floor(att*actx.sampleRate));
  for(let i=0;i<n;i++) g[i]*=i/n;
  return g;
}
function tone(freq,dur,vol,type='sine',slide=0,decay=5){
  if(!actx) return;
  const N=Math.floor(dur*actx.sampleRate), buf=actx.createBuffer(1,N,actx.sampleRate), d=buf.getChannelData(0);
  const e=env(vol,dur,0.006,decay);
  for(let i=0;i<N;i++){
    const t=i/actx.sampleRate, f=freq+slide*(t/dur);
    let s=Math.sin(2*Math.PI*f*t);
    if(type==='square') s=Math.sign(s);
    else if(type==='tri') s=2*Math.abs(2*((f*t)%1)-1)-1;
    d[i]=s*e[i];
  }
  const src=actx.createBufferSource(); src.buffer=buf; src.connect(actx.destination); src.start();
}
function noiseHit(dur,vol,fc=1200,decay=5){
  if(!actx) return;
  const N=Math.floor(dur*actx.sampleRate), buf=actx.createBuffer(1,N,actx.sampleRate), d=buf.getChannelData(0);
  const e=env(vol,dur,0.004,decay);
  let last=0;
  for(let i=0;i<N;i++){ const w=Math.random()*2-1; last=0.55*last+0.45*w; d[i]=last*e[i]; }
  const src=actx.createBufferSource(); src.buffer=buf;
  const flt=actx.createBiquadFilter(); flt.type='lowpass'; flt.frequency.value=fc;
  src.connect(flt); flt.connect(actx.destination); src.start();
}
function kick(){
  if(!actx) return;
  const dur=0.35, N=Math.floor(dur*actx.sampleRate), buf=actx.createBuffer(1,N,actx.sampleRate), d=buf.getChannelData(0);
  for(let i=0;i<N;i++){
    const t=i/actx.sampleRate, f=100*Math.exp(-10*t)+44;
    d[i]=Math.sin(2*Math.PI*f*t)*Math.exp(-8*t)*0.8;
  }
  const src=actx.createBufferSource();src.buffer=buf;src.connect(actx.destination);src.start();
}
function arp(notes,step,long=false){
  if(!actx) return;
  notes.forEach((f,k)=>setTimeout(()=>{
    tone(f,long?0.5:0.32,long?0.18:0.14,'sine',0,5.5);
    tone(f*2,0.26,0.045,'sine',0,5.5);
  },k*step*1000));
}
const sfx = {
  msgpop:()=>{tone(520,0.1,0.2,'sine',260,6);noiseHit(0.05,0.1,2400,6);},
  kb:()=>noiseHit(0.03,0.09,5000,8),
  send:()=>{noiseHit(0.22,0.16,900,4);tone(620,0.12,0.16,'sine',380,6);},
  chippop:()=>{tone(460,0.09,0.17,'sine',420,6);},
  tick:()=>{noiseHit(0.02,0.08,6000,8);tone(1900,0.04,0.07,'sine',0,7);},
  alarm:()=>{tone(740,0.16,0.24,'square',0,3);tone(740,0.16,0.24,'square',0,3);tone(494,0.24,0.2,'square',0,3);},
  riser:()=>tone(260,0.9,0.08,'tri',950,0.9),
  ding:()=>arp([523.25,659.25,783.99,1046.5],0.06),
  fanfare:()=>arp([392,493.88,587.33,783.99],0.09,true),
  whoosh:()=>noiseHit(0.4,0.16,700,4)
};
function at(name,t){ tl.call(()=>{ if(actx) sfx[name](); }, null, t); }

function showScene(sel,start,dur){
  tl.fromTo(sel,{autoAlpha:0},{autoAlpha:1,duration:0.28},start);
  tl.to(sel,{autoAlpha:0,duration:0.24},start+dur-0.24);
}
function showSubtitle(sel,start,dur){
  tl.fromTo(sel,{autoAlpha:0,y:18},{autoAlpha:1,y:0,duration:0.28},start);
  tl.to(sel,{autoAlpha:0,duration:0.24},start+dur-0.24);
}

/* hook */
const H=SCHED.hook;
showScene('#scene-hook',0,H.end);
tl.fromTo('#scene-hook .hook-badge',{scale:0,rotation:-10},{scale:1,rotation:0,duration:0.55,ease:'back.out(2)'},H.t1);
tl.fromTo('#scene-hook h1',{y:-80,autoAlpha:0},{y:0,autoAlpha:1,duration:0.6,ease:'back.out(1.4)'},H.t1+0.35);
tl.fromTo('#scene-hook .hook-sub',{y:50,autoAlpha:0},{y:0,autoAlpha:1,duration:0.5},H.t1+0.8);
tl.fromTo('#scene-hook .hook-strip',{scale:0.4,autoAlpha:0},{scale:1,autoAlpha:1,duration:0.5,ease:'back.out(1.8)'},H.t1+1.15);
tl.fromTo('#scene-hook .hook-bubble',{x:-60,autoAlpha:0},{x:0,autoAlpha:1,duration:0.45,ease:'back.out(1.6)'},H.t1+1.45);
tl.fromTo('#scene-hook .hook-bubble.me',{x:60,autoAlpha:0},{x:0,autoAlpha:1,duration:0.45,ease:'back.out(1.6)'},H.t1+1.75);
at('whoosh',0.1); at('chippop',H.t1); at('msgpop',H.t1+1.45); at('send',H.t1+1.75);

/* rounds */
SCHED.qs.forEach((q,qi)=>{
  const s='#scene-q'+(qi+1);
  showScene(s,q.qStart,q.end-q.qStart);
  at('whoosh',q.qStart);
  tl.fromTo(s+' .chathead',{y:-40,autoAlpha:0},{y:0,autoAlpha:1,duration:0.4,ease:'power3.out'},q.qStart+0.15);
  tl.fromTo(s+' .inputbar',{y:50,autoAlpha:0},{y:0,autoAlpha:1,duration:0.4,ease:'power3.out'},q.qStart+0.3);
  /* friend typing + bubbles */
  tl.fromTo(s+' .typing.a',{autoAlpha:0,scale:0.85},{autoAlpha:1,scale:1,duration:0.3,ease:'back.out(1.8)'},q.tQ+0.1);
  tl.fromTo(s+' .typing.a i',{y:0},{y:-9,duration:0.28,stagger:0.09,yoyo:true,repeat:4,ease:'sine.inOut'},q.tQ+0.15);
  for(let k=0;k<3;k++) at('kb',q.tQ+0.2+k*0.12);
  tl.to(s+' .typing.a',{autoAlpha:0,duration:0.18},q.tQ+0.62);
  tl.fromTo(s+' .f1',{y:22,autoAlpha:0,scale:0.9},{y:0,autoAlpha:1,scale:1,duration:0.38,ease:'back.out(1.7)'},q.tQ+0.72);
  at('msgpop',q.tQ+0.72);
  const t2=q.tQ+0.72+q.d[0]*0.5;
  tl.fromTo(s+' .typing.b',{autoAlpha:0,scale:0.85},{autoAlpha:1,scale:1,duration:0.3,ease:'back.out(1.8)'},t2);
  tl.fromTo(s+' .typing.b i',{y:0},{y:-9,duration:0.28,stagger:0.09,yoyo:true,repeat:4,ease:'sine.inOut'},t2+0.05);
  tl.to(s+' .typing.b',{autoAlpha:0,duration:0.18},t2+0.62);
  tl.fromTo(s+' .f2',{y:22,autoAlpha:0,scale:0.9},{y:0,autoAlpha:1,scale:1,duration:0.38,ease:'back.out(1.7)'},t2+0.72);
  at('msgpop',t2+0.72);
  /* reply chips */
  tl.fromTo(s+' .chiplabel',{autoAlpha:0,y:20},{autoAlpha:1,y:0,duration:0.3},q.tO+0.05);
  [0,1,2].forEach(k=>{
    tl.fromTo(s+' .chip'+k,{x:-90,autoAlpha:0,rotation:-2},{x:0,autoAlpha:1,rotation:0,duration:0.42,ease:'back.out(1.8)'},q.chips_t[k]);
    at('chippop',q.chips_t[k]);
  });
  /* send timer ring */
  tl.fromTo(s+' .ring',{strokeDashoffset:0},{strokeDashoffset:628,duration:q.drain,ease:'none'},q.tC);
  const counter={v:7};
  tl.to(counter,{v:0,duration:q.drain,ease:'none',
    onUpdate:function(){ const el=document.querySelector(s+' .sendnum'); if(el) el.textContent=Math.max(0,Math.ceil(counter.v)); }},q.tC);
  for(let k=1;k<=10;k++) at('tick',q.tC+q.drain*k/10-0.02);
  at('alarm',q.tC+q.drain);
  tl.to('#stage',{keyframes:[{x:-12},{x:10},{x:-7},{x:5},{x:-3},{x:0}],duration:0.4,ease:'power1.inOut'},q.tC+q.drain);
  /* you send */
  const rT=q.reveal;
  at('riser',rT-0.9);
  tl.fromTo(s+' .me',{x:140,autoAlpha:0},{x:0,autoAlpha:1,duration:0.42,ease:'power3.out'},rT+0.25);
  at('send',rT+0.25);
  tl.fromTo(s+' .delivered',{autoAlpha:0},{autoAlpha:1,duration:0.3},rT+0.62);
  const dimSel=[0,1,2].filter(k=>k!==q.correct).map(k=>s+' .chip'+k).join(',');
  tl.fromTo(dimSel,{opacity:1},{opacity:0.25,duration:0.4},rT+0.3);
  tl.call(()=>{ const c=document.querySelectorAll(s+' .chip')[q.correct]; if(c) c.classList.add('chosen'); },null,rT+0.28);
  /* friend reply */
  const t3=rT+0.7+q.d[3]*0.28;
  tl.fromTo(s+' .typing.c',{autoAlpha:0,scale:0.85},{autoAlpha:1,scale:1,duration:0.3,ease:'back.out(1.8)'},t3);
  tl.fromTo(s+' .typing.c i',{y:0},{y:-9,duration:0.28,stagger:0.09,yoyo:true,repeat:4,ease:'sine.inOut'},t3+0.05);
  tl.to(s+' .typing.c',{autoAlpha:0,duration:0.18},t3+0.62);
  tl.fromTo(s+' .rep',{y:22,autoAlpha:0,scale:0.9},{y:0,autoAlpha:1,scale:1,duration:0.38,ease:'back.out(1.7)'},t3+0.72);
  at('msgpop',t3+0.72);
  /* verdict */
  tl.fromTo(s+' .verdict',{y:44,autoAlpha:0},{y:0,autoAlpha:1,duration:0.45,ease:'back.out(1.6)'},t3+1.5);
  at('ding',t3+1.5);
  tl.call(()=>{ const el=document.querySelectorAll('.savepill b')[qi]; if(el) el.textContent='SAVED '+(qi+1)+'/4'; },null,rT+0.5);
});

/* score */
const SC=SCHED.score;
showScene('#scene-score',SC.start,SC.end-SC.start);
at('whoosh',SC.start);
tl.fromTo('#scene-score h1',{scale:0.4,autoAlpha:0},{scale:1,autoAlpha:1,duration:0.55,ease:'back.out(1.9)'},SC.t18);
tl.fromTo('#scene-score .score-sub',{y:44,autoAlpha:0},{y:0,autoAlpha:1,duration:0.45},SC.t18+0.4);
tl.fromTo('#scene-score .score-card',{y:110,autoAlpha:0},{y:0,autoAlpha:1,duration:0.55,ease:'back.out(1.6)',stagger:0.18},SC.t18+0.65);
tl.fromTo('#scene-score .score-cta',{scale:0.5,autoAlpha:0},{scale:1,autoAlpha:1,duration:0.5,ease:'back.out(1.8)'},SC.t18+1.45);
at('kick',SC.t18+0.65); at('ding',SC.t18+1.45); at('fanfare',SC.t18+1.55);

/* outro */
const OU=SCHED.outro;
showScene('#scene-outro',OU.start,SCHED.TOTAL-OU.start);
tl.fromTo('#scene-outro .outro-card',{scale:0,rotation:14},{scale:1,rotation:0,duration:0.6,ease:'back.out(1.9)'},OU.t19);
tl.fromTo('#scene-outro .outro-copy h2',{y:54,autoAlpha:0},{y:0,autoAlpha:1,duration:0.5},OU.t19+0.4);
tl.fromTo('#scene-outro .outro-copy p',{y:36,autoAlpha:0},{y:0,autoAlpha:1,duration:0.45},OU.t19+0.6);
tl.fromTo('#scene-outro .follow-btn',{scale:0.4,autoAlpha:0},{scale:1,autoAlpha:1,duration:0.5,ease:'back.out(2)'},OU.t19+0.85);
at('chippop',OU.t19+0.4); at('fanfare',OU.t19+0.85);

SCHED.subs.forEach((sb,k)=>{ showSubtitle('#s'+(k+1),sb[0],sb[1]); });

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

SUBS = [
 'SOS Chat. She\u2019s texting YOU. One right reply each. <span class="aqua">Keep score.</span>',
 'Chat one. Her little brother was pulled out of the pool. He\u2019s not breathing.',
 '1. Wait for water to drain. 2. 911 on speaker + rescue breaths. 3. Hold him upside down.',
 'Seven seconds. What do you send?',
 'You send <span class="green">911 on speaker + rescue breaths.</span> He\u2019s coughing. Exactly right.',
 'Chat two. Your diabetic friend: shaky, sweaty, confused \u2014 but she can still swallow.',
 '1. Juice or soda, now. 2. Insulin. 3. Sleep it off.',
 'Seven seconds. What do you send?',
 'You send <span class="green">juice, right now.</span> Fast sugar lifts her glucose. Insulin would crash her.',
 'Chat three. He fell through ice. Soaked, shivering violently.',
 '1. Dry clothes + blanket, core first. 2. Rub limbs hard. 3. Hot coffee.',
 'Seven seconds. What do you send?',
 'You send <span class="green">dry layer, blanket, warm the core.</span> Never rub the limbs. No coffee.',
 'Last chat. Her throat is tightening after nuts. Hives spreading fast.',
 '1. Antihistamine and wait. 2. Small sips of water. 3. EpiPen outer thigh + 911.',
 'Seven seconds. What do you send?',
 'You send <span class="green">EpiPen, then 911.</span> Epinephrine is the only thing that stops anaphylaxis.',
 'Time\u2019s up! <span class="aqua">How many lives did you save?</span> Comment your score out of four.',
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
             reveal=q["reveal"], end=q["end"], chips_t=[q["chips_t"][k] for k in range(3)],
             d=list(q["d"]), correct=q["r"]["correct"]) for q in qs],
    score=dict(start=score_start, t18=t18, end=score_end),
    outro=dict(start=outro_start, t19=t19),
    TOTAL=TOTAL, subs=[[round(s, 2), round(d, 2)] for s, d in sub_times],
)

CIRC = 2 * 3.14159 * 55  # send ring circumference (r=55, minus padding)

def chip_html(qi, k):
    return (f'    <div class="chip chip{k}"><div class="cnum">{k+1}</div>'
            f'<div>{ROUNDS[qi]["chips"][k]}</div></div>')

def typing(cls):
    return f'      <div class="typing {cls}"><i></i><i></i><i></i></div>'

scenes = []
scenes.append(f'''<div id="scene-hook" class="clip">
  <div class="glow g1"></div><div class="glow g2"></div>
  <div class="statusbar"><span>9:41</span><span class="sig"><i></i><i></i><i></i><i></i></span><span class="batt"></span></div>
  <div class="hook-shell">
    <div class="hook-badge">EMERGENCY CHALLENGE</div>
    <h1>SOS<br>CHAT<span class="dot">.</span></h1>
    <div class="hook-sub">She\u2019s in trouble. She\u2019s texting YOU.<br>One right reply each.</div>
    <div class="hook-strip">MOST PEOPLE FREEZE ON THE LAST ONE</div>
  </div>
  <div class="hook-bubble">my throat is closing\u2026 what do i do??</div>
  <div class="hook-bubble me">EpiPen. Outer thigh. Then 911. GO</div>
</div>''')

for qi, q in enumerate(qs):
    r = q["r"]
    scenes.append(f'''<div id="scene-q{qi+1}" class="clip">
  <div class="glow g1"></div><div class="glow g2"></div>
  <div class="statusbar"><span>9:41</span><span class="sig"><i></i><i></i><i></i><i></i></span><span class="batt"></span></div>
  <div class="chathead">
    <div class="avatar">SOS</div>
    <div class="who"><div class="name">BEST FRIEND &middot; {r['topic']}</div><div class="st"><b></b> online</div></div>
    <div class="savepill"><b>SAVED 0/4</b></div>
  </div>
  <div class="chat">
{typing('a')}
    <div class="msg them f1">{r['friend'][0]}</div>
{typing('b')}
    <div class="msg them f2">{r['friend'][1]}</div>
    <div class="msg me">{r['your']}</div>
    <div class="delivered">Delivered</div>
{typing('c')}
    <div class="msg them rep">{r['reply']}</div>
  </div>
  <div class="chiplabel">WHAT DO YOU REPLY?</div>
  <div class="chips">
{chr(10).join(chip_html(qi, k) for k in range(3))}
  </div>
  <div class="verdict">&#10004; {r['verdict']}</div>
  <div class="inputbar">
    <div class="field">Reply to Best Friend\u2026</div>
    <div class="send">
      <svg viewBox="0 0 126 126">
        <circle cx="63" cy="63" r="55" fill="none" stroke="#2A2A2E" stroke-width="9"/>
        <circle class="ring" cx="63" cy="63" r="55" fill="none" stroke="#FFFFFF" stroke-width="9"
          stroke-linecap="round" stroke-dasharray="{CIRC:.1f}" stroke-dashoffset="0"/>
      </svg>
      <span class="sendnum" style="position:absolute;font-weight:900;font-size:40px;color:#fff">7</span>
    </div>
  </div>
</div>''')

scenes.append('''<div id="scene-score" class="clip">
  <div class="glow g1"></div><div class="glow g2"></div>
  <div class="statusbar"><span>9:41</span><span class="sig"><i></i><i></i><i></i><i></i></span><span class="batt"></span></div>
  <div class="score-shell">
    <h1>CONVERSATION<br>OVER<span class="dot">.</span></h1>
    <div class="score-sub">How many lives did you save?</div>
    <div class="score-grid">
      <div class="score-card"><strong>0 &ndash; 1</strong><span>Freeze less. Save this reel.</span></div>
      <div class="score-card"><strong>2 &ndash; 3</strong><span>Good instincts. Keep going.</span></div>
      <div class="score-card"><strong>4</strong><span>Clutch. Share this.</span></div>
    </div>
    <div class="score-cta">COMMENT YOUR SCORE OUT OF 4
      <p>Then follow for the next SOS chat.</p>
    </div>
  </div>
</div>''')

scenes.append('''<div id="scene-outro" class="clip">
  <div class="glow g1"></div><div class="glow g2"></div>
  <div class="outro-card"><img src="assets/logo.jpg" alt="MedMind Daily"></div>
  <div class="outro-copy">
    <h2>Healthcare explained <span class="dot">simply.</span></h2>
    <p>Know the warning signs. Protect your health.</p>
  </div>
  <div class="follow-btn">FOLLOW MEDMIND DAILY</div>
</div>''')

subs_html = "\n".join(f'  <div class="subtitle" id="s{k+1}">{t}</div>'
                      for k, t in enumerate(SUBS))

html = f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>MedMind Daily | SOS Chat</title>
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
