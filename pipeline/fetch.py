"""열린국회정보 Open API에서 22대 국회 자료를 받아 data/raw 에 저장한다.

환경변수 ASSEMBLY_API_KEY 에 인증키가 있어야 한다.
"""
import os, sys, time, json, re
import requests
import pandas as pd

BASE = 'https://open.assembly.go.kr/portal/openapi/'
KEY = os.environ.get('ASSEMBLY_API_KEY', '').strip()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'data', 'raw')
SEED = os.path.join(ROOT, 'data', 'seed')
os.makedirs(RAW, exist_ok=True)
S = requests.Session()
S.headers['User-Agent'] = 'Mozilla/5.0 (assembly-watch research; GitHub Actions)'


class ApiError(Exception):
    pass


def call(ep, params, page, size):
    q = dict(KEY=KEY, Type='json', pIndex=page, pSize=size, **params)
    for attempt in range(5):
        try:
            r = S.get(BASE + ep, params=q, timeout=60)
            r.raise_for_status()
            j = r.json()
            break
        except Exception as e:  # 네트워크 오류는 잠시 쉬었다 다시
            if attempt == 4:
                raise ApiError(f'{ep} 호출 실패: {e}')
            time.sleep(3 * (attempt + 1))
    if ep in j:
        head = j[ep][0]['head']
        total = head[0]['list_total_count']
        code = head[1]['RESULT']['CODE']
        rows = j[ep][1]['row'] if len(j[ep]) > 1 else []
        return total, code, rows
    code = j.get('RESULT', {}).get('CODE', '?')
    msg = j.get('RESULT', {}).get('MESSAGE', '')
    if code == 'INFO-200':  # 해당 자료 없음
        return 0, code, []
    raise ApiError(f'{ep} {params} → {code} {msg}')


def fetch_all(ep, params, size=1000):
    total, code, rows = call(ep, params, 1, size)
    out = list(rows)
    page = 2
    while len(out) < total:
        _, _, rows = call(ep, params, page, size)
        if not rows:
            break
        out += rows
        page += 1
        time.sleep(0.3)
    print(f'  {ep} {params}: {len(out):,}/{total:,}')
    return out


# API 열 이름 → 내려받기 파일(엑셀)과 같은 한글 열 이름
BILL_COLS = {'BILL_ID': '의안ID', 'BILL_NO': '의안번호', 'AGE': '대', 'BILL_NAME': '의안명(한글)', 'PROPOSER': '제안자',
             'PROPOSER_KIND': '제안자구분', 'PROPOSE_DT': '제안일', 'CURR_COMMITTEE': '소관위', 'COMMITTEE_DT': '소관위회부일',
             'RST_PROPOSER': '대표발의자', 'RST_MONA_CD': '대표발의자코드', 'LAW_PROC_RESULT_CD': '법사위처리결과', 'LAW_PROC_DT': '법사위처리일',
             'LAW_PRESENT_DT': '법사위상정일', 'LAW_SUBMIT_DT': '법사위회부일', 'CMT_PROC_RESULT_CD': '소관위처리결과',
             'CMT_PROC_DT': '소관위처리일', 'CMT_PRESENT_DT': '소관위상정일', 'PROC_DT': '의결일',
             'PROC_RESULT_CD': '본회의심의결과', 'LINK_URL': '링크'}
B312_COLS = {'BILL_ID': '의안ID', 'BILL_NO': '의안번호', 'BILL_NAME': '의안명', 'CURR_COMMITTEE': '소관위', 'PROC_DT': '의결일',
             'COMMITTEE_RESULT': '소관위처리결과', 'COMMITTEE_PROC_DT': '소관위처리일', 'CMT_PRESENT_DT': '소관위상정일',
             'LAW_SUBMIT_DT': '법사위회부일', 'LAW_PRESENT_DT': '법사위상정일', 'LAW_PROC_DT': '법사위처리일',
             'LAW_PROC_RESULT_CD': '법사위처리결과', 'COMMITTEE_DT': '소관위회부일', 'LINK_URL': '링크'}
B304_COLS = {'BILL_ID': '의안ID', 'BILL_NO': '의안번호', 'BILL_NAME': '의안명', 'PROPOSER': '제안자', 'PROPOSE_DT': '제안일',
             'CURR_COMMITTEE': '소관위', 'COMMITTEE_DT': '소관위회부일', 'COMMITTEE_RESULT': '소관위처리결과',
             'COMMITTEE_PROC_DT': '소관위처리일', 'CMT_PRESENT_DT': '소관위상정일', 'LAW_SUBMIT_DT': '법사위회부일',
             'LAW_PRESENT_DT': '법사위상정일', 'LINK_URL': '링크'}
ALL_COLS = {'BILL_ID': '의안ID', 'BILL_NO': '의안번호', 'BILL_KND': '의안종류', 'BILL_NM': '의안명', 'PPSR_KND': '제안자구분',
            'PPSR_NM': '대표발의 의원명', 'PPSL_DT': '제안일자', 'RGS_RSLN_DT': '의결일자', 'RGS_CONF_RSLT': '의결결과',
            'PROC_STAGE_CD': '심사진행상태', 'LINK_URL': 'URL'}
MEET_COLS = {'CONF_ID': '회의ID', 'ERACO': '대수', 'SESS': '회기', 'DGR': '차수', 'CONF_DT': '회의일자', 'CONF_KND': '회의종류',
             'CMIT_NM': '위원회명', 'SB_CMIT_NM': '소위원회명', 'CONF_PLC': '회의장소', 'BG_PTM': '시작시간', 'ED_PTM': '종료시간',
             'CONF_PTM': '회의시간', 'HR_HRG_YN': '인사청문회여부', 'PBHRG_YN': '공청회여부', 'HRG_YN': '청문회여부',
             'SITG_YN': '연석회의여부', 'RMND_SPH_YN': '대통령위임연설여부', 'RDJM_SPH_YN': '대통령시정연설여부',
             'FRNGUS_SPH_YN': '외빈연설여부'}


def frame(rows, cols):
    df = pd.DataFrame(rows)
    keep = [c for c in cols if c in df.columns]
    return df[keep].rename(columns=cols)


def bills():
    print('법률안 (의안검색)')
    df = frame(fetch_all('TVBPMBILL11', {'AGE': '22'}), BILL_COLS)
    if len(df) < 10000:
        raise ApiError(f'법률안이 {len(df)}건밖에 오지 않음')
    df.to_csv(os.path.join(RAW, 'bills22.csv.gz'), index=False)
    print('본회의 부의안건')
    frame(fetch_all('nayjnliqaexiioauy', {'AGE': '22'}), B312_COLS).to_csv(os.path.join(RAW, 'b312.csv'), index=False)
    print('위원회안·대안')
    frame(fetch_all('nxtkyptyaolzcbfwl', {'AGE': '22'}), B304_COLS).to_csv(os.path.join(RAW, 'b304.csv'), index=False)
    print('징계안')
    frame(fetch_all('ALLBILLV2', {'ERACO': '제22대', 'BILL_KND': '의원징계'}), ALL_COLS).to_csv(os.path.join(RAW, 'jinggye.csv'), index=False)
    print('동의안(체포동의안)')
    a = frame(fetch_all('ALLBILLV2', {'ERACO': '제22대', 'BILL_KND': '동의안'}), ALL_COLS)
    if len(a):
        a = a[a['의안명'].str.contains('체포동의안', na=False)]
    a.to_csv(os.path.join(RAW, 'arrest.csv'), index=False)


def meetings():
    """회의ID는 'N0' + 일련번호로 늘어난다. 마지막 번호 다음부터 차례로 물어 새 회의록을 찾는다."""
    path = os.path.join(RAW, 'meetings.csv.gz')
    base = pd.read_csv(path if os.path.exists(path) else os.path.join(SEED, 'meetings.csv.gz'), dtype=str)
    known = set(base['회의ID'])
    nums = sorted(int(m.group(1)) for i in known if (m := re.match(r'N0*(\d+)$', str(i))))
    top = nums[-1]
    # 최근 번호 중 비어 있던 번호도 다시 확인(회의록이 늦게 올라오는 경우)
    recheck = [n for n in range(top - 300, top) if n not in set(nums)]
    new = []

    def probe(n):
        cid = f'N{n:06d}'
        try:
            _, _, rows = call('VCONFDETAIL', {'CONF_ID': cid}, 1, 5)
        except ApiError as e:
            print('  ', e)
            return None
        return rows[0] if rows else None

    for n in recheck:
        r = probe(n)
        if r:
            new.append(r)
        time.sleep(0.15)
    miss, n = 0, top + 1
    while miss < 120 and n < top + 3000:
        r = probe(n)
        if r:
            new.append(r)
            miss = 0
        else:
            miss += 1
        n += 1
        time.sleep(0.15)
    print(f'  새 회의록 {len(new)}건 (마지막 번호 {top} → 확인 {n - 1})')
    if new:
        add = frame(new, MEET_COLS).astype(str)
        base = pd.concat([base, add], ignore_index=True).drop_duplicates('회의ID', keep='last')
    base.to_csv(path, index=False)


def votes():
    """본회의 표결: 표결 의안 목록을 받고, 아직 받지 않은 의안만 의원별 표결을 받는다."""
    print('본회의 표결 의안')
    vb = pd.DataFrame(fetch_all('ncocpgfiaoituanbr', {'AGE': '22'}))
    vb.to_csv(os.path.join(RAW, 'vote_bills.csv'), index=False)
    path = os.path.join(RAW, 'votes.csv.gz')
    old = pd.read_csv(path, dtype=str) if os.path.exists(path) else pd.DataFrame(columns=['BILL_ID'])
    done = set(old['BILL_ID'])
    todo = [b for b in vb['BILL_ID'] if b not in done]
    print(f'  새로 받을 표결 {len(todo)}건')
    keep = ['BILL_ID', 'BILL_NO', 'VOTE_DATE', 'MONA_CD', 'HG_NM', 'POLY_NM', 'RESULT_VOTE_MOD']
    new = []
    for i, bid in enumerate(todo):
        total, code, rows = call('nojepdqqaweusdfbi', {'AGE': '22', 'BILL_ID': bid}, 1, 1000)
        if rows:
            new.append(pd.DataFrame(rows)[[c for c in keep if c in rows[0]]])
        if i % 200 == 0:
            print(f'  {i}/{len(todo)}')
        time.sleep(0.1)
    if new:
        old = pd.concat([old] + new, ignore_index=True)
    old.to_csv(path, index=False)


def members():
    print('국회의원 인적사항·이력')
    m = pd.DataFrame(fetch_all('nwvrqwxyaytdsfvhu', {}))
    m[[c for c in ['HG_NM', 'HJ_NM', 'MONA_CD', 'POLY_NM', 'ORIG_NM', 'ELECT_GBN_NM', 'JOB_RES_NM', 'CMIT_NM', 'CMITS', 'REELE_GBN_NM', 'UNITS']
       if c in m.columns]].to_csv(os.path.join(RAW, 'members.csv'), index=False)
    h = pd.DataFrame(fetch_all('nexgtxtmaamffofof', {}))
    h.to_csv(os.path.join(RAW, 'member_hist.csv'), index=False)


if __name__ == '__main__':
    if not KEY:
        sys.exit('ASSEMBLY_API_KEY 가 없습니다. 저장소 Settings → Secrets 에 인증키를 넣어 주세요.')
    try:
        call('TVBPMBILL11', {'AGE': '22'}, 1, 1)
    except ApiError as e:
        # 국회 서버가 잠깐 멈춘 날은 전날 받은 자료로 사이트를 그대로 만든다
        print(f'::warning::국회 API 접속 실패, 이전 자료로 계속합니다: {e}')
        sys.exit(0)
    for step in (bills, meetings, members, votes):
        try:
            step()
        except Exception as e:
            print(f'::warning::{step.__name__} 받기 실패, 이 부분은 이전 자료를 씁니다: {e}')
    json.dump({'fetched_at': pd.Timestamp.now(tz='Asia/Seoul').strftime('%Y-%m-%d %H:%M')},
              open(os.path.join(RAW, 'fetched.json'), 'w'), ensure_ascii=False)
    print('완료')
