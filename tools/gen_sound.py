"""효과음·배경음 (sound/sfx/*.wav, sound/bgm/*.wav). 모두 numpy 로 합성한다.

손그림 동화 그림체에 맞춰 부드러운 음색만 쓴다: 오르골, 마림바, 피치카토, 따뜻한 패드, 붓·종이·물방울 같은 잡음.
- 효과음: 44.1kHz 모노. 버튼, 붓질, 전투(휘두르기·맞기·화살·수비·힘 모으기·폭발·화상·묶임·약화·잉크…), 승리·패배
- 배경음: 22.05kHz 모노, 끊김 없이 반복된다 (끝에서 넘친 소리·잔향은 앞으로 감아 넣는다)
  title  타이틀·컷씬: 오르골 왈츠 (F 장조, 3/4)
  prepare 준비·에피소드·유닛·그리기: 마림바 산책 (G 장조)
  battle 잡몹 전투: D 장조, 밝고 씩씩한 모험 (피리 멜로디 + 통통 베이스 + 뒷박 마림바)
  boss   보스 전투: D 단조, 더 빠르고 묵직하게

실행:  python tools/gen_sound.py
"""
import math
import os
import sys
import wave

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'sound')
SFX_RATE, BGM_RATE = 44100, 22050
rng = np.random.default_rng(7)
LOOP_SFX = {'stroke.wav'}   # 끝과 앞이 이어져 계속 도는 효과음


# ================================================================ 기본 도구
def reseed(name):
    """소리마다 잡음 씨앗을 따로: 한 소리를 고쳐도 다른 소리의 잡음 결이 바뀌지 않게."""
    global rng
    rng = np.random.default_rng(sum(ord(c) * (i + 1) for i, c in enumerate(name)))


def save(x, rate, *path, peak=0.85):
    """peak: 가장 큰 소리 크기 (소리마다 달라서 버튼 딸깍이 폭발만큼 크지 않게)."""
    p = os.path.join(OUT, *path)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    x = x - np.mean(x)
    x = x / (np.max(np.abs(x)) or 1.0)
    x = np.tanh(x * 1.2) / np.tanh(1.2) * peak              # 크기를 맞춘 뒤 꼭대기만 살짝 둥글게
    fade = min(len(x), int(rate * 0.004))
    if 'sfx' in path and fade and path[-1] not in LOOP_SFX:  # 끝이 뚝 끊겨 딸깍이지 않게 (고리 소리는 그대로 이어지게 둔다)
        x[-fade:] *= np.linspace(1, 0, fade)
    data = (x * 32767).astype(np.int16)
    with wave.open(p, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(data.tobytes())
    print('saved', '/'.join(path), f'{len(x) / rate:.2f}s')


def t_(dur, sr):
    return np.arange(int(dur * sr)) / sr


def midi(n):
    names = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
    s = n[0]
    acc = 1 if '#' in n else -1 if 'b' in n[1:] else 0
    octave = int(n[-1])
    return 440.0 * 2 ** ((12 * (octave + 1) + names[s] + acc - 69) / 12)


def filt(x, sr, lo=0.0, hi=None, soft=1.3):
    """FFT 로 대역 거르기 (lo ~ hi Hz, 가장자리는 부드럽게)."""
    n = len(x)
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(n, 1 / sr)
    m = np.ones_like(f)
    if lo:
        m *= 1 / (1 + (lo / np.maximum(f, 1e-3)) ** (2 * soft))
    if hi:
        m *= 1 / (1 + (f / hi) ** (2 * soft))
    return np.fft.irfft(X * m, n)


def noise(dur, sr):
    return rng.standard_normal(int(dur * sr))


def sweep(f0, f1, dur, sr, curve='exp'):
    """주파수가 f0 → f1 로 바뀌는 사인."""
    t = t_(dur, sr)
    u = t / max(dur, 1e-6)
    f = f0 * (f1 / f0) ** u if curve == 'exp' else f0 + (f1 - f0) * u
    return np.sin(2 * np.pi * np.cumsum(f) / sr)


def env(n, sr, a=0.005, d=0.3, s=0.0, r=0.05, hold=None):
    """간단한 ADSR (hold 가 있으면 그만큼 s 유지 뒤 r)."""
    t = np.arange(n) / sr
    e = np.where(t < a, t / max(a, 1e-6), 1.0)
    dec = s + (1 - s) * np.exp(-(t - a) / max(d, 1e-6))
    e = np.where(t < a, e, dec)
    if hold is not None:
        e = np.where(t > hold, e * np.exp(-(t - hold) / max(r, 1e-6)), e)
    tail = int(min(n, r * sr))
    if tail:
        e[-tail:] *= np.linspace(1, 0, tail)
    return e


def mix(*parts):
    n = max(len(p) for p in parts)
    out = np.zeros(n)
    for p in parts:
        out[:len(p)] += p
    return out


def reverb(x, sr, size=1.2, wet=0.25, loop=False):
    """잔향: 지수로 사라지는 잡음 임펄스를 FFT 로 겹친다. loop 면 원형으로 (끝의 잔향이 앞으로)."""
    ir_t = t_(size, sr)
    ir = rng.standard_normal(len(ir_t)) * np.exp(-ir_t / (size / 5.5))
    ir = filt(ir, sr, 200, 5000)
    ir[:int(0.012 * sr)] = 0                                  # 앞 잔향이 조금 늦게
    ir /= np.sqrt(np.sum(ir ** 2))
    if loop:
        n = len(x)
        y = np.fft.irfft(np.fft.rfft(x) * np.fft.rfft(ir, n), n)
    else:
        n = len(x) + len(ir)
        y = np.fft.irfft(np.fft.rfft(x, n) * np.fft.rfft(ir, n), n)
        x = np.concatenate([x, np.zeros(len(ir))])
    return x * (1 - wet) + y * wet * 3.0


# ================================================================ 악기
def music_box(f, dur, sr, vel=1.0):
    """오르골: 맑은 기음 + 빨리 사라지는 쇳소리 배음."""
    t = t_(dur, sr)
    x = (np.sin(2 * np.pi * f * t) * np.exp(-t / 0.9)
         + 0.35 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t / 0.35)
         + 0.18 * np.sin(2 * np.pi * 5.4 * f * t) * np.exp(-t / 0.07)
         + 0.1 * np.sin(2 * np.pi * 8.9 * f * t) * np.exp(-t / 0.03))
    return x * np.minimum(1, t / 0.002) * vel


def marimba(f, dur, sr, vel=1.0):
    """마림바: 둥근 나무 소리 (4 배 부근 배음이 톡)."""
    t = t_(dur, sr)
    x = (np.sin(2 * np.pi * f * t) * np.exp(-t / 0.45)
         + 0.3 * np.sin(2 * np.pi * 3.93 * f * t) * np.exp(-t / 0.06)
         + 0.08 * np.sin(2 * np.pi * 9.8 * f * t) * np.exp(-t / 0.02))
    return x * np.minimum(1, t / 0.003) * vel


def pizz(f, dur, sr, vel=1.0):
    """피치카토 베이스: 통통."""
    t = t_(dur, sr)
    x = np.sin(2 * np.pi * f * t) + 0.4 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t / 0.05) \
        + 0.15 * np.sin(2 * np.pi * 3 * f * t) * np.exp(-t / 0.03)
    return x * np.exp(-t / 0.28) * np.minimum(1, t / 0.004) * vel


def bell(f, dur, sr, vel=1.0):
    """FM 종: 앞소리가 반짝이고 길게 운다."""
    t = t_(dur, sr)
    idx = 2.2 * np.exp(-t / 0.25)
    x = np.sin(2 * np.pi * f * t + idx * np.sin(2 * np.pi * 3.5 * f * t))
    return x * np.exp(-t / 0.7) * np.minimum(1, t / 0.002) * vel


def pad(freqs, dur, sr, vel=1.0):
    """따뜻한 패드: 살짝 어긋난 배음 사인들, 천천히 들어오고 천천히 빠진다."""
    t = t_(dur, sr)
    x = np.zeros(len(t))
    for f in freqs:
        for k, a in ((1, 1.0), (2, 0.35), (3, 0.15), (4, 0.06)):
            for det in (-0.12, 0.12):
                x += a * np.sin(2 * np.pi * (f * k + det) * t + 0.3 * np.sin(2 * np.pi * 4.5 * t))
    e = np.minimum(1, t / 0.35) * np.minimum(1, (dur - t) / 0.4)
    return x * np.clip(e, 0, 1) * vel / len(freqs)


def flute(f, dur, sr, vel=1.0):
    """부드러운 피리: 사인 + 옅은 배음, 천천히 들어오고 조금 뒤 떨림."""
    t = t_(dur, sr)
    vib = 1 + 0.006 * np.sin(2 * np.pi * 5.2 * t) * np.clip((t - 0.15) / 0.2, 0, 1)
    ph = 2 * np.pi * np.cumsum(f * vib) / sr
    x = np.sin(ph) + 0.18 * np.sin(2 * ph) + 0.06 * np.sin(3 * ph)
    x += filt(rng.standard_normal(len(t)), sr, 1500, 6000) * 0.03          # 숨소리
    e = np.minimum(1, t / 0.04) * np.minimum(1, np.maximum(0, (dur - t)) / 0.08)
    return x * e * vel


def kick(sr, vel=1.0):
    t = t_(0.28, sr)
    return sweep(130, 42, 0.28, sr) * np.exp(-t / 0.09) * vel


def brush(sr, vel=1.0, dur=0.16):
    """브러시 스네어: 사악."""
    x = filt(noise(dur, sr), sr, 1500, 8000)
    t = t_(dur, sr)
    return x * np.exp(-t / 0.05) * 0.5 * vel


def shaker(sr, vel=1.0):
    x = filt(noise(0.06, sr), sr, 4000, 10000)
    t = t_(0.06, sr)
    return x * np.exp(-t / 0.015) * 0.35 * vel


# ================================================================ 효과음
def sfx_all(only=None):
    """only: 이 이름들만 저장 (예: python tools/gen_sound.py stir_0 stir_1 stir_2)."""
    sr = SFX_RATE
    S = {}
    t = lambda d: t_(d, sr)  # noqa: E731

    # ---- 화면
    tick = sweep(2200, 1500, 0.04, sr) * np.exp(-t(0.04) / 0.008)
    # 버튼: 둥근 '뽁' 하나 (살짝 올라가는 음 + 아래 받침, 꼬리 없이 짧게)
    pt = t(0.09)
    pok = np.sin(2 * np.pi * np.cumsum(np.interp(pt, [0, 0.025, 0.09], [520, 900, 860])) / sr)
    S['click'] = (pok * np.exp(-pt / 0.03) + 0.25 * np.sin(2 * np.pi * 2 * np.cumsum(np.interp(pt, [0, 0.025, 0.09], [520, 900, 860])) / sr) * np.exp(-pt / 0.012)
                  + 0.35 * np.sin(2 * np.pi * 210 * pt) * np.exp(-pt / 0.02)) * np.minimum(1, pt / 0.002)
    S['drop'] = mix(sweep(1300, 480, 0.09, sr) * np.exp(-t(0.09) / 0.03),
                    np.concatenate([np.zeros(int(0.05 * sr)), sweep(1600, 900, 0.05, sr) * np.exp(-t(0.05) / 0.015) * 0.4])) * 0.6
    reseed('brush')
    b = filt(noise(0.32, sr), sr, 900, 5500)
    old_brush = b *np.sin(np.pi * t(0.32) / 0.32) ** 1.5 * (1 + 0.25 * np.sin(2 * np.pi * 18 * t(0.32))) * 0.5
    S['undo'] = old_brush[::-1][:int(0.22 * sr)] * np.linspace(1, 0.2, int(0.22 * sr))
    # ---- 그리기: 붓이 종이를 스치는 '쓱'. 누르고 있는 동안 끊김 없이 도는 2초 고리 하나,
    #      크기는 draw_mode 가 마우스 빠르기에 맞춰 매 프레임 바꾼다 (손 움직임이 곧 쓱쓱).
    #      빠른 떨림·알갱이를 넣으면 구슬·비닐 소리가 되므로 넣지 않는다: 낮고 매끈한 종이 스침
    #      (300Hz~2.2kHz, 900Hz 부근이 둥글게) + 아주 옅은 털끝 쉬익. 떨림은 누르는 힘처럼 느린 것만.
    #      filt 는 FFT 라 원형이어서 끝과 앞이 그대로 이어진다
    reseed('stroke')
    d = 2.0
    rub = filt(noise(d, sr), sr, 300, 2200) + 0.7 * filt(noise(d, sr), sr, 700, 1200, soft=2)
    bristle = filt(noise(d, sr), sr, 2500, 5000)
    sway = 1 + 0.12 * filt(noise(d, sr), sr, 0, 3) / 0.012          # 누르는 힘이 천천히 조금 바뀜
    S['stroke'] = (rub + 0.12 * bristle) * np.clip(sway, 0.75, 1.25)
    reseed('save')
    S['save'] = reverb(mix(music_box(midi('G5'), 0.6, sr), np.concatenate([np.zeros(int(0.11 * sr)),
                                                                             music_box(midi('C6'), 0.9, sr)])), sr, 0.8, 0.2)
    reseed('delete')
    crump = np.zeros(int(0.35 * sr))
    for k in range(9):
        s = int(rng.uniform(0, 0.28) * sr)
        burst = filt(noise(0.04, sr), sr, 800, 6000) * np.exp(-t(0.04) / 0.01) * rng.uniform(0.3, 1)
        crump[s:s + len(burst)] += burst[:len(crump) - s]
    S['delete'] = crump * 0.6
    boop = lambda f: sweep(f, f * 0.85, 0.12, sr) * env(int(0.12 * sr), sr, 0.005, 0.08, 0.3, 0.03)  # noqa: E731
    S['deny'] = mix(boop(330), np.concatenate([np.zeros(int(0.14 * sr)), boop(280)])) * 0.6
    reseed('confirm')
    S['confirm'] = reverb(mix(*[np.concatenate([np.zeros(int(i * 0.07 * sr)), marimba(midi(n), 0.6, sr, 0.8)])
                                for i, n in enumerate(('C5', 'E5', 'G5', 'C6'))]), sr, 0.9, 0.2)
    S['select'] = marimba(midi('E5'), 0.35, sr, 0.7)
    S['place'] = mix(sweep(380, 760, 0.07, sr) * np.exp(-t(0.07) / 0.03), tick * 0.3) * 0.7
    # 틀 고르기: 나무 틀을 책상에 살짝 내려놓는 '톡' (낮은 몸통 + 나무 울림 두 개, 아주 짧게, 끝에 펠트 스침)
    reseed('frame')
    ft = t(0.16)
    S['frame'] = (0.9 * np.sin(2 * np.pi * 190 * ft) * np.exp(-ft / 0.035)
                  + 0.6 * np.sin(2 * np.pi * 540 * ft) * np.exp(-ft / 0.022)
                  + 0.25 * np.sin(2 * np.pi * 1390 * ft) * np.exp(-ft / 0.009)
                  + 0.15 * filt(noise(0.16, sr), sr, 300, 2500) * np.exp(-ft / 0.012)) * np.minimum(1, ft / 0.0015)
    reseed('page')
    paper = filt(noise(0.2, sr), sr, 1200, 7000)
    S['page'] = paper * (np.exp(-((t(0.2) - 0.04) / 0.025) ** 2) + 0.6 * np.exp(-((t(0.2) - 0.13) / 0.03) ** 2)) * 0.6

    # ---- 전투
    reseed('swing')
    w = filt(noise(0.24, sr), sr, 500, 4000)
    sweep_f = np.interp(t(0.24), [0, 0.24], [700, 2600])
    S['swing'] = w * np.sin(np.pi * t(0.24) / 0.24) ** 2 * 0.45 + 0.15 * np.sin(2 * np.pi * np.cumsum(sweep_f) / sr) * np.sin(np.pi * t(0.24) / 0.24) ** 4
    thud = sweep(170, 55, 0.16, sr) * np.exp(-t(0.16) / 0.05)
    reseed('hit')
    slap = filt(noise(0.05, sr), sr, 600, 5000) * np.exp(-t(0.05) / 0.01)
    # 맞기: 젖은 물감이 종이에 퍽 튀는 소리 (예전 '쿵 + 착' 은 e2e4bc5).
    #   둥근 '퍽' 몸통(짧게 떨어지는 낮은 음) + 촉촉한 물감 잡음(중저음만, 짧게) + 뒤따라 튀는 작은 물방울 몇 개
    reseed('splat')
    pt = t(0.11)
    body = np.sin(2 * np.pi * np.cumsum(np.interp(pt, [0, 0.11], [230, 95])) / sr) * np.exp(-pt / 0.03) * np.minimum(1, pt / 0.002)
    wet = filt(noise(0.16, sr), sr, 220, 1600) * np.exp(-t(0.16) / 0.04) * np.minimum(1, t(0.16) / 0.003)
    wet *= 1 + 0.5 * np.sin(2 * np.pi * 38 * t(0.16) + rng.uniform(0, 6))   # 질척하게 살짝 출렁
    splat = mix(body * 0.9, wet * 0.75)
    out = np.zeros(int(0.32 * sr))
    out[:len(splat)] += splat
    for _ in range(5):   # 튀어 떨어지는 작은 방울
        at = int(rng.uniform(0.04, 0.2) * sr)
        f0 = rng.uniform(700, 1300)
        dt_ = t(0.025)
        drop = np.sin(2 * np.pi * np.cumsum(f0 * (1 + 0.8 * dt_ / 0.025)) / sr) * np.exp(-dt_ / 0.006) * rng.uniform(0.08, 0.18)
        out[at:at + len(drop)] += drop[:len(out) - at]
    S['hit'] = reverb(out, sr, 0.4, 0.12)
    # 상성 유리: 띵(종) 없이 더 크고 묵직한 물감 퍽! (낮은 몸통 한 겹 + 넓게 튀는 물감 + 방울 더)
    reseed('crit')
    ct_ = t(0.16)
    heavy = np.sin(2 * np.pi * np.cumsum(np.interp(ct_, [0, 0.16], [150, 55])) / sr) * np.exp(-ct_ / 0.05) * np.minimum(1, ct_ / 0.002)
    spray = filt(noise(0.22, sr), sr, 300, 3000) * np.exp(-t(0.22) / 0.06) * np.minimum(1, t(0.22) / 0.003)
    cout = np.zeros(int(0.4 * sr))
    cout[:len(out)] += out
    cout[:len(heavy)] += heavy * 0.8
    cout[:len(spray)] += spray * 0.45
    for _ in range(4):   # 더 멀리 튀는 방울
        at = int(rng.uniform(0.08, 0.28) * sr)
        f0 = rng.uniform(600, 1100)
        dt_ = t(0.03)
        dr = np.sin(2 * np.pi * np.cumsum(f0 * (1 + 0.8 * dt_ / 0.03)) / sr) * np.exp(-dt_ / 0.007) * rng.uniform(0.08, 0.16)
        cout[at:at + len(dr)] += dr[:len(cout) - at]
    S['crit'] = reverb(cout, sr, 0.45, 0.14)
    twang = np.sin(2 * np.pi * 220 * t(0.3) + 3 * np.sin(2 * np.pi * 12 * t(0.3)) * np.exp(-t(0.3) / 0.05)) * np.exp(-t(0.3) / 0.08)
    S['shoot'] = mix(twang * 0.6, S['swing'][:int(0.18 * sr)] * 0.6)
    reseed('miss')
    S['miss'] = filt(noise(0.2, sr), sr, 2000, 8000) * np.sin(np.pi * t(0.2) / 0.2) ** 2 * 0.4
    tok = (np.sin(2 * np.pi * 880 * t(0.12)) + 0.5 * np.sin(2 * np.pi * 1870 * t(0.12))) * np.exp(-t(0.12) / 0.025)
    reseed('guard')
    S['guard'] = reverb(mix(tok * 0.6, np.concatenate([np.zeros(int(0.03 * sr)), music_box(midi('E6'), 0.5, sr, 0.25)])), sr, 0.6, 0.2)
    honk = lambda f0, f1: sweep(f0, f1, 0.13, sr, 'lin') * env(int(0.13 * sr), sr, 0.01, 0.1, 0.5, 0.04)  # noqa: E731
    S['taunt'] = mix(honk(300, 420) * 0.6, np.concatenate([np.zeros(int(0.15 * sr)), honk(380, 560) * 0.6]))
    reseed('support')
    S['support'] = reverb(mix(*[np.concatenate([np.zeros(int(i * 0.06 * sr)), music_box(midi(n), 0.7, sr, 0.6)])
                                for i, n in enumerate(('C6', 'E6', 'G6', 'C7'))],
                              filt(noise(0.5, sr), sr, 6000, 12000) * np.exp(-t(0.5) / 0.15) * 0.15), sr, 1.0, 0.3)
    hop = sweep(300, 650, 0.12, sr) * np.exp(-t(0.12) / 0.06)
    S['move'] = mix(hop * 0.5, np.concatenate([np.zeros(int(0.3 * sr)), thud[:int(0.08 * sr)] * 0.4]))
    ct = t(0.9)
    rise = np.sin(2 * np.pi * np.cumsum(np.interp(ct, [0, 0.9], [180, 760])) / sr) * (0.6 + 0.4 * np.sin(2 * np.pi * 14 * ct))
    reseed('charge')
    S['charge'] = reverb(mix(rise * (ct / 0.9) * 0.4, filt(noise(0.9, sr), sr, 800, 6000) * (ct / 0.9) ** 2 * 0.3), sr, 0.8, 0.25)
    boom = sweep(90, 32, 0.8, sr) * np.exp(-t(0.8) / 0.25)
    reseed('blast')
    S['blast'] = reverb(mix(boom, filt(noise(0.7, sr), sr, 60, 2500) * np.exp(-t(0.7) / 0.18) * 0.7,
                            bell(midi('E5'), 0.8, sr, 0.25)), sr, 1.4, 0.3)
    reseed('burn')
    cr = np.zeros(int(0.5 * sr))
    for k in range(26):
        s = int(rng.uniform(0, 0.46) * sr)
        pop = filt(noise(0.012, sr), sr, 1500, 9000) * rng.uniform(0.2, 1)
        cr[s:s + len(pop)] += pop
    S['burn'] = mix(cr * 0.6, filt(noise(0.5, sr), sr, 200, 1200) * np.sin(np.pi * t(0.5) / 0.5) * 0.25)
    vt = t(0.4)
    reseed('bind')
    S['bind'] = np.sin(2 * np.pi * np.cumsum(140 + 40 * np.sin(2 * np.pi * 9 * vt)) / sr) * np.sin(np.pi * vt / 0.4) * 0.5 \
        + filt(noise(0.4, sr), sr, 300, 2000) * np.sin(np.pi * vt / 0.4) * 0.2
    S['weak'] = filt(sweep(620, 220, 0.45, sr) * env(int(0.45 * sr), sr, 0.02, 0.3, 0.4, 0.1), sr, 0, 2500) * 0.6
    reseed('ink')
    S['ink'] = reverb(mix(*[np.concatenate([np.zeros(int(i * 0.05 * sr)), sweep(f, f * 1.6, 0.07, sr) * np.exp(-t(0.07) / 0.03) * 0.5])
                            for i, f in enumerate((700, 950, 1250))]), sr, 0.6, 0.2)
    reseed('break')
    S['break'] = mix(thud * 0.8, S['delete'] * 0.8, filt(noise(0.3, sr), sr, 100, 1500) * np.exp(-t(0.3) / 0.1) * 0.4)
    S['sink'] = mix(sweep(110, 38, 0.4, sr) * np.exp(-t(0.4) / 0.12), slap * 0.4)
    chord = mix(*[music_box(midi(n), 1.4, sr, 0.5) for n in ('C5', 'E5', 'G5', 'B5')])
    reseed('reveal')
    S['reveal'] = reverb(mix(chord, filt(noise(1.0, sr), sr, 3000, 11000) * (t(1.0) / 1.0) * np.exp(-t(1.0) / 0.6) * 0.2), sr, 1.4, 0.35)
    reseed('splash')
    spl = filt(noise(0.35, sr), sr, 700, 6000) * np.exp(-t(0.35) / 0.08) * 0.5
    S['splash'] = mix(spl, S['drop'] * 0.8)
    # 번개 징징: 지지직거리는 높은 윙 소리 두 번 (두 번째는 조금 작고 낮게)
    reseed('zap')
    def jing(dur, f0, vol):
        zt = t(dur)
        buzz = np.sign(np.sin(2 * np.pi * np.cumsum(np.interp(zt, [0, dur], [f0, f0 * 0.7])) / sr))   # 네모파 윙
        crackle = filt(noise(dur, sr), sr, 2500, 10000) * (rng.random(len(zt)) < 0.08)
        return filt(buzz * 0.5 + crackle * 1.2, sr, 300, 7000) * np.exp(-zt / (dur * 0.4)) * np.minimum(1, zt / 0.003) * vol
    S['zap'] = mix(jing(0.16, 1400, 1.0), np.concatenate([np.zeros(int(0.17 * sr)), jing(0.14, 1150, 0.7)]))
    # 얼림: 얼음이 쩡 하고 맺히는 소리 (높은 종 여럿 + 사각 결정 소리)
    reseed('freeze')
    frost = filt(noise(0.35, sr), sr, 5000, 12000) * np.exp(-t(0.35) / 0.08) * 0.25
    S['freeze'] = reverb(mix(frost, *[np.concatenate([np.zeros(int(i * 0.035 * sr)), bell(midi(n), 0.7, sr, 0.45)])
                                     for i, n in enumerate(('E7', 'B6', 'G#7'))]), sr, 0.9, 0.3)
    # 얼음 깸: 짧게 쩍 금 가는 소리
    # 독: 낮게 꾸르륵 올라오는 거품 몇 개 (보글)
    reseed('poison')
    out = np.zeros(int(0.5 * sr))
    for i in range(7):
        at = int((0.03 + i * 0.06 + rng.uniform(0, 0.03)) * sr)
        f0 = rng.uniform(170, 300) * (1 - 0.06 * i)
        bt = t(0.07)
        bub = np.sin(2 * np.pi * np.cumsum(f0 * (1 + 1.2 * bt / 0.07)) / sr) * np.exp(-bt / 0.02) * np.minimum(1, bt / 0.002)
        out[at:at + len(bub)] += bub[:len(out) - at] * rng.uniform(0.5, 1)
    S['poison'] = reverb(mix(out, filt(noise(0.5, sr), sr, 120, 700) * np.sin(np.pi * t(0.5) / 0.5) * 0.15), sr, 0.6, 0.2)
    # 풀 회복: 잎이 살랑 + 마림바 두 음이 부드럽게 올라간다
    reseed('grow')
    leaf = filt(noise(0.35, sr), sr, 2500, 8000) * np.sin(np.pi * t(0.35) / 0.35) ** 2 * 0.12
    S['grow'] = reverb(mix(leaf, marimba(midi('G5'), 0.4, sr, 0.5),
                           np.concatenate([np.zeros(int(0.1 * sr)), marimba(midi('D6'), 0.5, sr, 0.45)])), sr, 0.8, 0.25)
    # 눈부심 (빛): 반짝이가 사르르 일어나는 '샤아' + 오르골 세 음이 위로 흩어진다 (종 없이 부드럽게)
    reseed('blind')
    bt_ = t(0.6)
    shimmer = filt(noise(0.6, sr), sr, 6000, 14000) * np.sin(np.pi * np.minimum(1, bt_ / 0.6)) ** 1.5         * (0.7 + 0.3 * np.sin(2 * np.pi * 23 * bt_)) * 0.3
    S['blind'] = reverb(mix(shimmer, *[np.concatenate([np.zeros(int(i * 0.07 * sr)), music_box(midi(n), 0.5, sr, 0.4)])
                                       for i, n in enumerate(('E6', 'G#6', 'B6'))]), sr, 0.9, 0.3)
    # 느려짐: 테이프가 늘어지듯 음이 축 처진다
    st_ = t(0.45)
    S['slow'] = np.sin(2 * np.pi * np.cumsum(np.interp(st_, [0, 0.45], [520, 180]) * (1 + 0.04 * np.sin(2 * np.pi * 7 * st_))) / sr) \
        * env(len(st_), sr, 0.01, 0.3, 0.5, 0.12) * 0.5
    # 물 (약화 + 느려짐): 물을 뒤집어쓰는 '촤' + 둥근 '퐁' + 뒤따라 똑똑 떨어지는 물방울 (음이 올라가는 짧은 사인)
    reseed('soak')
    sk = np.zeros(int(0.7 * sr))
    wash_ = filt(noise(0.3, sr), sr, 500, 5000) * np.exp(-t(0.3) / 0.07) * np.minimum(1, t(0.3) / 0.004) * 0.55
    pt = t(0.16)
    plop = np.sin(2 * np.pi * np.cumsum(np.interp(pt, [0, 0.03, 0.16], [260, 520, 430])) / sr) * np.exp(-pt / 0.045) * 0.8
    sk[:len(wash_)] += wash_
    sk[:len(plop)] += plop
    for i, (at, f0) in enumerate(((0.22, 1150), (0.36, 980), (0.5, 1250))):
        dt_ = t(0.05)
        d_ = np.sin(2 * np.pi * np.cumsum(f0 * (1 + 0.9 * dt_ / 0.05)) / sr) * np.exp(-dt_ / 0.012) * (0.35 - 0.07 * i)
        s0 = int(at * sr)
        sk[s0:s0 + len(d_)] += d_[:len(sk) - s0]
    S['soak'] = reverb(sk, sr, 0.7, 0.22)
    reseed('thaw')
    S['thaw'] = mix(*[np.concatenate([np.zeros(int(rng.uniform(0, 0.08) * sr)),
                                      filt(noise(0.03, sr), sr, 2500, 11000) * np.exp(-t(0.03) / 0.006) * rng.uniform(0.4, 1)])
                      for _ in range(6)], bell(midi('C7'), 0.25, sr, 0.2))
    reseed('win')
    S['win'] = reverb(mix(*[np.concatenate([np.zeros(int(i * 0.12 * sr)), music_box(midi(n), 1.6, sr, 0.8)])
                            for i, n in enumerate(('C5', 'E5', 'G5', 'C6', 'E6'))],
                          np.concatenate([np.zeros(int(0.5 * sr)), pad([midi('C4'), midi('E4'), midi('G4')], 1.8, sr, 0.5)])), sr, 1.5, 0.3)
    reseed('lose')
    S['lose'] = reverb(mix(*[np.concatenate([np.zeros(int(i * 0.28 * sr)), music_box(midi(n), 1.4, sr, 0.7)])
                             for i, n in enumerate(('E5', 'C5', 'A4', 'E4'))],
                           np.concatenate([np.zeros(int(0.3 * sr)), pad([midi('A3'), midi('C4'), midi('E4')], 1.9, sr, 0.45)])), sr, 1.5, 0.3)
    # ---- 잉크 섞기: 그릇 속 물감을 젓는 소리. 액체 소리는 아주 작은 거품이 잔뜩 터지는 소리라서
    #      (거품 하나 = 음이 살짝 올라가며 금방 사라지는 사인, 작을수록 높고 작다) 거품 구름만 (낮은 물결은 뺐다).
    #      한 번 휘젓는 길이 0.5초, 세 가지를 번갈아 튼다
    STIR_PITCH = 0.7   # 거품 음 높이 배율 (1 = 처음 소리, 0.7 ≈ 반 옥타브 낮게)
    for i in range(3):
        reseed(f'stir_{i}')
        d = 0.5
        tt = t(d)
        noise(d, sr), rng.uniform(3, 5)   # 낮은 물결은 뺐다 (쓰던 잡음 씨앗만 넘겨 거품은 그대로)
        out = np.zeros(len(tt))
        n = int(rng.integers(34, 46))
        for _ in range(n):
            # 출렁임이 클 때 거품이 많이 생긴다
            at = d * np.clip(0.5 + 0.28 * rng.standard_normal(), 0.02, 0.9)
            f0 = float(np.exp(rng.uniform(np.log(380), np.log(1700)))) * STIR_PITCH
            tau = float(np.clip(9.0 / f0, 0.004, 0.022 / STIR_PITCH))
            bd = tau * 5
            bt = t(bd)
            f = f0 * (1 + 0.9 * bt / bd)                                         # 터지며 음이 올라간다
            bub = np.sin(2 * np.pi * np.cumsum(f) / sr) * np.exp(-bt / tau) * np.minimum(1, bt / 0.0006)
            amp = (f0 / (380 * STIR_PITCH)) ** -0.55 * rng.uniform(0.35, 1.0)
            s0 = int(at * sr)
            seg = bub[:max(0, len(out) - s0)] * amp * 0.5
            out[s0:s0 + len(seg)] += seg
        S[f'stir_{i}'] = reverb(out, sr, 0.35, 0.12)
    for name, x in S.items():
        if only and name not in only:
            continue
        save(x, sr, 'sfx', name + '.wav', peak=LEVEL[name])


LEVEL = {   # 효과음마다 가장 큰 소리 (0 ~ 1)
    'click': 0.36, 'drop': 0.28, 'undo': 0.28,
    'stroke': 0.2, 'page': 0.38, 'frame': 0.34, 'select': 0.38, 'place': 0.4,
    'deny': 0.42, 'save': 0.5, 'confirm': 0.55, 'delete': 0.42,
    'swing': 0.42, 'hit': 0.68, 'crit': 0.78, 'shoot': 0.5, 'miss': 0.38, 'guard': 0.5, 'taunt': 0.5,
    'support': 0.55, 'move': 0.35, 'charge': 0.6, 'blast': 0.9, 'burn': 0.5, 'bind': 0.5, 'weak': 0.48,
    'stir_0': 0.5, 'stir_1': 0.5, 'stir_2': 0.5,
    'ink': 0.5, 'break': 0.72, 'sink': 0.72, 'reveal': 0.65, 'splash': 0.48, 'zap': 0.5, 'freeze': 0.5, 'thaw': 0.45, 'poison': 0.5, 'grow': 0.45, 'slow': 0.42, 'soak': 0.5, 'blind': 0.42, 'win': 0.8, 'lose': 0.7,
}


# ================================================================ 배경음
class Song:
    """박자표·빠르기·마디 수로 길이를 정하고, 음을 박(beat) 위치에 얹는다 (끝을 넘치면 앞으로 감아 끊김 없이 반복)."""

    def __init__(self, bpm, beats_per_bar, bars, sr=BGM_RATE):
        self.sr, self.bpm, self.bpb, self.bars = sr, bpm, beats_per_bar, bars
        self.beat = 60 / bpm
        self.buf = np.zeros(int(round(bars * beats_per_bar * self.beat * sr)))

    def add(self, beat, sig, vol=1.0):
        s = int(round(beat * self.beat * self.sr)) % len(self.buf)
        n = len(self.buf)
        sig = sig * vol
        first = min(len(sig), n - s)
        self.buf[s:s + first] += sig[:first]
        rest = sig[first:]
        while len(rest):
            k = min(len(rest), n)
            self.buf[:k] += rest[:k]
            rest = rest[k:]

    def melody(self, notes, inst, vol=1.0, start=0.0, gate=1.6):
        """notes: [(음 이름 또는 None 쉼표, 박 수), ...] 를 차례로."""
        b = start
        for n, length in notes:
            if n:
                self.add(b, inst(midi(n), max(0.25, length * self.beat * gate), self.sr), vol)
            b += length

    def render(self, wet=0.28, size=1.6):
        return reverb(self.buf, self.sr, size, wet, loop=True)


def chord_notes(name):
    """'Am' 'F' 'G' 'E' 'Bb' 'C#dim' 같은 코드 → 3화음 음 이름 (가운데 옥타브 4)."""
    roots = {'C': 0, 'C#': 1, 'Db': 1, 'D': 2, 'Eb': 3, 'E': 4, 'F': 5, 'F#': 6, 'G': 7, 'Ab': 8, 'A': 9, 'Bb': 10, 'B': 11}
    root = name[:2] if name[:2] in roots else name[0]
    q = name[len(root):]
    r = roots[root]
    third = 3 if q.startswith('m') else 4
    return [r, r + third, r + 7]


def nf(semi, octave):
    return 440.0 * 2 ** ((12 * (octave + 1) + semi - 69) / 12)


def song_title():
    s = Song(84, 3, 16)
    chords = ['F', 'C', 'Dm', 'Bb', 'F', 'Gm', 'C', 'C', 'F', 'Am', 'Bb', 'F', 'Gm', 'C', 'F', 'F']
    mel = [('A4', 2), ('C5', 1), ('G4', 3), ('F4', 1), ('A4', 1), ('D5', 1), ('D5', 2), ('C5', 1),
           ('A4', 1), ('C5', 1), ('F5', 1), ('E5', 1.5), ('D5', .5), ('Bb4', 1), ('C5', 2), ('G4', 1), ('C5', 3),
           ('A4', 2), ('C5', 1), ('E5', 3), ('D5', 1), ('C5', 1), ('Bb4', 1), ('A4', 2), ('F4', 1),
           ('G4', 1), ('Bb4', 1), ('D5', 1), ('E5', 2), ('G4', 1), ('F4', 3), (None, 3)]
    s.melody(mel, music_box, 0.55)
    for i, c in enumerate(chords):
        tones = chord_notes(c)
        b = i * 3
        s.add(b, pizz(nf(tones[0], 2), 1.2, s.sr), 0.45)                         # 쿵
        for k, tone in enumerate(tones[1:]):                                     # 짝 짝
            s.add(b + 1 + k, music_box(nf(tone, 4), 0.8, s.sr), 0.2)
        s.add(b, pad([nf(x, 3) for x in tones], 3 * s.beat + 0.3, s.sr), 0.22)
    return s.render(0.32, 2.0)


def song_prepare():
    s = Song(104, 4, 16)
    chords = ['G', 'Em', 'C', 'D', 'G', 'Em', 'Am', 'G', 'C', 'D', 'Bm', 'Em', 'C', 'D', 'G', 'G']
    mel = [('B4', 1), ('D5', 1), ('G5', 1), ('D5', 1), ('E5', 1.5), ('D5', .5), ('B4', 2),
           ('C5', 1), ('E5', 1), ('G5', 1), ('E5', 1), ('F#5', 2), ('D5', 2),
           ('B4', .5), ('C5', .5), ('D5', 1), ('G5', 1), ('D5', 1), ('E5', 1), ('G5', 1), ('E5', 1), ('B4', 1),
           ('C5', 1), ('A4', 1), ('D5', 1), ('F#4', 1), ('G4', 3), (None, 1),
           ('E5', 1), ('G5', 1), ('E5', 1), ('C5', 1), ('D5', 1), ('F#5', 1), ('A5', 2),
           ('B5', 1.5), ('A5', .5), ('F#5', 1), ('D5', 1), ('E5', 2), ('B4', 2),
           ('C5', 1), ('E5', 1), ('G5', 1), ('C6', 1), ('B5', 1), ('A5', 1), ('F#5', 1), ('D5', 1),
           ('G5', 2), ('D5', 1), ('B4', 1), ('G4', 3), (None, 1)]
    s.melody(mel, marimba, 0.55, gate=1.2)
    for i, c in enumerate(chords):
        tones = chord_notes(c)
        b = i * 4
        for k, tone in enumerate((tones[0], tones[2], tones[0], tones[2])):    # 통통 걷는 베이스
            s.add(b + k, pizz(nf(tone, 2 if k % 2 == 0 else 2), 0.5, s.sr), 0.5)
        for k in range(8):                                                       # 살랑 셰이커
            s.add(b + k * 0.5, shaker(s.sr, 0.9 if k % 2 else 0.5))
        for k in (1, 3):
            s.add(b + k, brush(s.sr, 0.6))
        s.add(b, pad([nf(x, 4) for x in tones], 4 * s.beat + 0.3, s.sr), 0.16)
    return s.render(0.25, 1.4)


def song_battle():
    """잡몹 전투 (모험): D 장조, 밝고 씩씩하게 (보스곡 D 단조와 짝). 피리 멜로디 + 통통 베이스 + 뒷박 마림바."""
    s = Song(140, 4, 16)
    chords = ['D', 'A', 'Bm', 'G', 'D', 'A', 'G', 'A', 'Bm', 'G', 'D', 'A', 'G', 'A', 'D', 'A']
    mel = [('A4', .5), ('D5', .5), ('F#5', 1), ('E5', .5), ('D5', .5), ('E5', 1),
           ('C#5', 1), ('E5', 1), ('A5', 1.5), ('G5', .5),
           ('F#5', 1), ('D5', .5), ('B4', .5), ('D5', 1), ('F#5', 1),
           ('G5', 1.5), ('F#5', .5), ('E5', 1), ('D5', 1),
           ('A4', .5), ('D5', .5), ('F#5', 1), ('A5', 1), ('F#5', 1),
           ('E5', 1), ('C#5', .5), ('E5', .5), ('A5', 1), ('G5', 1),
           ('F#5', 1), ('G5', .5), ('F#5', .5), ('E5', 1), ('B4', 1),
           ('C#5', 2), ('E5', 1), ('A4', 1),
           ('B4', 1), ('D5', 1), ('F#5', 1), ('B5', 1),
           ('B5', .5), ('A5', .5), ('G5', 1), ('D5', 1), ('B4', 1),
           ('A4', .5), ('D5', .5), ('F#5', 1), ('A5', 1.5), ('F#5', .5),
           ('E5', 1), ('A5', 1), ('C#6', 1), ('A5', 1),
           ('B5', 1.5), ('A5', .5), ('G5', 1), ('E5', 1),
           ('F#5', 1), ('E5', 1), ('C#5', 1), ('A4', 1),
           ('D5', 1), ('F#5', 1), ('A5', 1), ('D6', 1),
           ('C#6', 1.5), ('A5', .5), ('E5', 1), ('C#5', 1)]
    s.melody(mel, flute, 0.5, gate=1.0)
    s.melody(mel, music_box, 0.12, gate=1.0)                                  # 오르골이 살짝 겹쳐 반짝
    for i, c in enumerate(chords):
        tones = chord_notes(c)
        b = i * 4
        for k, tone in enumerate((tones[0], tones[2] - 12, tones[0] + 12, tones[2] - 12)):
            s.add(b + k, pizz(nf(tone, 2), 0.45, s.sr), 0.5)
        for k in (0.5, 1.5, 2.5, 3.5):                                          # 뒷박에 짧은 마림바 화음
            for tone in tones:
                s.add(b + k, marimba(nf(tone, 4), 0.25, s.sr), 0.1)
        for k in (0, 2):
            s.add(b + k, kick(s.sr), 0.55)
        for k in (1, 3):
            s.add(b + k, brush(s.sr), 0.7)
        for k in range(8):
            s.add(b + k * 0.5, shaker(s.sr), 0.15)
        s.add(b, pad([nf(x, 3) for x in tones], 4 * s.beat + 0.2, s.sr), 0.12)
    return s.render(0.22, 1.3)


def song_boss():
    s = Song(144, 4, 16)
    chords = ['Dm', 'Bb', 'C', 'A', 'Dm', 'Bb', 'Gm', 'A', 'Bb', 'C', 'Dm', 'Dm', 'Gm', 'A', 'Dm', 'A']
    mel = [('D5', 1), ('F5', 1), ('A5', 1), ('G5', .5), ('F5', .5), ('Bb5', 2), ('A5', 1), ('F5', 1),
           ('G5', 1), ('E5', 1), ('C5', 1), ('E5', 1), ('C#5', 3), ('A4', 1),
           ('D5', .5), ('E5', .5), ('F5', 1), ('A5', 1), ('D6', 1), ('C6', 1), ('Bb5', 1), ('A5', 1), ('F5', 1),
           ('G5', 1.5), ('A5', .5), ('Bb5', 1), ('G5', 1), ('A5', 2), ('E5', 1), ('C#5', 1),
           ('F5', 1), ('D5', 1), ('Bb4', 1), ('D5', 1), ('E5', 1), ('C5', 1), ('G5', 1), ('E5', 1),
           ('F5', 1), ('A5', 1), ('D6', 1), ('A5', 1), ('F5', 2), ('D5', 2),
           ('G5', 1), ('Bb5', 1), ('D6', 1), ('Bb5', 1), ('A5', 1), ('C#6', 1), ('E6', 1), ('C#6', 1),
           ('D6', 2), ('A5', 1), ('F5', 1), ('E5', 2), ('C#5', 2)]
    s.melody(mel, music_box, 0.5, gate=1.2)
    s.melody([(n and n[:-1] + str(int(n[-1]) - 1), d) for n, d in mel], bell, 0.16, gate=1.2)   # 한 옥타브 아래 종이 받쳐서 묵직하게
    for i, c in enumerate(chords):
        tones = chord_notes(c)
        b = i * 4
        for k in range(16):                                                      # 다다다닥 낮은 마림바
            tone = (tones[0], tones[0], tones[1], tones[2])[k % 4]
            s.add(b + k * 0.25, marimba(nf(tone, 3), 0.22, s.sr), 0.22 if k % 4 == 0 else 0.14)
        for k in range(8):
            s.add(b + k * 0.5, pizz(nf(tones[0], 2), 0.25, s.sr), 0.5)
        for k in (0, 1, 2, 3, 3.5):
            s.add(b + k, kick(s.sr), 0.62 if k in (0, 2) else 0.45)
        for k in (1, 3):
            s.add(b + k, brush(s.sr, 1.0, 0.2), 1.0)
        for k in range(16):
            s.add(b + k * 0.25, shaker(s.sr), 0.3 if k % 2 else 0.15)
        s.add(b, pad([nf(x, 3) for x in tones] + [nf(tones[0], 2)], 4 * s.beat + 0.2, s.sr), 0.2)
        if i % 4 == 0:                                                           # 네 마디마다 둥 (팀파니처럼)
            s.add(b, sweep(90, 60, 1.0, s.sr) * np.exp(-t_(1.0, s.sr) / 0.35), 0.6)
    return s.render(0.24, 1.4)


def bgm_all():
    for name, fn in (('title', song_title), ('prepare', song_prepare), ('battle', song_battle), ('boss', song_boss)):
        reseed(name)
        save(fn(), BGM_RATE, 'bgm', name + '.wav', peak=0.62)   # 배경음은 효과음 아래에 깔리게


if __name__ == '__main__':
    if len(sys.argv) > 1:   # 이름을 주면 그 효과음만 (다른 소리는 그대로)
        sfx_all(set(sys.argv[1:]))
    else:
        sfx_all()
        bgm_all()
