# CivicWatch

한국어 | [English](README.en.md) | [변경 기록 / Changelog](CHANGELOG.md)

CivicWatch는 공공데이터와 API의 응답, 내용, 구조 변경을 감시합니다. JSON 필드 삭제·자료형 변경, CSV 열 삭제, 호환 가능한 추가 항목을 구분해 검토 가능한 보고서를 만듭니다.

## 설치 및 사용

```bash
git clone https://github.com/Kwondh0321/civicwatch.git
cd civicwatch
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
python -m pip install .
cp examples/sources.yml sources.yml
civicwatch snapshot sources.yml --state-dir snapshots
civicwatch check sources.yml --state-dir snapshots --report report.json
```

종료 코드 1은 변경 또는 기준 스냅샷 누락, 2는 설정·수집 오류를 뜻합니다. 변경을 검토한 뒤 새 기준으로 승인할 때만 `--update`를 사용하세요.

## 설정 예시

```yaml
sources:
  - id: city-statistics
    url: https://data.example.org/statistics.json
    format: json
    license: CC-BY-4.0
    owner: Example Open Data Team
```

JSON, CSV, TSV, 텍스트를 지원하며 다운로드는 20MiB로 제한합니다. `examples/watch.yml`에는 최소 권한의 예약 실행 예제가 있습니다.

상대 파일 경로는 레지스트리 파일을 기준으로 해석합니다. URL의 쿼리와 프래그먼트는 토큰이 스냅샷에 남지 않도록 저장 전에 제거합니다.

## 개발

```bash
python -m pip install -e .
python -m unittest discover -s tests -v
```

## 라이선스

MIT
