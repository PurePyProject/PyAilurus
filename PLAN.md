# PyAilurus 계획서

pandas를 C/Cython 확장 없이 순수 파이썬으로 옮긴다. 사용자는 `import pandas as pd`를 `import ailurus as pd`로만 바꾸면 된다.

| 항목 | 내용 |
|---|---|
| PyPI 패키지명 / 임포트명 | `pyailurus` / `ailurus` |
| 저장소 | https://github.com/PurePyProject/PyAilurus |
| 기준 원본 | pandas 3.1.2 (`v3.1.2`, 커밋 `c00460c6f860`) |
| 파이썬 | 3.15 기준으로 제작, 3.13 이상 지원 |
| 런타임 의존성 | **PyNumerus** (NumPy 대체), `python-dateutil`, `tzdata`(Windows, Emscripten만) |
| 라이선스 | BSD-3-Clause (pandas와 동일), 하위 구성 요소는 [라이선스](#8-라이선스) 참고 |
| 저작권 표기 | pandas 원고지 유지 + HY Project (PPP division) |
| 현재 상태 | 0단계. 패키지 뼈대만 있고 데이터 기능은 아직 없음 |

작성일: 2026-12-23

## 1. 원칙

1. **NumPy 대신 PyNumerus.** 코드에서는 `import numerus as np`를 쓴다. NumPy는 필수 의존성도 선택 의존성도 아니며, 개발 환경에서 결과를 비교할 때만 설치한다.
2. **의존성도 전부 순수 파이썬.** 필수 의존성에 컴파일이 필요한 패키지를 넣지 않는다. `python-dateutil`과 `tzdata`는 모두 순수 파이썬이다.
3. **원본을 옮긴다.** pandas의 파이썬 코드는 최소 수정으로 가져오고, Cython/C 코드는 같은 이름의 파이썬 모듈로 포팅한다. 정답은 pandas 3.1.2의 실제 결과다.
4. **정확성이 속도보다 먼저다.** 느린 것은 허용하지만 다른 답은 버그로 본다.
5. **NumPy 쪽 문제는 PyNumerus에서 고친다.** PyAilurus에 우회 코드를 쌓지 않는다.

## 2. "완전 호환"의 범위

### 목표

- `Series`, `DataFrame`, `Index`와 모든 공개 함수의 이름, 시그니처, 기본값, 결과 dtype
- pandas 3의 Copy-on-Write 동작과 기본 문자열 dtype(`str`)
- 결측값 처리, 정렬, 인덱스 정렬(alignment), 예외와 경고
- `repr`, CSV, JSON, HTML 출력
- 확장 배열(`ExtensionArray`)과 접근자 등록 API

### 선택 의존성

pandas는 선택 패키지가 없으면 그 기능에서만 `ImportError`를 낸다. PyAilurus도 똑같이 한다. 순수 파이썬 패키지로 되는 기능은 ARMv6에서도 쓸 수 있다.

| 기능 | 필요한 패키지 | PyAilurus에서 |
|---|---|---|
| CSV, 고정폭, JSON, pickle, SAS, Stata | 없음 | 지원 |
| SQL (SQLite) | 없음 (`sqlite3`) | 지원 |
| XML | 없음 (`parser="etree"`) | 지원. `lxml` 파서는 `lxml`이 있을 때만 |
| Excel `.xlsx`, `.xls` | `openpyxl`, `xlsxwriter`, `xlrd` (순수 파이썬) | 지원 |
| HTML 읽기 | `beautifulsoup4`, `html5lib` (순수 파이썬) | 지원 |
| `Styler`, `to_markdown` | `jinja2`, `tabulate` | 지원 |
| Parquet, Feather, ORC, Arrow dtype | `pyarrow` (C++) | 제외 |
| HDF5 | `tables` (C) | 제외 |
| 그래프 | `matplotlib` (C++, NumPy C API 사용) | 1.0에서는 제외. 이후 순수 파이썬판인 PyDiagramma로 지원([11절](#11-후속-프로젝트)) |
| Numba, Bottleneck, numexpr 가속 | C, LLVM | 제외. 옵션은 남기고 항상 파이썬 경로 사용 |

pandas 3은 `pyarrow`가 없으면 파이썬 객체 저장소로 `str` dtype을 만든다. PyAilurus는 항상 이 경로를 쓴다.

실제 pandas 객체를 요구하는 라이브러리(예: scikit-learn, statsmodels)와의 직접 연동은 범위 밖이다.

## 3. 원본 규모

`v3.1.2` 소스를 직접 센 값이다. 주석과 빈 줄을 포함한다.

| 구분 | 줄 | 처리 |
|---|---:|---|
| 파이썬 코드 (테스트 제외) | 약 274,000 | 최소 수정 이식 |
| `_libs` (Cython, C, C++ 헤더) | 약 71,000 | 파이썬으로 포팅 (핵심 작업) |
| 테스트 | 약 437,000 (테스트 함수 21,775개) | 이식해서 검증에 사용 |

pandas는 대부분이 이미 파이썬이다. 새로 쓸 부분은 `pandas/_libs`에 모여 있다.

| 원본 (`pandas/_libs/`) | 줄 | 역할 | 파이썬 구현 방향 |
|---|---:|---|---|
| `tslibs/*.pyx` | 30,320 | `Timestamp`, `Timedelta`, `Period`, 오프셋, 시간대 | `datetime` 서브클래스와 정수 연산으로 포팅 |
| `parsers.pyx`, `src/parser/` | 4,539 + C | CSV C 파서 | 토크나이저를 파이썬 상태 기계로 포팅. 간단한 입력은 표준 `csv` 모듈로 빠르게 처리 |
| `src/vendored/ujson/` | 5,635 | JSON | 표준 `json` 위에 pandas 옵션(`orient`, `double_precision` 등) 구현 |
| `lib.pyx` | 3,650 | 타입 추론, 객체 배열 처리 | 직접 포팅 |
| `hashtable*` | 2,936 | `factorize`, `unique`, 인덱스 조회 | khash 대신 `dict`. NaN과 `-0.0` 처리를 원본에 맞춤 |
| `window/*.pyx` | 2,654 | 이동 통계 | 직접 포팅 (Kahan 보정 포함) |
| `groupby.pyx` | 2,446 | 그룹 집계 | 직접 포팅 |
| `algos.pyx` | 2,041 | 순위, 채우기, `take` | 직접 포팅. dtype별 템플릿은 함수 하나로 합침 |
| `index.pyx`, `join.pyx`, `internals.pyx` | 3,437 | 인덱스 엔진, 조인, 블록 관리 | 직접 포팅 |
| `sas.pyx`, `sparse.pyx`, `interval.pyx`, 기타 | | 부가 기능 | 해당 단계에서 포팅 |

Cython의 `ctypedef fused`와 `.pxi.in` 템플릿은 자료형마다 C 코드를 찍어내려는 장치다. 파이썬에서는 필요 없어 줄 수가 크게 줄어든다.

## 4. 설계

### 4.1 패키지 구조

원본의 모듈 경로를 그대로 따라간다.

```
src/ailurus/
├── __init__.py       공개 네임스페이스
├── _libs/            Cython/C 부분의 포팅. 원본과 같은 모듈 이름
│   ├── lib.py  algos.py  hashtable.py  index.py  groupby.py  join.py ...
│   ├── parsers.py    CSV 토크나이저
│   ├── json.py       ujson 대체
│   └── tslibs/       timestamps.py  timedeltas.py  period.py  offsets.py ...
├── core/  io/  api/  arrays/  tseries/  plotting/
└── _testing/  testing.py  errors/  util/
```

`_libs`의 각 모듈이 원본 `.pyi`에 적힌 이름과 시그니처를 그대로 내보낸다. 그래서 `core/`와 `io/`는 거의 고치지 않고 가져올 수 있다. 원본 `.pyi` 파일은 `_libs`가 빠짐없이 구현됐는지 검사하는 기준으로도 쓴다.

### 4.2 이식 방법

파이썬 코드 27만 줄을 손으로 고치면 실수가 생기고 다음 버전을 따라가기도 어렵다. 변환 스크립트를 만들어 다음을 처리한다.

1. `import numpy as np` → `import numerus as np`, `pandas.` 임포트 → `ailurus.`
2. 저작권 머리말 추가
3. 자동으로 안 되는 수정은 패치 파일로 관리

새 pandas 버전이 나오면 스크립트를 다시 돌리고 패치만 검토한다.

### 4.3 시간 자료형

- `Timestamp`는 `datetime.datetime`, `Timedelta`는 `datetime.timedelta`의 서브클래스로 만든다. 원본도 같은 상속 구조다.
- 나노초는 별도 속성에 두고, 내부 값은 파이썬 정수로 계산한다. 64비트 범위를 넘으면 원본처럼 `OutOfBoundsDatetime`을 낸다.
- 시간대는 표준 `zoneinfo`를 쓴다. 시스템에 시간대 데이터가 없는 Windows에서는 `tzdata` 패키지를 쓴다.
- `import ailurus` 시점부터 `NaT`와 `Timestamp`가 필요하므로 `tslibs`의 기본 부분을 1단계에 둔다.

### 4.4 pickle 호환

pandas가 만든 pickle에는 `pandas.*`와 `numpy.*` 클래스 경로가 들어 있다. `ailurus.read_pickle`은 이 경로를 `ailurus.*`와 `numerus.*`로 바꿔 읽는다. 원본의 `compat/pickle_compat.py`에 이미 경로 변환표가 있으므로 이를 확장한다. 다른 pickle과 마찬가지로 신뢰할 수 없는 파일은 열면 안 된다.

### 4.5 파이썬 버전과 32비트

- `lazy import` 같은 3.15 전용 문법은 쓰지 않는다. 지연 임포트가 필요하면 3.13에서는 무시되고 3.15에서는 동작하는 `__lazy_modules__`를 쓴다.
- ARMv6에서는 `np.intp`가 `int32`다. 인덱서와 해시 테이블 결과는 `intp`, 정수 데이터의 기본형은 원본처럼 `int64`로 구분한다.

## 5. PyNumerus와의 관계

pandas 3.1.2의 파이썬 코드(테스트 제외)를 훑어 보면 `np.ndarray`, `np.nan`, `np.dtype`, `np.intp`, `np.asarray`, `np.array`, `np.int64`, `np.bool_` 순으로 많이 쓴다. `datetime64`와 `timedelta64`, 객체 배열, 고급 인덱싱, `errstate`도 필수다. `np.linalg`와 `np.fft`는 쓰지 않고, `np.random`은 `sample` 등 일부에서만 쓴다.

| PyAilurus 단계 | 필요한 PyNumerus 단계 |
|---|---|
| 0단계 | 없음 |
| 1단계 | 1단계(배열 핵심) + `datetime64`, `timedelta64` |
| 2단계 이후 | 2단계(정렬, 탐색, 축소 연산, 서브클래싱) |
| 5단계 | 4단계(구조화 배열: `to_records` 등) |

PyNumerus가 준비되기 전에도 배열이 거의 필요 없는 `tslibs`의 스칼라 부분(`Timestamp`, `Timedelta`, 오프셋, 날짜 해석)과 변환 스크립트, JSON, CSV 토크나이저는 먼저 만들 수 있다.

개발할 때는 두 저장소를 같은 폴더에 나란히 둔다. `pyproject.toml`의 `[tool.uv.sources]`가 `../PyNumerus`를 가리킨다. 배포판은 PyPI의 `pynumerus`를 쓰므로 **PyNumerus를 PyPI에 먼저 올려야 PyAilurus를 설치할 수 있다.**

## 6. 검증

1. **원본 테스트 이식.** 변환 스크립트로 pandas 테스트를 옮겨 실행한다. 실패는 `xfail` 목록 파일로 관리한다. 테스트가 21,775개라 CI에서는 폴더별로 나눠 병렬로 돌린다.
2. **실제 pandas와 비교.** 개발 환경에만 pandas 3.1.2와 NumPy를 설치하고, 같은 입력에 대한 값, dtype, 인덱스, 출력 문자열을 비교한다.
3. **정답 파일.** pandas를 설치할 수 없는 ARMv6에서는 저장해 둔 결과와 비교한다.
4. **API 목록 검사.** 공개 이름, 시그니처, `_libs`의 `.pyi`를 원본과 자동으로 비교한다.
5. **CI 환경.** 파이썬 3.13, 3.14, 3.15 × Linux, Windows, macOS. ARMv6는 `arm32v6/python` 이미지를 QEMU로 돌린다.
6. **순수성 검사.** 깨끗한 환경에 설치했을 때 NumPy와 컴파일된 파일이 하나도 들어오지 않는지 확인한다.

호환률은 "통과한 원본 테스트 / 대상 원본 테스트(제외 기능 테스트 제외)"로 계산해 릴리스마다 공개한다.

## 7. 단계

### 0단계: 기반
- [x] 저장소, 라이선스, 패키지 뼈대, 계획서
- [ ] 변환 스크립트, 패치 관리, CI, pandas 비교 도구
- **완료 조건:** 스크립트가 원본에서 소스 트리를 다시 만들어 내고, 남은 `_libs` 목록이 자동으로 나온다.

### 1단계: 자료구조 (0.1)
- [ ] `tslibs` 기본: `NaT`, `Timestamp`, `Timedelta`, 단위 변환, 시간대
- [ ] `_libs`: `lib`, `missing`, `hashtable`, `algos`, `internals`, `index`, `properties`, `ops`
- [ ] `Series`, `DataFrame`, `Index` 생성, 선택, 대입, 출력, 산술
- **완료 조건:** `import ailurus as pd`가 되고 `tests/series`, `tests/frame`, `tests/indexing`의 핵심 항목이 통과한다.

### 2단계: 데이터 처리 (0.2)
- [ ] `groupby`, `merge`/`join`, `concat`, `pivot`, `melt`, `MultiIndex`
- [ ] 문자열 메서드, `Categorical`, 결측 가능 dtype(`Int64`, `boolean` 등)
- [ ] CSV 읽기와 쓰기
- **완료 조건:** `tests/groupby`, `tests/reshape`, `tests/strings`, `tests/io/parser`의 대상 항목이 통과한다. 이때부터 일상적인 표 처리에 쓸 수 있다.

### 3단계: 시계열 (0.3)
- [ ] `Period`, 모든 오프셋, `date_range`, `resample`, 시간대 변환
- [ ] `rolling`, `expanding`, `ewm`
- **완료 조건:** `tests/tslibs`, `tests/tseries`, `tests/scalar`, `tests/resample`, `tests/window`가 통과한다.

### 4단계: 입출력 (0.4)
- [ ] JSON, Excel, SQL, HTML, XML, pickle, SAS, Stata, 클립보드
- [ ] `Styler`, `to_markdown`, `to_latex`
- **완료 조건:** 제외 기능을 뺀 `tests/io`가 통과하고, 실제 pandas와 파일을 서로 읽는다.

### 5단계: 나머지 (0.5)
- [ ] `Interval`, `Sparse`, `eval`/`query`(파이썬 엔진), `to_records`, 데이터프레임 교환 프로토콜
- [ ] 확장 배열 API, 그래프 백엔드 등록 구조(실제 그래프는 PyDiagramma에서)
- **완료 조건:** `tests/extension`, `tests/arrays`, `tests/computation`의 대상 항목이 통과한다.

### 6단계: 1.0
- [ ] 벤치마크 기반 최적화, ARMv6 메모리와 임포트 시간 점검
- [ ] 남은 `xfail` 정리, 사용자 문서, 차이점 목록
- **완료 조건:** 대상 원본 테스트의 `xfail`이 비어 있거나, 남은 항목마다 불가능한 이유가 문서에 있다. PyNumerus 1.0에 의존한다.

## 8. 라이선스

pandas의 BSD-3-Clause를 따른다. 원본 저작권 고지는 그대로 두고 `HY Project (PPP division)`를 함께 적는다. 옮긴 파일에는 다음 머리말을 넣는다.

```python
# Ported from pandas/_libs/algos.pyx (pandas v3.1.2)
# Copyright (c) 2008-2011, AQR Capital Management, LLC, Lambda Foundry, Inc. and PyData Development Team
# Copyright (c) 2011-2026, Open source contributors.
# Copyright (c) 2026, HY Project (PPP division).
# SPDX-License-Identifier: BSD-3-Clause
```

pandas는 다른 프로젝트의 코드도 포함한다. 해당 코드를 옮기는 커밋에서 원본의 라이선스 파일을 `LICENSES/`에 추가하고 `pyproject.toml`의 SPDX 표기를 갱신한다.

| 출처 | 라이선스 | 쓰이는 곳 |
|---|---|---|
| NumPy | BSD-3-Clause | datetime 변환 |
| python-dateutil | Apache-2.0 / BSD-3-Clause | 날짜 해석 |
| CPython | PSF-2.0 | `strptime` 등 |
| Bottleneck | BSD-2-Clause | `nanops` |
| UltraJSON | BSD-3-Clause, TCL | JSON. 코드를 옮길 때만 해당 |
| klib (khash) | MIT | 해시 테이블. 코드를 옮길 때만 해당 |
| haven, SAS7BDAT | MIT | Stata, SAS |
| StatsBase.jl | MIT | 순위, 통계 |
| packaging | Apache-2.0 | 버전 비교 |
| Pyperclip | BSD-3-Clause | 클립보드 |

이 표는 원본 `LICENSES/` 폴더를 기준으로 한 초안이다. 파일을 옮길 때마다 실제 출처를 다시 확인한다. PyAilurus는 pandas 프로젝트의 공식 배포물이 아니며, README에 이를 밝힌다.

## 9. 버전과 원본 추적

- 1.0 전까지는 `0.x`로 배포하고, 대상 pandas 버전은 `ailurus.__pandas_version__`으로 알린다.
- 기준은 `v3.1.2`로 고정한다. 새 버전은 단계가 끝났을 때 한꺼번에 올린다.
- PyNumerus는 최소 버전을 지정한다. 두 프로젝트의 호환 조합은 README에 적는다.

## 10. 위험과 결정할 일

| 항목 | 내용 | 대응 |
|---|---|---|
| PyNumerus 의존 | 배열 핵심이 끝나야 1단계를 마칠 수 있다. | 5절의 순서대로 배열이 필요 없는 부분부터 진행한다. |
| 임포트명 충돌 | PyNumerus의 임포트명 `numerus`를 쓰는 다른 패키지가 PyPI에 있다. 함께 설치되면 PyAilurus도 깨진다. | PyNumerus 계획서 10절 참고 |
| 속도 | 파이썬 배열 위의 파이썬 코드라 느려지는 정도가 곱해진다. | 해시 테이블, `take`, `groupby`를 먼저 최적화한다. |
| 메모리 | ARMv6 Raspberry Pi는 RAM이 작다. | `read_csv`의 `chunksize`를 2단계에서 함께 지원하고 임포트 크기를 잰다. |
| Arrow | pandas가 Arrow 의존을 넓히는 추세라면 제외 범위가 커진다. | 버전을 올릴 때마다 `pyarrow` 없는 경로가 남아 있는지 확인한다. |
| PyPI 이름 선점 | `pyailurus`는 2026-12-23 현재 비어 있지만 예약된 상태는 아니다. | PyNumerus 0.1 이후 되도록 일찍 배포한다. |

## 11. 후속 프로젝트

PyScientia(SciPy)와 PyDiagramma(Matplotlib)는 **PyNumerus와 PyAilurus가 모두 완성(1.0)된 뒤에 시작한다.** 둘 다 PyNumerus에 의존하고 PyAilurus를 지원한다. 이름과 확인할 일은 [PyNumerus 계획서 11절](https://github.com/PurePyProject/PyNumerus/blob/main/PLAN.md#11-후속-프로젝트)에 정리한다.

PyAilurus 쪽에서 준비할 것은 두 가지다.

- `DataFrame.plot`은 원본의 백엔드 구조를 유지해, 나중에 `diagramma`를 기본 백엔드로 연결할 수 있게 한다.
- `interpolate`의 일부 방식처럼 SciPy를 쓰는 기능은 PyScientia가 나올 때까지 원본과 똑같이 `ImportError`를 낸다.
