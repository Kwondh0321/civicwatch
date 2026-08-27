# 변경 기록 / Changelog

이 프로젝트는 [Keep a Changelog](https://keepachangelog.com/)의 구조와 [Semantic Versioning](https://semver.org/) 원칙을 따릅니다.

## [Unreleased]

### 한국어

- 네트워크 없이 재현할 수 있는 공공데이터 예제와 레지스트리 기준 상대 경로 해석을 추가했습니다.
- URL 스킴과 타임아웃을 검증하고, 자격 증명이 포함된 URL을 거부하며, 쿼리·프래그먼트를 스냅샷에서 제거합니다.
- 수집 오류는 종료 코드 2, 기준선 누락이나 변경은 종료 코드 1로 구분합니다.
- 설정·수집·출력 실패가 성공으로 보이지 않도록 오류 메시지를 정리했습니다.

### English

- Added an offline public-data fixture and registry-relative path resolution for reproducible first runs.
- Validates URL schemes and timeouts, rejects credential-bearing URLs, and strips queries and fragments from snapshots.
- Distinguishes collection errors with exit code 2 from changes or missing baselines with exit code 1.
- Makes configuration, collection, and output failures explicit instead of appearing successful.

### 검증 / Validation

- 5 regression tests, Ruff checks, clean wheel build and install, offline snapshot/check example, collection-failure scenario, and GitHub Actions.

[Unreleased]: https://github.com/Kwondh0321/civicwatch/compare/v0.1.0...HEAD
