"""개발자 명령 (dev_console 이 한 줄씩 넘긴다). pico2d 없이 돌아가는 부분이라 따로 테스트한다.

run(line) → 보여 줄 줄 목록. 화면을 다시 불러야 하는 명령(theme·night)은 reload_title 을 불러 달라고 알린다.
"""
import painter
import save_data
import settings
import stages

HELP = (
    'ink <색|all> <양>   잉크 더하기 (빼려면 음수)',
    'unlock [on|off]   에피 스테이지 모두 열기',
    'clear <에피|스테이지|all>   거기까지 깬 것으로',
    'reset   깬 기록 지우기',
    'heal   유닛 체력 가득',
    'win   지금 전투 승리',
    'theme [이름]   타이틀 그림체',
    'night <on|off|auto>   타이틀 밤 고정',
    'save   지금 세이브 저장',
    'ending   엔딩 보기',
)

# 화면 쪽에서 채워 준다 (dev_console): 타이틀 다시 불러오기, 지금 전투 이기기
hooks = {'reload_title': lambda: None, 'win': lambda: '전투 중 아님', 'ending': lambda: '엔딩 없음'}


def run(line):
    words = line.split()
    if not words:
        return []
    name, args = words[0].lower(), words[1:]
    cmd = COMMANDS.get(name)
    if cmd is None:
        return [f'모르는 명령 | {name}', 'help 로 목록 보기']
    try:
        return cmd(*args)
    except TypeError:
        return ['인자 틀림', *[h for h in HELP if h.startswith(name)]]


def needs_save(fn):
    def wrap(*args):
        if save_data.current is None:
            return ['세이브 없음 | 슬롯을 먼저 고르기']
        out = fn(save_data.current, *args)
        save_data.save_current()
        return out
    return wrap


def cmd_help():
    return list(HELP)


@needs_save
def cmd_ink(data, color, amount='9999'):
    try:
        n = int(amount)
    except ValueError:
        return [f'양이 숫자 아님 | {amount}']
    colors = painter.COLORS if color == 'all' else (color,)
    if any(c not in painter.COLORS for c in colors):
        return [f'없는 색 | {color}', '색 | ' + ' '.join(painter.COLORS)]
    for c in colors:
        data['ink'][c] = max(0, data['ink'].get(c, 0) + n)
    return [f'잉크 {n:+} | {color}', '지금 | ' + ' '.join(f'{c} {data["ink"][c]}' for c in painter.COLORS)]


@needs_save
def cmd_unlock(data, mode=None):
    value = (not data.get('unlock_all')) if mode is None else mode == 'on'
    data['unlock_all'] = value
    return [f'모두 열기 | {"켬" if value else "끔"}']


def _all_ids():
    return [sid for w in stages.worlds() for sid in stages.stage_ids(w['id']) if stages.stage(sid)]


@needs_save
def cmd_clear(data, target):
    ids = _all_ids()
    if target == 'all':
        last = ids[-1]
    elif target.isdigit():
        last = f'{target}-{stages.STAGES_PER_WORLD}'
    else:
        last = target
    if last not in ids:
        return [f'없는 스테이지 | {target}']
    done = stages.cleared(data)
    for sid in ids[:ids.index(last) + 1]:
        if sid not in done:
            done.append(sid)   # 첫 클리어 보너스 잉크는 주지 않는다
    return [f'깬 것으로 | ~{last}', f'지금 에피 | {stages.current_world(data)}']


@needs_save
def cmd_reset(data):
    stages.cleared(data).clear()
    return ['깬 기록 지움']


@needs_save
def cmd_heal(data):
    data['party_hp'] = [1.0] * len(data['party_hp'])
    return ['유닛 체력 가득']


def cmd_win():
    return [hooks['win']()]


def cmd_theme(name=None):
    if name is None:
        return [f'지금 | {settings.get("title_theme")} ({settings.title_theme()})', '목록 | ' + ' '.join(settings.THEMES)]
    if name not in settings.THEMES:
        return [f'없는 그림체 | {name}', '목록 | ' + ' '.join(settings.THEMES)]
    settings.set('title_theme', name)
    settings.save()
    hooks['reload_title']()
    return [f'타이틀 그림체 | {name}']


def cmd_night(mode):
    value = {'on': True, 'off': False, 'auto': None}.get(mode, 'bad')
    if value == 'bad':
        return ['night on | off | auto']
    settings.force_night(value)
    hooks['reload_title']()
    out = [f'타이틀 | {settings.title_theme()}']
    if settings.get('title_theme') != 'restore':
        out.append('되찾은 색(restore) 그림체에서만 바뀜')
    return out


def cmd_ending():
    return [hooks['ending']()]


def cmd_save():
    return ['저장함'] if save_data.save_current() else ['세이브 없음']


COMMANDS = {'help': cmd_help, 'ink': cmd_ink, 'unlock': cmd_unlock, 'clear': cmd_clear, 'reset': cmd_reset,
            'heal': cmd_heal, 'win': cmd_win, 'theme': cmd_theme, 'night': cmd_night, 'save': cmd_save,
            'ending': cmd_ending}
