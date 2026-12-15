"""받아 둔 자료로 모든 수치를 계산해 out/tables.pkl, out/figures.json 을 만든다."""
import os, json, re
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'data', 'raw'); SEED = os.path.join(ROOT, 'data', 'seed'); OUT = os.path.join(ROOT, 'out')
os.makedirs(OUT, exist_ok=True)
R, T = {}, {}

CUT = pd.Timestamp(os.environ.get('CUT_DATE') or pd.Timestamp.now(tz='Asia/Seoul').strftime('%Y-%m-%d'))
CUT_S = CUT.strftime('%Y-%m-%d')
LAST_MONTH = (CUT.to_period('M') - 1).strftime('%Y-%m')      # 끝난 달까지만 월 단위 판정
CUR_MONTH = CUT.strftime('%Y-%m')
OPEN22 = pd.Timestamp('2024-05-30'); OPEN21 = pd.Timestamp('2020-05-30')
R['meta'] = dict(기준일=CUT_S, 판정_마지막달=LAST_MONTH, 이번달=CUR_MONTH)

# ---------- 회의 개최 ----------
mp = os.path.join(RAW, 'meetings.csv.gz')
d = pd.read_csv(mp if os.path.exists(mp) else os.path.join(SEED, 'meetings.csv.gz'), dtype=str)
d = d[d['대수'].isin(['제21대', '제22대'])].drop_duplicates('회의ID').copy()
d['소위원회명'] = d['소위원회명'].replace({'nan': np.nan, 'None': np.nan, '': np.nan})
d['dn'] = d['대수'].str.extract(r'(\d+)')[0].astype(int); d['ym'] = d['회의일자'].str[:7]
CMAP = {'기획재정위원회': '기획재정위원회(재정경제기획위원회)', '재정경제기획위원회': '기획재정위원회(재정경제기획위원회)',
        '환경노동위원회': '환경노동위원회(기후에너지환경노동위원회)', '기후에너지환경노동위원회': '환경노동위원회(기후에너지환경노동위원회)'}
CORE = ['법제사법위원회', '정무위원회', '기획재정위원회(재정경제기획위원회)', '교육위원회', '과학기술정보방송통신위원회', '외교통일위원회', '국방위원회',
        '행정안전위원회', '문화체육관광위원회', '농림축산식품해양수산위원회', '산업통상자원중소벤처기업위원회', '보건복지위원회',
        '환경노동위원회(기후에너지환경노동위원회)', '국토교통위원회']
d['cmt'] = d['위원회명'].map(lambda w: CMAP.get(w, w))


def slot(sub):
    if not isinstance(sub, str): return None
    if any(k in sub for k in ['예산', '결산', '청원', '안건조정', '운영개선', '의학교육', '군복지']): return None
    for k, v in [('법안심사제1', '제1소위'), ('제1법안', '제1소위'), ('법안심사제2', '제2소위'), ('제2법안', '제2소위'),
                 ('정보통신방송', '정보통신방송(미디어)소위'), ('과학기술원자력', '과학기술원자력(우주항공)소위'),
                 ('산업통상자원', '산업통상자원(특허·지식재산)소위'), ('중소벤처', '중소벤처기업(지식재산)소위'),
                 ('고용노동', '고용노동법안소위'), ('환경법안', '환경(기후에너지환경)법안소위'), ('조세', '조세소위'), ('경제재정', '경제재정소위'),
                 ('국토법안', '국토법안소위'), ('교통법안', '교통법안소위'), ('농림축산', '농림축산식품법안소위'), ('해양수산', '해양수산법안소위'),
                 ('문화예술', '문화예술법안소위'), ('체육관광', '체육관광법안소위'), ('법안심사소위', '법안심사소위'), ('법률안심사', '법률안심사소위')]:
        if k in sub: return v
    return '기타:' + sub


c = d[d['회의종류'] == '상임위원회 회의록'].copy(); c['slot'] = c['소위원회명'].map(slot)
c.loc[c['slot'].fillna('').str.startswith('기타:'), 'slot'] = None     # 새로 생긴 이름 모를 소위는 일단 제외(로그로 확인)
unk = d[(d['회의종류'] == '상임위원회 회의록')]['소위원회명'].map(slot).dropna()
R['meta']['미분류_소위'] = sorted(set(u for u in unk if u.startswith('기타:')))
ex = d[d['회의종류'].isin(['국정감사 회의록', '국정조사 회의록'])].copy()
ex.loc[ex['위원회명'].str.contains('국정조사행정안전위원회', na=False), 'cmt'] = '행정안전위원회'
EXEMPT = set()
for (cm, y, k), g in ex.groupby(['cmt', ex['회의일자'].str[:4], '회의종류']):
    for p in pd.period_range(g['회의일자'].min()[:7], g['회의일자'].max()[:7], freq='M'): EXEMPT.add((cm, p.strftime('%Y-%m')))
PER = {22: [p.strftime('%Y-%m') for p in pd.period_range('2024-07', LAST_MONTH, freq='M') if p.strftime('%Y-%m') != '2026-06'],
       21: [p.strftime('%Y-%m') for p in pd.period_range('2021-04', '2024-05', freq='M') if p.strftime('%Y-%m') not in ('2022-06', '2022-07')]}
for dn in (21, 22):
    s = c[(c['dn'] == dn) & c['cmt'].isin(CORE)]; months = PER[dn]
    fc = s[s['소위원회명'].isna()].groupby(['cmt', 'ym']).size().unstack(fill_value=0).reindex(index=CORE, columns=months, fill_value=0)
    mask = pd.DataFrame([[(cm, m) not in EXEMPT for m in months] for cm in CORE], index=CORE, columns=months)
    bc = s[s['slot'].notna()].groupby(['cmt', 'slot', 'ym']).size().unstack(fill_value=0).reindex(columns=months, fill_value=0)
    T[f'회의_{dn}_전체'] = fc; T[f'회의_{dn}_mask'] = mask; T[f'회의_{dn}_소위'] = bc
    ok = (fc >= 2) & mask; tot = int(mask.values.sum())
    rows = []
    for cm in CORE:
        f = fc.loc[cm][mask.loc[cm]]; b = bc.loc[cm]
        rows.append({'위원회': cm, '전체회의 개최(회)': int(fc.loc[cm].sum()), '의무 적용 월': len(f), '월2회 준수 월': int((f >= 2).sum()),
                     '준수율(%)': round((f >= 2).mean() * 100, 1), '전체회의 0회 월': int((f == 0).sum()), '법안소위 수': len(b),
                     '법안소위 개최(회)': int(b.values.sum()), '소위·월 수': b.size, '월3회 준수 소위·월': int((b >= 3).values.sum()),
                     '법안소위 준수율(%)': round((b >= 3).values.mean() * 100, 1), '법안소위 0회 소위·월': int((b == 0).values.sum()),
                     '위원회 합산 월3회 준수 월': int((b.sum() >= 3).sum())})
    T[f'회의_{dn}_요약'] = pd.DataFrame(rows)
    sr = []
    for (cm, sl), b in bc.iterrows():
        sr.append({'위원회': cm, '법안소위': sl, '개최(회)': int(b.sum()), '대상 월': len(b), '월3회 준수 월': int((b >= 3).sum()),
                   '준수율(%)': round((b >= 3).mean() * 100, 1), '0회 월': int((b == 0).sum()), '0회 비율(%)': round((b == 0).mean() * 100, 1)})
    so = pd.DataFrame(sr); so['_o'] = so['위원회'].map(CORE.index)
    T[f'회의_{dn}_소위요약'] = so.sort_values(['_o', '법안소위']).drop(columns='_o').reset_index(drop=True)
    R[f'm{dn}'] = dict(기간=f'{months[0]}~{months[-1]}', 개월=len(months), 전체_대상=tot, 전체_준수=int(ok.values.sum()),
                       전체_준수율=round(ok.values.sum() / tot * 100, 1), 전체_0회=int(((fc == 0) & mask).values.sum()),
                       소위_칸=int(bc.size), 소위_준수=int((bc >= 3).values.sum()), 소위_준수율=round((bc >= 3).values.mean() * 100, 1),
                       소위_0회=int((bc == 0).values.sum()), 소위_0회율=round((bc == 0).values.mean() * 100, 1), 소위_수=len(bc),
                       소위_한번도준수못함=int(((bc >= 3).sum(axis=1) == 0).sum()),
                       위원회합산_소위준수율=round(np.mean([(bc.loc[cm].sum() >= 3).mean() for cm in CORE]) * 100, 1),
                       매월준수위원회=int(((fc >= 2) | ~mask).all(axis=1).sum()))
    R[f'm{dn}_월별준수위원회수'] = ((fc >= 2) & mask).sum().to_dict(); R[f'm{dn}_월별대상위원회수'] = mask.sum().to_dict()
x = c[(c['dn'] == 22) & c['cmt'].isin(CORE) & (c['ym'] == CUR_MONTH) & (c['회의일자'] <= CUT_S)]
T['회의_22_이번달'] = pd.DataFrame({'전체회의': x[x['소위원회명'].isna()].groupby('cmt').size(),
                                  '법안소위': x[x['slot'].notna()].groupby('cmt').size()}).reindex(CORE).fillna(0).astype(int).rename_axis('위원회').reset_index()
T['회의_22_이번달_소위'] = x[x['slot'].notna()].groupby(['cmt', 'slot']).size().rename('개최').reset_index().rename(columns={'cmt': '위원회', 'slot': '법안소위'})
R['meta']['회의록_마지막'] = str(d[d['dn'] == 22]['회의일자'].max())
p = d[d['회의종류'] == '국회본회의 회의록']
for dn in (21, 22):
    x = p[(p['dn'] == dn) & (p['회의일자'] <= CUT_S)]; R[f'plen{dn}'] = dict(본회의=len(x), 월별=x.groupby('ym').size().to_dict())
T['회기'] = pd.read_csv(os.path.join(SEED, 'sessions.csv'))[['대수', '회기', '종류', '회기시작일', '회기종료일', '일수']]

# ---------- 법률안 ----------
b22 = pd.read_csv(os.path.join(RAW, 'bills22.csv.gz'), dtype={'의안번호': str})
b21 = pd.read_csv(os.path.join(SEED, 'bills21.csv.gz'), dtype={'의안번호': str})
CM = {'기획재정위원회': '기획재정(재정경제기획)위원회', '재정경제기획위원회': '기획재정(재정경제기획)위원회',
      '환경노동위원회': '환경노동(기후에너지환경노동)위원회', '기후에너지환경노동위원회': '환경노동(기후에너지환경노동)위원회',
      '여성가족위원회': '여성가족(성평등가족)위원회', '성평등가족위원회': '여성가족(성평등가족)위원회'}
for b in (b21, b22):
    for col in ['제안일', '의결일', '소관위회부일', '소관위처리일', '법사위회부일', '법사위처리일', '소관위상정일']:
        b[col] = pd.to_datetime(b[col], errors='coerce')
    b['위'] = b['소관위'].map(lambda v: CM.get(v, v) if isinstance(v, str) else '(미회부)')
PASS = {'원안가결', '수정가결'}; REFL = {'대안반영폐기', '수정안반영폐기'}


def snap(x, cut):
    x = x[x['제안일'] <= cut].copy()
    done = x['의결일'].notna() & (x['의결일'] <= cut) & x['본회의심의결과'].notna()
    x['결과'] = np.where(done, x['본회의심의결과'], '계류')
    st = np.select([x['소관위회부일'].isna() | (x['소관위회부일'] > cut),
                    x['소관위처리일'].isna() | (x['소관위처리일'] > cut),
                    x['법사위회부일'].notna() & (x['법사위회부일'] <= cut) & (x['법사위처리일'].isna() | (x['법사위처리일'] > cut))],
                   ['소관위 미회부', '소관위 계류', '법사위 계류'], '본회의 부의 대기')
    x['계류단계'] = np.where(x['결과'] == '계류', st, '')
    return x


days = (CUT - OPEN22).days; cut21 = OPEN21 + pd.Timedelta(days=days)
if cut21 > pd.Timestamp('2024-05-29'): cut21 = pd.Timestamp('2024-05-29')
s22 = snap(b22, CUT); s21 = snap(b21, cut21); f21 = snap(b21, pd.Timestamp('2024-05-29'))


def bs(x):
    n = len(x); r = x['결과']; k = int(((r == '계류') | (r == '임기만료폐기')).sum()); pa = int(r.isin(PASS).sum()); rf = int(r.isin(REFL).sum())
    return dict(접수=n, 계류=k, 계류율=round(k / n * 100, 1), 처리=n - k, 처리율=round((n - k) / n * 100, 1), 가결=pa, 가결율=round(pa / n * 100, 1),
                대안반영=rf, 반영률=round((pa + rf) / n * 100, 1), 철회=int((r == '철회').sum()), 부결=int((r == '부결').sum()), 폐기=int((r == '폐기').sum()))


R['bill22'] = bs(s22); R['bill21same'] = bs(s21); R['bill21final'] = bs(f21)
R['bill_cut'] = [CUT_S, str(cut21.date())]; R['bill_days'] = days
R['bill22_stage'] = s22[s22['결과'] == '계류']['계류단계'].value_counts().to_dict()
pend = s22[s22['결과'] == '계류']; age = (CUT - pend['제안일']).dt.days
R['bill22_age'] = dict(일년초과=int((age > 365).sum()), 이년초과=int((age > 730).sum()),
                       미상정=int((pend['계류단계'].eq('소관위 계류') & pend['소관위상정일'].isna()).sum()))
g = s22.groupby('제안자구분').apply(lambda t: pd.Series({'접수': len(t), '가결': int(t['결과'].isin(PASS).sum()),
                                                      '반영': int(t['결과'].isin(PASS | REFL).sum()), '계류': int((t['결과'] == '계류').sum())}))
g['계류율(%)'] = (g['계류'] / g['접수'] * 100).round(1); g['반영률(%)'] = (g['반영'] / g['접수'] * 100).round(1); T['법률안_제안자별'] = g.reset_index()
w = s22.groupby('위').apply(lambda t: pd.Series({'접수': len(t), '계류': int((t['결과'] == '계류').sum()),
                                               '소관위 계류': int((t['계류단계'] == '소관위 계류').sum()), '반영': int(t['결과'].isin(PASS | REFL).sum())}))
w['계류율(%)'] = (w['계류'] / w['접수'] * 100).round(1); w['반영률(%)'] = (w['반영'] / w['접수'] * 100).round(1)
T['법률안_위원회별'] = w.sort_values('계류율(%)', ascending=False).reset_index().rename(columns={'위': '소관위원회'})
T['법률안_비교'] = pd.DataFrame({'22대': R['bill22'], '21대 같은 시점': R['bill21same'], '21대 최종': R['bill21final']})

b304 = pd.read_csv(os.path.join(RAW, 'b304.csv'), dtype={'의안번호': str}); b304['법사위회부일'] = pd.to_datetime(b304['법사위회부일'], errors='coerce')
b304 = b304[b304['법사위회부일'].notna()].copy()
b304['법사위 체류일'] = (CUT - b304['법사위회부일']).dt.days
T['법사위대기_대안'] = b304[['의안번호', '의안명', '소관위', '소관위처리일', '법사위회부일', '법사위상정일', '법사위 체류일']].sort_values('법사위 체류일', ascending=False)
R['b304'] = dict(건수=len(b304), 육십일초과=int((b304['법사위 체류일'] > 60).sum()), 반년초과=int((b304['법사위 체류일'] > 180).sum()),
                 일년초과=int((b304['법사위 체류일'] > 365).sum()))
b312 = pd.read_csv(os.path.join(RAW, 'b312.csv'), dtype={'의안번호': str})
for col in ['소관위처리일', '법사위처리일']: b312[col] = pd.to_datetime(b312[col], errors='coerce')
b312['본회의 대기일'] = (CUT - b312['법사위처리일'].fillna(b312['소관위처리일'])).dt.days
T['본회의부의대기'] = b312[['의안번호', '의안명', '소관위', '소관위처리일', '법사위처리일', '법사위처리결과', '본회의 대기일']].sort_values('본회의 대기일', ascending=False)
R['b312'] = dict(건수=len(b312), 삼십일초과=int((b312['본회의 대기일'] > 30).sum()), 일년초과=int((b312['본회의 대기일'] > 365).sum()))

# ---------- 세비 ----------
sb = pd.read_csv(os.path.join(SEED, 'sebi.csv')); T['세비'] = sb
R['sebi'] = {str(y): int(t) for y, t in zip(sb['연도'], sb['연액 합계'])}

# ---------- 본회의 출결(공개된 회기까지) ----------
a = pd.read_csv(os.path.join(SEED, 'att_plenary.csv.gz')); a = a[a['상태'] != '-'].copy(); a['k'] = a['회기'].astype(str) + '회 ' + a['차수'].astype(str)
gg = a.groupby(['k', 'date', '정당'])['상태'].agg(n='size', 결석=lambda q: (q == '결석').sum()).reset_index(); gg['r'] = gg['결석'] / gg['n']
big = gg[(gg['n'] >= 10) & (gg['r'] >= 0.5)].sort_values('date'); bk = set(zip(big['k'], big['정당']))
a['집단'] = [(k, pp) in bk for k, pp in zip(a['k'], a['정당'])]; a['집단결석'] = a['집단'] & (a['상태'] == '결석')
n = len(a); vc = a['상태'].value_counts(); ab = a[a['상태'] == '결석']
R['plen_att'] = dict(회의일=int(a['date'].nunique()), 연인원=n, **{kk: int(vv) for kk, vv in vc.items()}, 출석률=round(vc['출석'] / n * 100, 1),
                     출석출장률=round((vc['출석'] + vc['출장']) / n * 100, 1), 결석률=round(vc['결석'] / n * 100, 2), 집단불참일=int(len(big)),
                     집단결석=int(ab['집단'].sum()), 개인결석=int((~ab['집단']).sum()), 개인결석률=round((~ab['집단']).sum() / n * 100, 2),
                     감액추정=int(len(ab) * 31360), 기간=f"{a['date'].min()}~{a['date'].max()}", 회기=f"{a['회기'].min()}~{a['회기'].max()}")
T['본회의_집단불참일'] = big.rename(columns={'k': '회의', 'date': '날짜', 'n': '소속 의원 수', '결석': '무단결석', 'r': '결석 비율'})
pa = a.groupby('정당').agg(의원수=('의원', 'nunique'), 연인원=('상태', 'size'), 출석=('상태', lambda q: (q == '출석').sum()),
                         무단결석=('상태', lambda q: (q == '결석').sum()), 청가=('상태', lambda q: (q == '청가').sum()),
                         출장=('상태', lambda q: (q == '출장').sum()), 집단불참결석=('집단결석', 'sum'))
pa['개인결석'] = pa['무단결석'] - pa['집단불참결석']; pa['출석률(%)'] = (pa['출석'] / pa['연인원'] * 100).round(1)
T['본회의_정당별'] = pa.sort_values('연인원', ascending=False).reset_index()

# ---------- 상임위 출결(공개된 달까지) ----------
m = pd.read_csv(os.path.join(SEED, 'att_committee.csv.gz')); m['집단결석'] = m['집단'] & (m['상태'] == '결석')
n2 = len(m); v2 = m['상태'].value_counts(); ab2 = m[m['상태'] == '결석']
R['cmt_att'] = dict(기록=n2, **{kk: int(vv) for kk, vv in v2.items()}, 출석률=round(v2['출석'] / n2 * 100, 1), 결석률=round(v2['결석'] / n2 * 100, 1),
                    집단결석=int(ab2['집단'].sum()), 개인결석=int((~ab2['집단']).sum()), 개인결석률=round((~ab2['집단']).sum() / n2 * 100, 1),
                    기간=f"{m['date'].min()}~{m['date'].max()}")
gb = m.groupby(['위', 'date', '정당'])['상태'].agg(n='size', 결석=lambda q: (q == '결석').sum()).reset_index(); gb['r'] = gb['결석'] / gb['n']
cb = gb[(gb['n'] >= 5) & (gb['r'] >= 0.5)]; R['cmt_att']['집단불참_회의'] = len(cb); R['cmt_att']['집단불참_정당'] = cb.groupby('정당').size().to_dict()
T['위원회_집단불참'] = cb.sort_values('date').rename(columns={'위': '위원회', 'date': '날짜', 'n': '소속 위원 수', '결석': '무단결석', 'r': '결석 비율'})
for key, col in [('위원회_출결_위원회별', '위'), ('위원회_출결_정당별', '정당')]:
    t = m.groupby(col).agg(기록=('상태', 'size'), 출석=('상태', lambda q: (q == '출석').sum()), 무단결석=('상태', lambda q: (q == '결석').sum()),
                           청가=('상태', lambda q: (q == '청가').sum()), 집단불참결석=('집단결석', 'sum'))
    t['출석률(%)'] = (t['출석'] / t['기록'] * 100).round(1); t['개인결석률(%)'] = ((t['무단결석'] - t['집단불참결석']) / t['기록'] * 100).round(2)
    T[key] = t.sort_values('기록', ascending=False).reset_index()

# ---------- 징계안·체포동의안 ----------
j = pd.read_csv(os.path.join(RAW, 'jinggye.csv'), dtype={'의안번호': str})
party = pd.read_csv(os.path.join(SEED, 'member_party.csv')).set_index('의원')['정당'].to_dict()
known = pd.read_csv(os.path.join(SEED, 'jinggye_party.csv'), dtype={'의안번호': str})
j = j.merge(known, on='의안번호', how='left')
tgt = j['의안명'].str.extract(r'\(([^)]+)\)')[0]
prop = j['대표발의 의원명'].str.extract(r'^([가-힣]+?)의원')[0]
num = pd.to_numeric(j['대표발의 의원명'].str.extract(r'등\s*(\d+)인')[0], errors='coerce')
j['대상'] = j['대상'].fillna(tgt); j['발의자'] = j['발의자'].fillna(prop); j['인원'] = j['인원'].fillna(num)
j['대상정당'] = j['대상정당'].fillna(j['대상'].map(party)); j['발의정당'] = j['발의정당'].fillna(j['발의자'].map(party))
j = j.sort_values('제안일자', ascending=False)
T['징계안'] = j[['의안번호', '의안명', '대상', '대상정당', '발의자', '발의정당', '인원', '제안일자', '심사진행상태', '의결결과']]
R['jing'] = dict(건수=len(j), 처리=int(j['의결결과'].notna().sum()), 상대당=int((j['대상정당'].notna() & j['발의정당'].notna() & (j['대상정당'] != j['발의정당'])).sum()),
                 연도=j['제안일자'].str[:4].value_counts().sort_index().to_dict())
ar = pd.read_csv(os.path.join(RAW, 'arrest.csv'), dtype={'의안번호': str})
ar['소요일'] = (pd.to_datetime(ar['의결일자'], errors='coerce') - pd.to_datetime(ar['제안일자'], errors='coerce')).dt.days
T['체포동의안'] = ar[['의안번호', '의안명', '제안일자', '의결일자', '소요일', '의결결과']].sort_values('제안일자')
R['arrest'] = ar['의결결과'].fillna('계류').value_counts().to_dict(); R['arrest_n'] = len(ar)
윤리 = d[(d['dn'] == 22) & d['위원회명'].str.contains('윤리', na=False)]
R['ethics_meetings'] = int(윤리['회의ID'].nunique())

pd.to_pickle(T, os.path.join(OUT, 'tables.pkl'))
json.dump(R, open(os.path.join(OUT, 'figures.json'), 'w'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
for k in ['meta', 'm22', 'bill22', 'bill21same', 'bill22_stage', 'b304', 'b312', 'jing', 'arrest']:
    print(k, R[k])
