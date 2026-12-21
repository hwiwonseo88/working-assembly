# 국회의원 근태관리 — 22대 국회

국회법이 정한 상임위원회·법안심사소위원회 회의 횟수, 법률안 처리, 본회의 표결, 출결과 세비를 국회 공개자료로 계산해 웹페이지로 보여 줍니다.
매일 아침 GitHub Actions가 열린국회정보 Open API에서 자료를 새로 받아 다시 계산합니다.

- 작성: 서휘원(hwiwonseo88@gmail.com)
- `pipeline/fetch.py` 자료 받기 · `pipeline/compute.py` 계산 · `pipeline/make_xlsx.py` 엑셀 · `pipeline/make_site.py` 웹페이지
- `data/seed` 직접 내려받아 넣는 자료(출결, 세비, 겸직·당직) · `data/raw` 매일 받는 자료
