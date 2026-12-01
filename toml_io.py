"""data/*.toml 읽기·쓰기. 읽기는 표준 tomllib, 쓰기는 게임 데이터에 필요한 만큼만 (문자열·수·참거짓·목록·표).

TOML 에는 빈 값(null)이 없어서 None 인 키는 적지 않는다 (읽는 쪽은 .get 으로 없으면 None).
"""
import json
import tomllib


def load(path):
    with open(path, 'rb') as f:
        return tomllib.load(f)


def value(v):
    """한 줄로 쓴 TOML 값 (표는 { a = 1, b = 2 } 인라인 표)."""
    if isinstance(v, bool):
        return 'true' if v else 'false'
    if isinstance(v, (int, float)):
        return repr(v)
    if isinstance(v, str):
        return json.dumps(v, ensure_ascii=False)
    if isinstance(v, (list, tuple)):
        return '[' + ', '.join(value(x) for x in v) + ']'
    if isinstance(v, dict):
        items = [f'{key(k)} = {value(x)}' for k, x in v.items() if x is not None]
        return '{ ' + ', '.join(items) + ' }' if items else '{}'
    raise TypeError(f'TOML 로 못 쓰는 값: {v!r}')


def key(k):
    k = str(k)
    if k and all(c.isascii() and (c.isalnum() or c in '-_') for c in k):
        return k
    return json.dumps(k, ensure_ascii=False)


def pairs(d):
    return ''.join(f'{key(k)} = {value(v)}\n' for k, v in d.items() if v is not None)


def tables(d):
    """{이름: {..}} 를 [이름] 표 여러 개로 (몬스터처럼 항목마다 한 덩어리)."""
    return '\n'.join(f'[{key(k)}]\n' + pairs(v) for k, v in d.items())


def save(path, text):
    tomllib.loads(text)   # 깨진 TOML 은 쓰지 않는다
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)
