"""효과음·배경음 틀기 (소리 파일은 tools/gen_sound.py 가 만든 sound/sfx, sound/bgm).

- sfx(name): 효과음 한 번. 설정의 효과음 크기를 따른다. 같은 소리를 아주 짧은 사이에 겹쳐 틀지 않는다
- bgm(name): 배경음을 바꾼다 (같은 곡이면 그대로). None 이면 천천히 끈다
- on_mode(mode): 화면이 바뀔 때 game_framework 가 부른다. 화면마다 정한 곡 (MODE_BGM)
- apply_volume(): 설정에서 배경음 크기를 바꾸면 바로 반영
소리를 낼 수 없는 컴퓨터(오디오 장치 없음)에서는 아무것도 하지 않는다.
"""
import os
import time

import pico2d.pico2d as _p

import settings

DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sound')
BGM_GAIN = 0.75          # 배경음은 효과음보다 한 걸음 뒤에
FADE_MS = 700
GAP = 0.04               # 같은 효과음을 이보다 짧은 사이에 또 틀지 않는다

# 화면(모드 모듈 이름) → 배경음. 없는 화면(설정·세이브 고르기·로딩)은 흐르던 곡을 그대로 둔다.
# 전투는 battle_mode.music() 이 스테이지에 따라 정한다
MODE_BGM = {
    'title_mode': 'title', 'cutscene_mode': 'title', 'ending_mode': 'title',
    'prepare_mode': 'prepare', 'world_mode': 'prepare', 'units_mode': 'prepare', 'draw_mode': 'prepare',
}

_wavs = {}
_music = {}
_last = {}
current = None


def _on():
    return _p.audio_on


def sfx(name, vol=1.0):
    if not _on():
        return
    now = time.time()
    if now - _last.get(name, 0) < GAP:
        return
    _last[name] = now
    try:
        if name not in _wavs:
            _wavs[name] = _p.load_wav(os.path.join(DIR, 'sfx', name + '.wav'))
        w = _wavs[name]
    except IOError:
        return
    w.set_volume(int(128 * settings.get('sfx_volume') * vol))
    w.play()


class Loop:
    """누르고 있는 동안 끊김 없이 도는 효과음 (그리기 사각). set(v) 로 크기를 매 프레임 바꾸고 stop() 으로 끈다."""

    def __init__(self, name):
        self.ch = -1
        if not _on():
            return
        from sdl2.sdlmixer import Mix_PlayChannel, Mix_Volume
        try:
            key = '~loop~' + name
            if key not in _wavs:
                _wavs[key] = _p.load_wav(os.path.join(DIR, 'sfx', name + '.wav'))
        except IOError:
            return
        self.ch = Mix_PlayChannel(-1, _wavs[key].wav, -1)
        if self.ch >= 0:
            Mix_Volume(self.ch, 0)

    def set(self, vol):
        if self.ch >= 0:
            from sdl2.sdlmixer import Mix_Volume
            Mix_Volume(self.ch, int(128 * settings.get('sfx_volume') * max(0.0, min(1.0, vol))))

    def stop(self):
        if self.ch >= 0:
            from sdl2.sdlmixer import Mix_HaltChannel, Mix_Volume
            Mix_HaltChannel(self.ch)
            Mix_Volume(self.ch, 128)   # 이 채널을 다음에 쓸 다른 효과음은 제 크기로
            self.ch = -1


def bgm(name):
    """배경음을 name 으로 (같으면 그대로, None 이면 끈다)."""
    global current
    if not _on() or name == current:
        return
    from sdl2.sdlmixer import Mix_FadeInMusic, Mix_FadeOutMusic, Mix_HaltMusic
    current = name
    if name is None:
        Mix_FadeOutMusic(FADE_MS)
        return
    try:
        if name not in _music:
            _music[name] = _p.load_music(os.path.join(DIR, 'bgm', name + '.wav'))
    except IOError:
        return
    Mix_HaltMusic()
    apply_volume()
    Mix_FadeInMusic(_music[name].music, -1, FADE_MS)


def stop_bgm():
    bgm(None)


def apply_volume():
    if _on():
        from sdl2.sdlmixer import Mix_VolumeMusic
        Mix_VolumeMusic(int(128 * settings.get('bgm_volume') * BGM_GAIN))


def on_mode(mode):
    """화면이 바뀌었다 (init / 위 화면이 닫혀 다시 보임): 그 화면의 곡으로."""
    name = mode.__name__.split('.')[-1]
    if hasattr(mode, 'music'):
        bgm(mode.music())
    elif name in MODE_BGM:
        bgm(MODE_BGM[name])
