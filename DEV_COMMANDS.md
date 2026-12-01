# 개발자 명령어

게임 중 어느 화면에서든 **`` ` ``** 키(숫자 1 왼쪽)로 콘솔을 열고 닫는다.

- 콘솔이 열린 동안 키·마우스 입력은 게임에 가지 않는다
- **Enter** 실행 | **Esc** 또는 **`** 닫기 | **↑ ↓** 지난 명령
- 한/영 상태와 상관없이 영문으로 적힌다
- 세이브를 바꾸는 명령은 바로 저장된다
- 명령에서 오류가 나도 게임은 꺼지지 않고 콘솔에 찍힌다

## 세이브 (슬롯을 고른 뒤에만)

| 명령 | 하는 일 | 예 |
|---|---|---|
| `ink <색\|all> <양>` | 잉크 더하기. 음수면 빼기 (0 아래로는 안 내려감). 양을 빼면 9999 | `ink red 500`, `ink all 9999`, `ink blue -100` |
| `unlock [on\|off]` | 에피와 스테이지 모두 열기. 인자 없으면 켬↔끔 | `unlock`, `unlock off` |
| `clear <에피\|스테이지\|all>` | 거기까지 깬 것으로. 첫 클리어 보너스 잉크는 없음 | `clear 3`, `clear 2-5`, `clear all` |
| `reset` | 깬 기록 모두 지우기 | `reset` |
| `heal` | 유닛 체력 가득 | `heal` |
| `save` | 지금 세이브 저장 | `save` |

잉크 색: `black` `red` `green` `blue` `yellow` `cyan` `magenta` `white`

## 전투

| 명령 | 하는 일 |
|---|---|
| `win` | 지금 전투 바로 승리 (적 체력 0 → 평소 승리 처리, 깬 기록과 보상 포함) |

## 타이틀

| 명령 | 하는 일 | 예 |
|---|---|---|
| `theme` | 지금 그림체와 목록 보기 | `theme` |
| `theme <이름>` | 타이틀 그림체 바꾸기 (설정에 저장, 타이틀 바로 다시 그림) | `theme restore` |
| `night <on\|off\|auto>` | 되찾은 색(`restore`) 타이틀을 밤 고정 / 낮 고정 / 시각대로 (게임을 끄면 시각대로 돌아감) | `night on` |

그림체: `doodle` 낙서체 | `dreamy` 몽환 | `sketchbook` 스케치북 | `ink` 잉크 | `pastel` 파스텔 | `restore` 되찾은 색 (19~6시 밤) | `restore_night` 되찾은 색 밤 고정

## 기타

| 명령 | 하는 일 |
|---|---|
| `ending` | 엔딩 컷씬 보기 (끝나면 타이틀로, 세이브가 있으면 엔딩 본 것으로 적힘) |
| `help` | 명령 목록 |

## 코드

- 콘솔 화면과 입력: [dev_console.py](dev_console.py)
- 명령 처리: [dev_commands.py](dev_commands.py) (`COMMANDS`에 함수를 더하면 새 명령, `HELP`에 한 줄 설명)
- 배포할 때는 `dev_console.ENABLED = False` 로 끈다
- `main.py` 에서 화면 모듈보다 먼저 `dev_console.install()` 을 불러야 한다
