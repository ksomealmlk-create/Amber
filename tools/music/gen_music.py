#!/usr/bin/env python3
"""يولّد موسيقى حلقية (loop) لكل عالم -> assets/music/worldNN.ogg
تشغيل:  python3 tools/music/gen_music.py   (يحتاج numpy و ffmpeg)"""
import numpy as np, subprocess, os, wave

SR = 32000
OUT = os.path.join(os.path.dirname(__file__), '..', '..', 'assets', 'music')
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(7)

def hz(m): return 440.0 * 2 ** ((m - 69) / 12)
def env(n, a=.01, d=.1, s=.6, r=.1):
    a, d, r = int(a*SR), int(d*SR), int(r*SR)
    e = np.ones(n) * s
    a = min(a, n); e[:a] = np.linspace(0, 1, a, endpoint=False)
    d2 = min(d, max(n-a, 0)); e[a:a+d2] = np.linspace(1, s, d2)
    r = min(r, n); e[n-r:] *= np.linspace(1, 0, r)
    return e
def osc(kind, f, n, vib=0):
    t = np.arange(n) / SR
    ph = 2*np.pi*f*t + (vib * np.sin(2*np.pi*5*t) if vib else 0)
    if kind == 'sin': return np.sin(ph)
    if kind == 'tri': return 2/np.pi*np.arcsin(np.sin(ph))
    if kind == 'saw': return 2*((f*t) % 1) - 1
    if kind == 'sq': return np.sign(np.sin(ph))
    if kind == 'bell':
        return (np.sin(ph) + .5*np.sin(ph*2.76)*np.exp(-t*4) + .3*np.sin(ph*5.4)*np.exp(-t*7))
    if kind == 'pluck':
        return (np.sin(ph) + .5*np.sin(2*ph) + .25*np.sin(3*ph)) * np.exp(-t*5)
    if kind == 'organ':
        return (np.sin(ph) + .6*np.sin(2*ph) + .4*np.sin(3*ph) + .25*np.sin(4*ph))
    return np.sin(ph)
def lp(x, k):  # بسيط: متوسط متحرك
    c = np.cumsum(np.insert(x, 0, 0)); y = (c[k:] - c[:-k]) / k
    return np.concatenate([np.full(k-1, y[0]), y])

class Track:
    def __init__(s, bpm, bars):
        s.bpm, s.bars = bpm, bars
        s.beat = 60 / bpm
        s.N = int(bars * 4 * s.beat * SR)
        s.buf = np.zeros(s.N + SR*4)   # ذيل لحلقة سلسة
    def put(s, t, sig):
        i = int(t * SR)
        if i >= s.N: return
        j = min(i + len(sig), len(s.buf)); s.buf[i:j] += sig[:j-i]
    def note(s, t, midi, dur, kind='sin', vol=.3, a=.01, d=.1, sus=.6, r=.15, vib=0):
        n = int((dur + r) * SR)
        s.put(t, osc(kind, hz(midi), n, vib) * env(n, a, d, sus, r) * vol)
    def kick(s, t, vol=.7):
        n = int(.25*SR); tt = np.arange(n)/SR
        f = 120*np.exp(-tt*18) + 42
        s.put(t, np.sin(2*np.pi*np.cumsum(f)/SR) * np.exp(-tt*10) * vol)
    def snare(s, t, vol=.35):
        n = int(.18*SR); tt = np.arange(n)/SR
        s.put(t, (rng.standard_normal(n)*.8 + np.sin(2*np.pi*190*tt)*.4) * np.exp(-tt*22) * vol)
    def hat(s, t, vol=.12, open_=False):
        n = int((.2 if open_ else .05)*SR); tt = np.arange(n)/SR
        x = rng.standard_normal(n); x = x - lp(x, 6)
        s.put(t, x * np.exp(-tt*(18 if open_ else 70)) * vol)
    def drum(s, t, vol=.4, f=160):   # طبل يدوي
        n = int(.22*SR); tt = np.arange(n)/SR
        s.put(t, np.sin(2*np.pi*(f + 60*np.exp(-tt*30))*tt) * np.exp(-tt*16) * vol)
    def noise_swell(s, t, dur, vol=.05):
        n = int(dur*SR); x = lp(rng.standard_normal(n), 40)
        s.put(t, x * np.sin(np.linspace(0, np.pi, n)) * vol * 6)
    def finish(s, name):
        x = s.buf.copy()
        # ديلاي/صدى بسيط
        for dly, g in ((.28, .32), (.47, .2), (.83, .12)):
            k = int(dly*SR); x[k:] += x[:-k] * g
        # طيّ الذيل على البداية => حلقة بلا فجوة
        loop = x[:s.N].copy(); tail = x[s.N:s.N+SR*4]
        loop[:len(tail)] += tail[:s.N] if len(tail) > s.N else tail
        loop /= max(np.abs(loop).max(), 1e-6); loop *= .8
        fade = int(.005*SR); loop[:fade] *= np.linspace(0, 1, fade); loop[-fade:] *= np.linspace(1, 0, fade)
        # ستيريو خفيف
        d = int(.012*SR)
        st = np.stack([loop, np.concatenate([np.zeros(d), loop[:-d]])], 1)
        pcm = (st*32767).astype('<i2')
        wav = os.path.join(OUT, name + '.wav')
        with wave.open(wav, 'wb') as w:
            w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
        subprocess.run(['ffmpeg','-y','-loglevel','error','-i',wav,'-c:a','libvorbis','-q:a','3',
                        os.path.join(OUT, name + '.ogg')], check=True)
        os.remove(wav)
        print(name, round(s.N/SR, 1), 's')

# ---- أدوات موسيقية ----
MIN = [0,2,3,5,7,8,10]; DOR = [0,2,3,5,7,9,10]; MAJ = [0,2,4,5,7,9,11]; LYD = [0,2,4,6,7,9,11]
PHR = [0,1,3,5,7,8,10]; PHD = [0,1,4,5,7,8,10]; HMIN = [0,2,3,5,7,8,11]; PENT = [0,2,4,7,9]
def deg(root, scale, d, octv=0):
    n = len(scale); return root + scale[d % n] + 12*(d//n) + 12*octv
def chord(root, scale, d, octv=0): return [deg(root, scale, d+i, octv) for i in (0, 2, 4)]

def make(name, bpm, root, scale, prog, pad='sin', lead='bell', bass='sin', bars=8,
         drums=None, arp=None, lead_oct=1, lead_pat=None, padvol=.16, leadvol=.2, vib=0):
    T = Track(bpm, bars); b = T.beat
    for bar in range(bars):
        t0 = bar*4*b; d = prog[bar % len(prog)]
        ch = chord(root, scale, d, 0)
        for m in ch:   # باد (طبقة خلفية)
            T.note(t0, m, 4*b, pad, padvol, a=.6, d=.5, sus=.7, r=1.0, vib=vib)
        bn = deg(root, scale, d, -2)   # جهير
        if bass:
            for k in range(4):
                if drums in ('march','drive','dark') or k in (0, 2):
                    T.note(t0+k*b, bn, b*.9, bass, .28, a=.01, d=.15, sus=.5, r=.1)
        if arp:   # أربيجيو
            pat = arp
            for k in range(8 if pat != 'fast' else 16):
                step = (b/2) if pat != 'fast' else (b/4)
                idx = [0,1,2,1,2,1,0,2][k % 8] if pat != 'fast' else [0,1,2,3,2,1,2,1,0,2,1,3,2,1,0,1][k]
                m = deg(root, scale, d + idx*2, lead_oct)
                T.note(t0+k*step, m, step*.8, lead, .15, a=.005, d=.2, sus=.3, r=.2)
        if lead_pat:   # لحن: (موضع بالنبضات، درجة نسبية، طول)
            for (pos, dg, ln) in lead_pat[bar % len(lead_pat)]:
                T.note(t0+pos*b, deg(root, scale, d*0 + dg, lead_oct+1) if False else deg(root, scale, dg, lead_oct), ln*b,
                       lead, leadvol, a=.02, d=.2, sus=.6, r=.3, vib=vib)
        # إيقاع
        if drums == 'soft':
            T.hat(t0+2*b, .06, True)
        elif drums == 'bounce':
            for k in range(4): T.drum(t0+k*b, .25, 200 if k % 2 else 140)
            for k in range(8): T.hat(t0+k*b/2, .07)
        elif drums == 'march':
            for k in range(4):
                if k in (0, 2): T.kick(t0+k*b, .55)
                else: T.snare(t0+k*b, .3)
            for k in range(8): T.hat(t0+k*b/2, .06)
        elif drums == 'drive':
            for k in range(4): T.kick(t0+k*b, .7)
            T.snare(t0+b, .35); T.snare(t0+3*b, .35)
            for k in range(8): T.hat(t0+k*b/2, .1, k % 2 == 1)
        elif drums == 'temple':
            for k, f in ((0,130),(1.5,170),(2,130),(3,200),(3.5,170)): T.drum(t0+k*b, .4, f)
            T.hat(t0+2.5*b, .08)
        elif drums == 'dark':
            T.kick(t0, .8); T.kick(t0+2.5*b, .6); T.snare(t0+2*b, .35)
            for k in range(4): T.hat(t0+k*b, .08, k == 3)
        elif drums == 'sparkle':
            for k in range(4): T.hat(t0+k*b+b/2, .08)
            T.kick(t0, .4); T.kick(t0+2*b, .35)
    T.finish(name)

def L(*notes): return notes   # مساعد

# ---- العوالم ----
# 0: القائمة الرئيسية
make('menu', 72, 57, MIN, [0,5,3,4], 'sin', 'bell', 'sin', arp='soft', drums='soft', padvol=.17,
     lead_pat=[L((0,4,2),(2,2,1),(3,3,1)), L((0,1,3),(3,2,1)), L((0,2,2),(2,4,2)), L((0,3,3),(3,1,1))])
# 1: المغارة المنسية (كهف أزرق): غامض، جرس زجاجي، قطرات
make('world01', 66, 57, DOR, [0,5,0,6,0,3,4,0], 'sin', 'bell', 'sin', arp='soft', drums='soft', padvol=.2,
     lead_pat=[L((0,4,2),(2.5,2,1)), L((1,3,2)), L((0,4,1),(1,6,1),(3,5,1)), L((2,2,2))], vib=0)
# 2: الغابة: خفيفة، فلوت/بلك، بنتاتونيك
make('world02', 88, 62, MAJ, [0,3,4,0,5,3,4,0], 'tri', 'pluck', 'tri', arp='soft', drums='bounce', padvol=.12,
     lead_pat=[L((0,4,1),(1,5,1),(2,7,2)), L((0,6,1),(1,5,1),(2,4,2)), L((0,5,1),(1,7,1),(2,8,2)), L((0,6,2),(2,4,2))], vib=.4)
# 3: الفطر: مرحة، ماريمبا، ليديان
make('world03', 100, 60, LYD, [0,1,0,4,0,1,3,4], 'tri', 'pluck', 'sin', arp='soft', drums='bounce', padvol=.1,
     lead_pat=[L((0,7,.5),(.5,8,.5),(1,7,1),(2,5,1)), L((0,6,1),(1,7,.5),(1.5,8,.5),(2,9,2)), L((0,8,1),(1,7,1),(2,5,2)), L((0,4,.5),(.5,5,.5),(1,6,1),(3,5,1))])
# 4: القلعة: مارش ملكي
make('world04', 92, 50, MIN, [0,5,3,4,0,5,6,4], 'saw', 'sq', 'saw', arp=None, drums='march', padvol=.08, leadvol=.12,
     lead_pat=[L((0,7,1),(1,6,.5),(1.5,5,.5),(2,4,2)), L((0,5,1),(1,4,1),(2,3,2)), L((0,7,1),(1,9,1),(2,8,1),(3,7,1)), L((0,6,2),(2,4,2))])
# 5: الحمم: فريجيان ثقيل
make('world05', 112, 52, PHR, [0,1,0,5,0,1,6,5], 'saw', 'sq', 'saw', arp=None, drums='drive', padvol=.07, leadvol=.11,
     lead_pat=[L((0,7,.5),(.5,8,.5),(1,7,1),(2,5,1),(3,4,1)), L((0,7,1),(1,5,1),(2,4,2)), L((0,8,.5),(.5,9,.5),(1,8,1),(2,7,2)), L((0,5,1),(1,4,1),(2,1,2))])
# 6: الجليد: صندوق موسيقى متلألئ
make('world06', 62, 64, LYD, [0,4,1,5,0,4,3,1], 'sin', 'bell', None, arp='fast', lead_oct=2, drums=None, padvol=.15,
     lead_pat=[L((0,4,2),(2,5,2)), L((0,6,3)), L((0,5,2),(2,3,2)), L((0,7,3))])
# 7: المقبرة: وتر ثقيل، قليل
make('world07', 56, 49, HMIN, [0,0,5,4,0,5,3,4], 'organ', 'bell', 'sin', arp=None, drums='soft', padvol=.09,
     lead_pat=[L((1,7,3)), L(), L((0,6,1),(2,5,2)), L((1,4,3))], vib=.6)
# 8: المعبد: فريجيان سائد، طبول
make('world08', 82, 50, PHD, [0,0,3,4,0,3,1,0], 'tri', 'pluck', 'sin', arp='soft', drums='temple', padvol=.1,
     lead_pat=[L((0,7,1),(1,8,.5),(1.5,7,.5),(2,6,2)), L((0,5,1),(1,6,1),(2,4,2)), L((0,9,1),(1,8,1),(2,7,1),(3,6,1)), L((0,5,2),(2,4,2))], vib=.3)
# 9: البلور: أربيجيو سريع متلألئ
make('world09', 104, 66, MAJ, [0,4,5,3,0,4,1,3], 'sin', 'bell', 'sin', arp='fast', lead_oct=1, drums='sparkle', padvol=.12,
     lead_pat=[L((0,7,2),(2,9,2)), L((0,8,2),(2,6,2)), L((0,7,1),(1,9,1),(2,11,2)), L((0,10,4))])
# 10: القلعة المظلمة: أورغ مشؤوم، دق ثقيل
make('world10', 98, 47, HMIN, [0,5,0,6,0,5,3,4], 'organ', 'saw', 'saw', arp=None, drums='dark', padvol=.08, leadvol=.1,
     lead_pat=[L((0,7,2),(2,6,1),(3,5,1)), L((0,4,2),(2,3,2)), L((0,7,1),(1,8,1),(2,9,2)), L((0,6,2),(2,5,2))])
# 11: الجزر الطائرة: ملحمي صاعد
make('world11', 108, 55, MAJ, [0,4,5,3,0,4,3,4], 'tri', 'bell', 'tri', arp='soft', drums='sparkle', padvol=.13,
     lead_pat=[L((0,7,1),(1,9,1),(2,11,2)), L((0,10,1),(1,9,1),(2,7,2)), L((0,9,1),(1,11,1),(2,12,2)), L((0,11,2),(2,9,2))], vib=.3)
