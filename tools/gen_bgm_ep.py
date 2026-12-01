"""에피 1~7 잡몹 전투 배경음 (sound/bgm/battle_w<에피>.wav). tools/gen_sound.py 의 악기·Song 을 그대로 쓴다.
에피 0 은 gen_sound.py 의 battle.wav (D 장조 모험곡), 보스 스테이지는 boss.wav 그대로.

- 1 불타던 언덕   E 단조(프리지안 빛) 132  마림바 리드 + 몰아치는 북, 여덟 박 베이스
- 2 덩굴 늪       D 도리안 96          낮은 피리 + 개구리처럼 퐁퐁 마림바, 느릿한 걷는 베이스
- 3 얼어붙은 호수 A 단조 왈츠 90       오르골 + 종 반짝임, 넓은 패드
- 4 바람 골짜기   G 믹솔리디안 150     피리 + 셰이커, 네 마디마다 바람 쉭
- 5 모래 들판     D 프리지안 도미넌트 116  피리 + 마림바 겹침, 낮은 D 드론, 둥 탁탁 북
- 6 구름 다리     Bb 장조 100          오르골 + 종, 두꺼운 패드, 부드러운 북
- 7 남자의 작업실 C 장조 124           오르골·마림바, 똑딱 시계 셰이커, 스타카토 베이스

실행:  python tools/gen_bgm_ep.py [에피 ...]
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import gen_sound as g  # noqa: E402
from gen_sound import (Song, chord_notes, nf, music_box, marimba, pizz, bell, pad, flute, kick, brush, shaker,  # noqa: E402
                       filt, noise, sweep, t_)


def phrase(*bars):
    """마디마다 [(음, 박), ...] 를 이어 붙인다."""
    return [n for bar in bars for n in bar]


def check(s, mel, start=0.0):
    total = sum(d for _, d in mel)
    assert abs(start + total - s.bars * s.bpb) < 1e-6 or start + total <= s.bars * s.bpb, total


def whoosh(sr, dur=2.4):
    """바람 쉭: 띠 잡음이 부풀었다 빠진다."""
    t = t_(dur, sr)
    x = filt(noise(dur, sr), sr, 400, 2400)
    return x * np.sin(np.pi * t / dur) ** 2 * 0.6


def tom(sr, f=110, vel=1.0):
    t = t_(0.35, sr)
    return sweep(f * 1.4, f, 0.35, sr) * np.exp(-t / 0.12) * vel


# ================================================================ 1 불타던 언덕
def song_w1():
    s = Song(132, 4, 16)
    chords = ['Em', 'F', 'Em', 'D', 'C', 'D', 'Em', 'Em', 'Am', 'G', 'F', 'Em', 'Am', 'B', 'Em', 'Em']
    mel = phrase([('E5', 1), ('G5', .5), ('F5', .5), ('E5', 1), ('B4', 1)],
                 [('C5', 1), ('F5', 1), ('A5', 1.5), ('G5', .5)],
                 [('G5', 1), ('F5', 1), ('E5', 1), ('B4', 1)],
                 [('D5', 1), ('F#5', 1), ('A5', 2)],
                 [('G5', 1), ('E5', 1), ('C5', 1), ('E5', 1)],
                 [('F#5', 1.5), ('E5', .5), ('D5', 1), ('A4', 1)],
                 [('B4', 1), ('E5', 1), ('G5', 1), ('B5', 1)],
                 [('E5', 3), (None, 1)],
                 [('A5', 1), ('C6', 1), ('B5', .5), ('A5', .5), ('E5', 1)],
                 [('D5', 1), ('G5', 1), ('B5', 2)],
                 [('A5', 1), ('G5', .5), ('F5', .5), ('C5', 1), ('F5', 1)],
                 [('E5', 1), ('G5', 1), ('B4', 2)],
                 [('C5', 1), ('E5', 1), ('A5', 1), ('C6', 1)],
                 [('B5', 1.5), ('A5', .5), ('F#5', 1), ('D#5', 1)],
                 [('E5', 1), ('F5', 1), ('G5', 1), ('B5', 1)],
                 [('E5', 3), (None, 1)])
    check(s, mel)
    s.melody(mel, marimba, 0.55, gate=1.0)
    s.melody(mel, flute, 0.22, gate=1.0)
    for i, c in enumerate(chords):
        tones = chord_notes(c)
        b = i * 4
        for k in range(8):                                                     # 몰아치는 여덟 박 베이스
            s.add(b + k * 0.5, pizz(nf(tones[0], 2), 0.25, s.sr), 0.5 if k % 2 == 0 else 0.35)
        for k in (0, 1.5, 2, 3):                                               # 둥 . 둥둥 둥
            s.add(b + k, kick(s.sr), 0.6)
        for k in (1, 3):
            s.add(b + k, brush(s.sr, 1.0, 0.18), 0.8)
        if i % 2 == 1:                                                         # 두 마디마다 둥둥 북
            s.add(b + 3, tom(s.sr, 120), 0.45)
            s.add(b + 3.5, tom(s.sr, 95), 0.5)
        s.add(b, pad([nf(x, 3) for x in tones], 4 * s.beat + 0.2, s.sr), 0.14)
    return s.render(0.22, 1.3)


# ================================================================ 2 덩굴 늪
def song_w2():
    s = Song(96, 4, 16)
    chords = ['Dm', 'G', 'Dm', 'G', 'Am', 'C', 'Dm', 'Dm', 'F', 'C', 'G', 'Dm', 'Am', 'G', 'Dm', 'Dm']
    mel = phrase([('D4', 1), ('F4', .5), ('A4', 1.5), ('G4', 1)],
                 [('B4', 1), ('A4', .5), ('G4', .5), ('D4', 2)],
                 [('F4', 1), ('A4', 1), ('C5', 1), ('A4', 1)],
                 [('B4', 2), ('G4', 2)],
                 [('A4', 1), ('C5', 1), ('E5', 1.5), ('D5', .5)],
                 [('C5', 1), ('G4', 1), ('E4', 2)],
                 [('F4', 1), ('E4', .5), ('D4', .5), ('A4', 1), ('C5', 1)],
                 [('D5', 3), (None, 1)],
                 [('A4', 1), ('C5', 1), ('F5', 1), ('E5', 1)],
                 [('G5', 1.5), ('E5', .5), ('C5', 2)],
                 [('B4', 1), ('D5', 1), ('G5', 1), ('F5', 1)],
                 [('F5', 1), ('D5', 1), ('A4', 2)],
                 [('E5', 1), ('C5', .5), ('A4', .5), ('E4', 1), ('A4', 1)],
                 [('B4', 1), ('D5', 1), ('G4', 2)],
                 [('A4', 1), ('F4', 1), ('E4', 1), ('C4', 1)],
                 [('D4', 3), (None, 1)])
    check(s, mel)
    s.melody(mel, flute, 0.55, gate=1.1)
    for i, c in enumerate(chords):
        tones = chord_notes(c)
        b = i * 4
        for k, (beat, tone) in enumerate(((0, tones[0]), (1.5, tones[2] - 12), (2, tones[0]), (3.5, tones[1]))):   # 느릿 걷는 베이스
            s.add(b + beat, pizz(nf(tone, 2), 0.5, s.sr), 0.55)
        for beat in (0.5, 2.75):                                               # 퐁 퐁 (개구리)
            tone = tones[(i + int(beat)) % 3]
            s.add(b + beat, marimba(nf(tone, 4), 0.3, s.sr), 0.22)
        s.add(b, kick(s.sr), 0.45)
        s.add(b + 2.5, kick(s.sr), 0.3)
        for k in (1, 3):
            s.add(b + k, brush(s.sr, 0.7, 0.22), 0.6)
        s.add(b, pad([nf(x, 3) for x in tones], 4 * s.beat + 0.3, s.sr), 0.2)
    return s.render(0.3, 1.8)


# ================================================================ 3 얼어붙은 호수 (왈츠)
def song_w3():
    s = Song(90, 3, 16)
    chords = ['Am', 'F', 'C', 'G', 'Am', 'F', 'E', 'E', 'Am', 'Dm', 'G', 'C', 'F', 'Dm', 'E', 'Am']
    mel = phrase([('E5', 2), ('A5', 1)], [('C6', 1.5), ('B5', .5), ('A5', 1)], [('G5', 2), ('E5', 1)],
                 [('D5', 2), ('B4', 1)], [('C5', 1), ('E5', 1), ('A5', 1)], [('A5', 1), ('G5', 1), ('F5', 1)],
                 [('E5', 1), ('G#5', 1), ('B5', 1)], [('E5', 3)],
                 [('A5', 2), ('C6', 1)], [('D6', 1.5), ('C6', .5), ('A5', 1)], [('B5', 2), ('G5', 1)],
                 [('C6', 1), ('E5', 1), ('G5', 1)], [('A5', 2), ('F5', 1)], [('D5', 1), ('F5', 1), ('A5', 1)],
                 [('G#5', 1.5), ('B5', .5), ('E5', 1)], [('A5', 3)])
    check(s, mel)
    s.melody(mel, music_box, 0.6, gate=1.4)
    s.melody([(n and n[:-1] + str(int(n[-1]) + 1), d) for n, d in mel], bell, 0.07, gate=1.2)   # 한 옥타브 위 얼음 반짝
    for i, c in enumerate(chords):
        tones = chord_notes(c)
        if c == 'E':
            tones = [4, 8, 11]
        b = i * 3
        s.add(b, pizz(nf(tones[0], 2), 1.0, s.sr), 0.45)                     # 쿵
        for k in (1, 2):                                                       # 짝 짝
            for tone in tones[1:]:
                s.add(b + k, music_box(nf(tone, 4), 0.6, s.sr), 0.12)
        s.add(b, pad([nf(x, 3) for x in tones] + [nf(tones[0], 4)], 3 * s.beat + 0.4, s.sr), 0.26)
        if i % 2 == 0:
            s.add(b + 2.5, bell(nf(tones[2], 6), 1.2, s.sr), 0.08)
        s.add(b + 1, shaker(s.sr, 0.6), 0.12)
    return s.render(0.36, 2.2)


# ================================================================ 4 바람 골짜기
def song_w4():
    s = Song(150, 4, 16)
    chords = ['G', 'F', 'C', 'G', 'G', 'F', 'C', 'D', 'Em', 'C', 'G', 'D', 'Em', 'F', 'C', 'G']
    mel = phrase([('D5', .5), ('G5', .5), ('B5', 1), ('A5', .5), ('G5', .5), ('D5', 1)],
                 [('C5', 1), ('F5', 1), ('A5', 1), ('G5', 1)],
                 [('E5', 1.5), ('G5', .5), ('C6', 1), ('B5', 1)],
                 [('G5', 2), ('D5', 2)],
                 [('B4', .5), ('D5', .5), ('G5', 1), ('B5', 1), ('A5', 1)],
                 [('A5', .5), ('G5', .5), ('F5', 1), ('C5', 1), ('F5', 1)],
                 [('E5', 1), ('G5', 1), ('C6', 1), ('E6', 1)],
                 [('D6', 2), ('A5', 1), ('F#5', 1)],
                 [('E5', 1), ('G5', 1), ('B5', 1.5), ('A5', .5)],
                 [('G5', 1), ('E5', 1), ('C5', 2)],
                 [('D5', 1), ('G5', 1), ('B5', 1), ('D6', 1)],
                 [('C6', 1.5), ('B5', .5), ('A5', 2)],
                 [('B5', 1), ('G5', 1), ('E5', 1), ('G5', 1)],
                 [('F5', 1), ('A5', 1), ('C6', 1), ('A5', 1)],
                 [('G5', 1), ('E5', 1), ('C5', 1), ('E5', 1)],
                 [('G5', 3), (None, 1)])
    check(s, mel)
    s.melody(mel, flute, 0.55, gate=1.0)
    s.melody(mel, music_box, 0.1, gate=1.0)
    for i, c in enumerate(chords):
        tones = chord_notes(c)
        b = i * 4
        for k, tone in enumerate((tones[0], tones[2] - 12, tones[0], tones[1])):
            s.add(b + k, pizz(nf(tone, 2), 0.4, s.sr), 0.45)
        for k in range(16):                                                    # 살랑살랑 셰이커
            s.add(b + k * 0.25, shaker(s.sr), 0.22 if k % 2 else 0.1)
        for k in (0, 2):
            s.add(b + k, kick(s.sr), 0.5)
        for k in (1, 3):
            s.add(b + k, brush(s.sr), 0.6)
        if i % 4 == 0:                                                         # 바람 쉭
            s.add(b, whoosh(s.sr), 0.5)
        s.add(b, pad([nf(x, 4) for x in tones], 4 * s.beat + 0.2, s.sr), 0.1)
    return s.render(0.26, 1.6)


# ================================================================ 5 모래 들판
def song_w5():
    s = Song(116, 4, 16)
    chords = ['D', 'Eb', 'D', 'D', 'Gm', 'Eb', 'D', 'D', 'Gm', 'Cm', 'D', 'Eb', 'Gm', 'Eb', 'D', 'D']
    mel = phrase([('D5', 1), ('Eb5', .5), ('F#5', 1.5), ('G5', 1)],
                 [('Bb5', 1.5), ('G5', .5), ('Eb5', 2)],
                 [('F#5', 1), ('A5', 1), ('G5', .5), ('F#5', .5), ('Eb5', 1)],
                 [('D5', 3), (None, 1)],
                 [('G5', 1), ('Bb5', 1), ('D6', 1), ('C6', 1)],
                 [('Bb5', 1), ('G5', .5), ('Eb5', .5), ('G5', 1), ('Bb5', 1)],
                 [('A5', 1), ('G5', .5), ('F#5', .5), ('Eb5', 1), ('F#5', 1)],
                 [('D5', 3), (None, 1)],
                 [('D6', 1), ('C6', .5), ('Bb5', .5), ('A5', 1), ('G5', 1)],
                 [('Eb6', 1.5), ('D6', .5), ('C6', 2)],
                 [('A5', 1), ('F#5', 1), ('D5', 1), ('F#5', 1)],
                 [('G5', 1), ('Bb5', 1), ('Eb6', 2)],
                 [('D6', 1), ('Bb5', 1), ('G5', 1), ('D5', 1)],
                 [('Eb5', 1), ('G5', 1), ('Bb5', 1), ('G5', 1)],
                 [('F#5', 1), ('Eb5', 1), ('D5', 1), ('A4', 1)],
                 [('D5', 3), (None, 1)])
    check(s, mel)
    s.melody(mel, flute, 0.5, gate=1.0)
    s.melody(mel, marimba, 0.2, gate=1.0)
    for i, c in enumerate(chords):
        tones = chord_notes(c)
        b = i * 4
        s.add(b, pad([nf(2, 2), nf(9, 2)], 4 * s.beat + 0.3, s.sr), 0.22)   # 낮은 D 드론
        for beat, tone in ((0, tones[0]), (1.5, tones[0]), (2, tones[2] - 12), (3, tones[0])):
            s.add(b + beat, pizz(nf(tone, 2), 0.35, s.sr), 0.45)
        for beat, v in ((0, 0.55), (1.5, 0.35), (2, 0.5)):                      # 둥 . 둥 둥
            s.add(b + beat, tom(s.sr, 100), v)
        for beat in (0.5, 1, 2.5, 3, 3.5):                                     # 탁 탁
            s.add(b + beat, brush(s.sr, 0.8, 0.1), 0.5)
        for k in range(8):
            s.add(b + k * 0.5, shaker(s.sr), 0.25)
        s.add(b, pad([nf(x, 4) for x in tones], 4 * s.beat + 0.2, s.sr), 0.08)
    return s.render(0.24, 1.5)


# ================================================================ 6 구름 다리
def song_w6():
    s = Song(100, 4, 16)
    chords = ['Bb', 'F', 'Gm', 'Eb', 'Bb', 'F', 'Eb', 'F', 'Gm', 'Eb', 'Bb', 'F', 'Eb', 'F', 'Bb', 'Bb']
    mel = phrase([('D5', 1), ('F5', 1), ('Bb5', 2)],
                 [('A5', 1), ('C6', 1), ('F5', 2)],
                 [('G5', 1), ('Bb5', 1), ('D6', 1.5), ('C6', .5)],
                 [('Bb5', 2), ('G5', 2)],
                 [('F5', 1), ('Bb5', 1), ('D6', 1), ('F6', 1)],
                 [('Eb6', 1.5), ('D6', .5), ('C6', 2)],
                 [('Bb5', 1), ('G5', 1), ('Eb5', 1), ('G5', 1)],
                 [('F5', 3), (None, 1)],
                 [('D6', 1), ('Bb5', 1), ('G5', 2)],
                 [('Eb6', 1), ('D6', .5), ('C6', .5), ('Bb5', 2)],
                 [('D6', 1), ('F6', 1), ('D6', 1), ('Bb5', 1)],
                 [('C6', 2), ('A5', 2)],
                 [('G5', 1), ('Bb5', 1), ('Eb6', 1), ('D6', 1)],
                 [('C6', 1), ('A5', 1), ('F5', 2)],
                 [('D6', 1.5), ('C6', .5), ('Bb5', 2)],
                 [('Bb5', 3), (None, 1)])
    check(s, mel)
    s.melody(mel, music_box, 0.55, gate=1.5)
    s.melody([(n and n[:-1] + str(int(n[-1]) - 1), d) for n, d in mel], bell, 0.1, gate=1.4)
    for i, c in enumerate(chords):
        tones = chord_notes(c)
        b = i * 4
        s.add(b, pizz(nf(tones[0], 2), 1.2, s.sr), 0.45)
        s.add(b + 2, pizz(nf(tones[2] - 12, 2), 1.0, s.sr), 0.35)
        for k in range(4):                                                     # 살살 펼친 화음
            s.add(b + k + 0.5, marimba(nf(tones[k % 3], 4), 0.4, s.sr), 0.09)
        s.add(b, kick(s.sr), 0.35)
        s.add(b + 2, brush(s.sr, 0.6, 0.25), 0.45)
        s.add(b, pad([nf(x, 3) for x in tones] + [nf(tones[0], 4), nf(tones[1], 4)], 4 * s.beat + 0.4, s.sr), 0.3)
    return s.render(0.4, 2.4)


# ================================================================ 7 남자의 작업실
def song_w7():
    s = Song(124, 4, 16)
    chords = ['C', 'Am', 'F', 'G', 'C', 'Am', 'D', 'G', 'C', 'E', 'Am', 'F', 'C', 'G', 'C', 'C']
    mel = phrase([('E5', .5), ('G5', .5), ('C6', 1), ('B5', .5), ('C6', .5), ('G5', 1)],
                 [('A5', .5), ('G5', .5), ('E5', 1), ('C5', 1), ('E5', 1)],
                 [('F5', .5), ('A5', .5), ('C6', 1), ('A5', .5), ('F5', .5), ('C5', 1)],
                 [('D5', 1), ('B4', 1), ('G4', 2)],
                 [('G5', .5), ('F#5', .5), ('G5', 1), ('E5', .5), ('D#5', .5), ('E5', 1)],
                 [('C5', 1), ('E5', 1), ('A5', 1), ('G5', 1)],
                 [('F#5', 1), ('A5', 1), ('D6', 1), ('C6', 1)],
                 [('B5', 2), ('G5', 1), (None, 1)],
                 [('C6', .5), ('B5', .5), ('C6', 1), ('G5', 1), ('E5', 1)],
                 [('G#5', 1), ('B5', 1), ('E6', 1), ('D6', 1)],
                 [('C6', 1), ('A5', 1), ('E5', 1), ('A5', 1)],
                 [('F5', .5), ('G5', .5), ('A5', 1), ('C6', 1), ('A5', 1)],
                 [('G5', 1), ('E5', .5), ('G5', .5), ('C6', 1), ('E6', 1)],
                 [('D6', 1), ('B5', 1), ('G5', 1), ('F5', 1)],
                 [('E5', 1), ('G5', 1), ('C6', 1), ('G5', 1)],
                 [('C6', 3), (None, 1)])
    check(s, mel)
    s.melody(mel, music_box, 0.5, gate=0.9)
    s.melody(mel, marimba, 0.25, gate=0.8)
    for i, c in enumerate(chords):
        tones = chord_notes(c)
        b = i * 4
        for k, tone in enumerate((tones[0], tones[2], tones[1], tones[2])):    # 똑 똑 스타카토 베이스
            s.add(b + k, pizz(nf(tone, 2 if k == 0 else 3), 0.2, s.sr), 0.45)
        for k in range(8):                                                     # 똑딱 시계
            s.add(b + k * 0.5, shaker(s.sr, 1.0 if k % 2 == 0 else 0.6), 0.3)
        s.add(b, kick(s.sr), 0.45)
        s.add(b + 2, kick(s.sr), 0.35)
        for k in (1, 3):
            s.add(b + k, brush(s.sr, 0.7, 0.12), 0.55)
        s.add(b, pad([nf(x, 3) for x in tones], 4 * s.beat + 0.2, s.sr), 0.12)
    return s.render(0.22, 1.2)


SONGS = {1: song_w1, 2: song_w2, 3: song_w3, 4: song_w4, 5: song_w5, 6: song_w6, 7: song_w7}


def main():
    want = [int(a) for a in sys.argv[1:]] or list(SONGS)
    for w in want:
        g.reseed(f'battle_w{w}')
        g.save(SONGS[w](), g.BGM_RATE, 'bgm', f'battle_w{w}.wav', peak=0.62)


if __name__ == '__main__':
    main()
