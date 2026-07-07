# pixelforge-ue5-bridge

[PixelForge MCP](https://github.com/mindsurf0176-ui/pixelforge-mcp)가 만든 도트 스프라이트 세트를
**UE5 에디터 Python(unreal 모듈)** 으로 자동 임포트하는 브리지.

Godot 파이프라인용으로 만들었던 PixelForge 산출물(프레임 PNG + 스프라이트시트 + 타이밍 JSON + .gpl 팔레트)을
UE5 콘텐츠로 옮기는 반복 작업을 스크립트 한 번으로 끝낸다.

## 하는 일

1. **일괄 임포트** — 세트 폴더를 스캔해 애니메이션별 프레임·시트 PNG를 `/Game/...` 텍스처로 임포트
2. **도트 그래픽 텍스처 설정 자동 적용** — Nearest 필터, 밉맵 제거, UserInterface2D(RGBA) 압축, Pixels2D LOD 그룹. 임포트 후 손으로 일일이 고치던 바로 그 설정
3. **네이밍 컨벤션 적용·감사** — `T_Sodeungsa_CombatIdle_00` 식 규칙 생성, 프로젝트 전체 접두어 검사와 선택적 자동 리네임 (`audit_project.py`)

## 구조 — unreal 의존을 격리한 2계층

```
bridge/        순수 로직 (unreal 의존 없음, pytest로 검증)
  manifest.py    spritesheet.json 파싱·검증
  naming.py      UE 네이밍 규칙 생성·검사
  plan.py        임포트 플랜(무엇을 어디로 어떤 설정으로)
  palette.py     .gpl 잠긴 팔레트 파서 (sRGB→Linear 변환 포함)
ue_scripts/    에디터 실행 계층 (unreal API 호출은 여기만)
  import_pixelforge.py   플랜 실행: 임포트 + 설정 적용 + 리포트
  audit_project.py       네이밍·텍스처 설정 감사 / 자동 리네임
examples/      실제 게임(베스퍼 회랑) 소등사 세트의 매니페스트·팔레트
tests/         pytest — 에디터 없이 로직 전체 검증
```

핵심 설계: **결정(플랜)과 실행(unreal 호출)을 분리**했다. 무엇을 어디로 가져갈지는 전부
순수 파이썬에서 결정되고 테스트되며, 에디터 스크립트는 그 플랜을 API 호출로 옮기기만 한다.

## 사용법

UE 5.3+ 에디터에서 `Edit > Plugins > Python Editor Script Plugin` 활성화 후, Python 콘솔에:

```python
import sys; sys.path.append("/path/to/pixelforge-ue5-bridge")

# PixelForge 세트 임포트
from ue_scripts import import_pixelforge
import_pixelforge.run("/path/to/sodeungsa_set", dest_root="/Game/PixelForge")

# 프로젝트 네이밍·텍스처 설정 감사
from ue_scripts import audit_project
audit_project.run("/Game")                 # 리포트만
audit_project.run("/Game", fix_names=True) # 접두어 자동 교정
```

## 테스트

```bash
python -m pytest   # bridge/ 로직 전체 — UE 설치 불필요
```

## 상태와 로드맵

- bridge/ 로직은 실데이터(소등사 세트 매니페스트·40색 팔레트) 기반 pytest로 검증
- ue_scripts/는 UE5 공식 Python API 기준으로 작성, 에디터 실행 검증 진행 중
- 다음: Paper2D Sprite/Flipbook 자동 생성, .gpl → UE 컬러 에셋 변환, 임포트 커밋 훅

## 라이선스

MIT
