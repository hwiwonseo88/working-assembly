"""계산 결과로 웹페이지(out/site/index.html)를 만든다."""
import os, json, html
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'out'); SITE = os.path.join(OUT, 'site'); os.makedirs(SITE, exist_ok=True)
T = pd.read_pickle(os.path.join(OUT, 'tables.pkl')); R = json.load(open(os.path.join(OUT, 'figures.json')))
FET = {}
fp = os.path.join(ROOT, 'data', 'raw', 'fetched.json')
if os.path.exists(fp): FET = json.load(open(fp))
M = R['meta']; m22 = R['m22']; m21 = R['m21']; b22 = R['bill22']; b21 = R['bill21same']
E = html.escape
dot = lambda s: str(s).replace('-', '.')


def n(v, d=0):
    try:
        return f'{float(v):,.{d}f}'
    except Exception:
        return E(str(v))


def short(cm):
    return (cm.replace('위원회(', '(').replace('위원회)', ')').replace('위원회', '')
              .replace('(재정경제기획)', '·재정경제기획').replace('(기후에너지환경노동)', '·기후에너지환경노동'))


def table(df, pct=(), cls='', link=None, cut=None, num_cols=None):
    df = df.copy()
    if cut: df = df.head(cut)
    h = ['<div class="tw"><table class="sortable ' + cls + '"><thead><tr>']
    for c in df.columns: h.append(f'<th>{E(str(c))}</th>')
    h.append('</tr></thead><tbody>')
    for _, r in df.iterrows():
        h.append('<tr>')
        for c in df.columns:
            v = r[c]
            if isinstance(v, float) and pd.isna(v) or v is None or (isinstance(v, str) and v in ('nan', 'NaT')):
                h.append('<td></td>'); continue
            if isinstance(v, pd.Timestamp): v = v.strftime('%Y-%m-%d')
            if c in ('연도', '회기'):
                h.append(f'<td>{int(v)}</td>'); continue
            if c in pct:
                h.append(f'<td class="num" data-v="{float(v)}">{float(v):.1f}</td>')
            elif isinstance(v, (int, float)) and not isinstance(v, bool):
                h.append(f'<td class="num" data-v="{float(v)}">{n(v)}</td>')
            else:
                s = str(v)[:10] if str(v)[:4].isdigit() and len(str(v)) >= 10 and str(v)[4] == '-' else str(v)
                h.append(f'<td>{E(s)}</td>')
        h.append('</tr>')
    h.append('</tbody></table></div>')
    return ''.join(h)


def bars(data, total=None, label_fmt=lambda k: k):
    """월별 막대(인라인 SVG)."""
    ks = list(data.keys()); W, H, pad = 760, 170, 28
    bw = (W - pad) / max(len(ks), 1)
    mx = max(total.values()) if total else max(data.values())
    out = [f'<svg viewBox="0 0 {W} {H + 34}" class="chart" role="img">']
    for i in range(0, mx + 1, max(1, mx // 4 if mx >= 4 else 1)):
        y = H - i / mx * H + 6
        out.append(f'<line x1="{pad}" x2="{W}" y1="{y:.1f}" y2="{y:.1f}" class="grid"/><text x="{pad - 6}" y="{y + 4:.1f}" class="ax" text-anchor="end">{i}</text>')
    for i, k in enumerate(ks):
        x = pad + i * bw + 2; v = data[k]
        if total:
            t = total[k]; ht = t / mx * H
            out.append(f'<rect x="{x:.1f}" y="{H - ht + 6:.1f}" width="{bw - 4:.1f}" height="{ht:.1f}" class="bg"><title>{k} 대상 {t}개</title></rect>')
        hv = v / mx * H
        out.append(f'<rect x="{x:.1f}" y="{H - hv + 6:.1f}" width="{bw - 4:.1f}" height="{hv:.1f}" class="fg"><title>{k}: {v}개 위원회 준수</title></rect>')
        if k.endswith('-01') or i == 0:
            out.append(f'<text x="{x:.1f}" y="{H + 24}" class="ax">{label_fmt(k)}</text>')
    out.append('</svg>')
    return ''.join(out)


s1 = T['회의_22_요약'][['위원회', '전체회의 개최(회)', '의무 적용 월', '월2회 준수 월', '준수율(%)', '전체회의 0회 월',
                       '법안소위 수', '법안소위 개최(회)', '소위·월 수', '월3회 준수 소위·월', '법안소위 준수율(%)', '법안소위 0회 소위·월']].copy()
s1['위원회'] = s1['위원회'].map(short)
s2 = T['회의_22_소위요약'].copy(); s2['위원회'] = s2['위원회'].map(short)
cur = T['회의_22_이번달'].copy(); cur['위원회'] = cur['위원회'].map(short)
bw = T['법률안_위원회별'][['소관위원회', '접수', '계류', '계류율(%)', '소관위 계류', '반영', '반영률(%)']]
stage = R['bill22_stage']
pa = R['plen_att']; ca = R['cmt_att']
sebi27 = '' if '2027' in R['sebi'] else '<p class="note">2026년 12월 2일 본회의를 통과한 2027년 예산에는 의원 수당 3.9% 인상이 들어 있어, 예산대로 집행되면 의원 연봉은 올해 약 1억6092만원에서 내년 약 1억6540만원으로 오릅니다(중앙일보 2026.12.16 보도). 국회가 2027년 지급기준을 공개하면 항목별 금액을 반영합니다.</p>'
sebi = T['세비'][['연도', '연액 합계', '특별활동비', '특별활동비 비중(%)']].sort_values('연도', ascending=False)
b304 = T['법사위대기_대안']; b312 = T['본회의부의대기']

cards = [
    ('상임위 전체회의 월 2회', f"{m22['전체_준수율']:.1f}%", f"위원회·월 {m22['전체_대상']}칸 중 {m22['전체_준수']}칸 준수 · 21대 {m21['전체_준수율']:.1f}%"),
    ('법안소위 월 3회', f"{m22['소위_준수율']:.1f}%", f"소위·월 {m22['소위_칸']}칸 중 {m22['소위_준수']}칸 · 21대 {m21['소위_준수율']:.1f}%"),
    ('한 번도 안 열린 소위·월', f"{m22['소위_0회율']:.1f}%", f"{m22['소위_0회']}칸 · 월 3회를 한 달도 못 지킨 소위 {m22['소위_한번도준수못함']}/{m22['소위_수']}개"),
    ('법률안 계류율', f"{b22['계류율']:.1f}%", f"{n(b22['접수'])}건 중 {n(b22['계류'])}건 · 21대 같은 시점 {b21['계류율']:.1f}%"),
    ('법사위 60일 넘긴 대안', f"{R['b304']['육십일초과']}건", f"법사위 계류 대안 {R['b304']['건수']}건 중 · 1년 넘은 것 {R['b304']['일년초과']}건"),
    ('본회의 부의 후 미표결', f"{R['b312']['건수']}건", f"30일 넘게 대기 {R['b312']['삼십일초과']}건 · 1년 넘게 {R['b312']['일년초과']}건"),
    ('하루 세비 대비 결석 감액', f"{R['sebi_day']['감액비율']}%", f"하루 세비 약 {n(R['sebi_day']['하루'])}원, 무단결석 감액 31,360원"),
    ('본회의 무단결석', f"{n(pa['결석'])}건", f"출결 기준일 {dot(pa['기간'].split('~')[1])} · 집단 불참 {pa['집단불참일']}일에 {n(pa['집단결석'])}건"),
]
cards_html = ''.join(f'<div class="card"><div class="cl">{E(a)}</div><div class="cv">{E(b)}</div><div class="cs">{E(c)}</div></div>' for a, b, c in cards)

stage_html = ''.join(f'<li><b>{E(k.replace("본회의 부의 대기", "소관위 통과 후 대안 처리 대기"))}</b> {n(v)}건</li>' for k, v in stage.items())
xlsx = '일하는국회_22대국회_분석자료.xlsx'
fetched = FET.get('fetched_at', M['기준일'])


sd = R['sebi_day']
MCOLS = [('의원', 0), ('정당', 0), ('현직', 0), ('겸직·당직', 0), ('본회의 출석률(%)', 1), ('본회의 개인 무단결석', 0), ('본회의 무단결석', 0),
         ('상임위 출석률(%)', 1), ('상임위 개인 무단결석', 0), ('표결 참여율(%)', 1), ('표결 불참', 0), ('대표발의', 0), ('가결', 0),
         ('대안반영', 0), ('대표발의 성과율(%)', 1), ('선거구', 0), ('22대 활동 시작', 0)]
memdf = T['의원별'].copy()
for c_ in memdf.columns:
    if memdf[c_].dtype.kind in 'fi': memdf[c_] = memdf[c_].astype(float)
mem_records = json.loads(memdf.to_json(orient='records', force_ascii=False))
parties = sorted(memdf['정당'].dropna().unique(), key=lambda x: -(memdf['정당'] == x).sum())
vt = R.get('votes') or {}
members_html = f"""
<section id="members"><h2>의원별 출결·표결·대표발의</h2>
<p class="lead">의원 {R['members_n']}명의 본회의·상임위 출석률, 본회의 표결 참여율, 대표발의 법률안의 처리 결과입니다. 순위가 아니라 찾아보기용 표이며, 머리글을 누르면 정렬됩니다.</p>
<div class="warn">
<b>읽기 전에</b> · 출결은 국회가 공개한 날까지(본회의 {dot(pa['기간'].split('~')[1])}, 상임위 {dot(ca['기간'].split('~')[1])})입니다.
'개인 무단결석'은 소속 정당 의원 절반 이상이 함께 빠진 집단 불참을 뺀 결석입니다. 청가 사유는 공개되지 않습니다.
장관 등 국무위원을 겸직했거나 당 대표·원내대표를 지낸 의원은 '겸직·당직'에 기간을 적었습니다. 임기 중간에 들어온 의원은 기록 수가 적습니다.
표결 참여율은 본회의 표결(의안 {n(vt.get('표결건수', 0))}건, {E(str(vt.get('기간', '')))})에서 찬성·반대·기권 중 하나를 한 비율이고, 본회의장에 있어도 표결하지 않으면 불참입니다.
대표발의 성과율 = (본회의 가결 + 대안 등에 반영되어 폐기) ÷ 대표발의 법률안. 공동 대표발의는 각자 1건으로 셉니다.
</div>
<div class="flt"><input id="mq" placeholder="의원 이름·선거구 검색" size="22"><select id="mp"><option value="">모든 정당</option>{''.join(f'<option>{E(x)}</option>' for x in parties)}</select>
<label style="font-size:14px"><input type="checkbox" id="mc"> 현직만</label> <span id="mn" class="note"></span></div>
<div class="tw"><table class="sortable" id="mt"><thead><tr>{''.join(f'<th>{E(c)}</th>' for c, _ in MCOLS)}</tr></thead><tbody></tbody></table></div>
<button id="more" class="btn2">전체 보기</button>
</section>"""

page = f"""<!DOCTYPE html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>일하는 국회 | 22대 국회</title>
<meta name="description" content="22대 국회 상임위원회 회의 개최, 법안소위, 법률안 계류, 출결, 의원별 표결·대표발의를 국회 공개자료로 매일 계산합니다.">
<style>
:root{{--ink:#1d2430;--mut:#5b6573;--line:#e3e6ea;--bg:#f7f8fa;--acc:#1f4e79;--bar:#2f6fa8;--bg2:#dfe7f0;--warn:#b3261e}}
*{{box-sizing:border-box}} body{{margin:0;font-family:'Pretendard','Noto Sans KR','Apple SD Gothic Neo','Malgun Gothic',sans-serif;color:var(--ink);background:#fff;line-height:1.6}}
header{{background:var(--acc);color:#fff;padding:28px 20px 22px}} .wrap{{max-width:1080px;margin:0 auto;padding:0 20px}}
h1{{margin:0 0 6px;font-size:26px;line-height:1.35}} header p{{margin:2px 0;opacity:.92;font-size:14px}}
.btn{{display:inline-block;margin-top:12px;background:#fff;color:var(--acc);padding:7px 14px;border-radius:6px;font-weight:700;text-decoration:none;font-size:14px}}
nav{{position:sticky;top:0;background:#fff;border-bottom:1px solid var(--line);z-index:5}} nav .wrap{{display:flex;gap:18px;overflow-x:auto;padding:10px 20px;font-size:14px}}
nav a{{color:var(--acc);text-decoration:none;white-space:nowrap}}
section{{padding:28px 0 8px;border-bottom:1px solid var(--line)}} h2{{font-size:21px;margin:0 0 6px}} h3{{font-size:16px;margin:22px 0 6px}}
.lead{{color:var(--mut);margin:0 0 14px;font-size:15px}}
.cards{{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:12px;margin:22px 0 6px}}
.card{{border:1px solid var(--line);border-radius:10px;padding:14px 16px;background:var(--bg)}} .cl{{font-size:13px;color:var(--mut)}} .cv{{font-size:28px;font-weight:800;margin:2px 0}} .cs{{font-size:12.5px;color:var(--mut)}}
.tw{{overflow-x:auto;margin:6px 0 10px}} table{{border-collapse:collapse;width:100%;font-size:13.5px}} th,td{{border-bottom:1px solid var(--line);padding:6px 8px;text-align:left;vertical-align:top}}
th{{background:var(--bg);position:sticky;top:0;cursor:pointer;font-weight:700;white-space:nowrap}} th:hover{{background:var(--bg2)}} td.num{{text-align:right;font-variant-numeric:tabular-nums}} td:first-child{{white-space:nowrap}}
details{{margin:8px 0}} summary{{cursor:pointer;color:var(--acc);font-weight:700}}
.chart{{width:100%;max-width:880px;height:auto}} .chart .fg{{fill:var(--bar)}} .chart .bg{{fill:var(--bg2)}} .chart .grid{{stroke:var(--line)}} .chart .ax{{font-size:11px;fill:var(--mut)}}
.note{{font-size:13px;color:var(--mut)}} .tab{{display:none}} .tab.on{{display:block}} nav a.on{{font-weight:800;border-bottom:3px solid var(--acc)}} nav a{{padding:4px 2px;font-size:15px}} .sub{{font-size:13px;color:var(--mut);margin:14px 0 0}} .sub a{{color:var(--acc)}} .flt{{display:flex;gap:8px;flex-wrap:wrap;margin:10px 0}} .flt input,.flt select{{padding:6px 8px;border:1px solid var(--line);border-radius:6px;font-size:14px}} #mt td:nth-child(2),#mt td:nth-child(3){{white-space:nowrap}} .btn2{{border:1px solid var(--acc);background:#fff;color:var(--acc);padding:6px 14px;border-radius:6px;cursor:pointer;font-size:14px}} .warn{{background:#fff7e6;border:1px solid #f0d9a8;border-radius:8px;padding:10px 14px;font-size:13.5px}} ul.st{{margin:4px 0 10px;padding-left:20px}}
footer{{padding:24px 0 40px;font-size:13px;color:var(--mut)}}
</style></head><body>
<header><div class="wrap">
<h1>일하는 국회</h1>
<p>국회법이 정한 상임위원회·법안심사소위원회 회의 횟수, 법률안 처리, 출결과 세비, 의원별 의정활동을 국회 공개자료로 직접 계산했습니다.</p>
<p><b>기준일 {dot(M['기준일'])}</b> · 열린국회정보 Open API에서 매일 새로 받아 계산 (마지막 수집 {E(fetched)}) · 작성 서휘원(덕성여자대학교 정치외교학과 겸임교수)</p>
<p><b>출결 기준일</b> 본회의 {dot(pa['기간'].split('~')[1])}(제{pa['회기'].split('~')[1]}회까지), 상임위 전체회의 {dot(ca['기간'].split('~')[1])} · 국회가 출결을 공개한 날까지이며, 출결은 자동 갱신 대상이 아닙니다.</p>
<a class="btn" href="{xlsx}" download>엑셀 자료 내려받기</a>
</div></header>
<nav><div class="wrap"><a href="#meet">회의 개최</a><a href="#sub">법안소위별</a><a href="#bill">법률안</a><a href="#wait">법사위·본회의 대기</a><a href="#att">출결과 세비</a><a href="#members">의원별</a><a href="#method">계산 방법</a></div></nav>
<main class="wrap">
<div class="cards">{cards_html}</div>

<section id="meet"><h2>상임위원회 회의 개최</h2>
<p class="lead">국회법 제49조의2②는 상임위원회 전체회의를 매월 2회 이상, 제57조⑥은 법안심사소위원회를 매월 3회 이상 열도록 정하고 있습니다. 위원회마다, 달마다 지켰는지를 셌습니다. 기간은 {dot(m22['기간'])}({m22['개월']}개월)이고 끝나지 않은 이번 달은 판정에서 뺐습니다.</p>
<h3>달마다 전체회의 월 2회를 지킨 위원회 수 (14개 위원회 중, 옅은 막대는 의무가 적용된 위원회 수)</h3>
{bars(R['m22_월별준수위원회수'], R['m22_월별대상위원회수'], lambda k: k[:4] if k.endswith('-01') else k)}
<p class="note">국정감사·국정조사 기간과 겹친 위원회의 달, 후반기 원구성 공백(2026.6)은 의무에서 뺐습니다. 14개 위원회 가운데 매달 지킨 위원회는 {m22['매월준수위원회']}곳입니다.</p>
<h3>위원회별 요약</h3>{table(s1, pct=('준수율(%)', '법안소위 준수율(%)'))}
<h3>이번 달({dot(M['이번달'])} 1일~{M['기준일'][-2:]}일) 개최 횟수 · 참고</h3>{table(cur)}
</section>

<section id="sub"><h2>법안심사소위원회별</h2>
<p class="lead">법안소위가 둘인 위원회는 소위마다 따로 봤습니다. 소위마다 대상은 {m22['개월']}개월이며 법안소위 의무에는 국정감사 예외가 없습니다. 안건조정위원회 회의는 법안소위 횟수에서 뺐습니다.</p>
{table(s2, pct=('준수율(%)', '0회 비율(%)'))}
<p class="note">법제사법위원회 제2소위는 다른 상임위를 통과해 법사위로 넘어온 법안 가운데 체계·자구 심사에서 걸린 것을 따로 넘겨받아 심사하는 곳으로, 법사위 소관 법안을 심사하는 제1소위와 성격이 다릅니다.</p>
</section>

<section id="bill"><h2>법률안 처리</h2>
<p class="lead">22대 국회에 접수된 법률안은 {n(b22['접수'])}건이고 {n(b22['계류'])}건({b22['계류율']:.1f}%)이 계류 중입니다. 본회의 가결은 {n(b22['가결'])}건({b22['가결율']:.1f}%), 대안 등에 반영돼 폐기된 법률안까지 합친 반영률은 {b22['반영률']:.1f}%입니다. 개원 후 같은 {R['bill_days']}일째인 21대 국회({dot(R['bill_cut'][1])})는 {n(b21['접수'])}건 중 {b21['계류율']:.1f}%가 계류 중이었습니다.</p>
<h3>계류 법률안의 단계</h3><ul class="st">{stage_html}</ul>
<p class="note">소관위 계류 가운데 위원회에 한 번도 상정되지 않은 법률안 {n(R['bill22_age']['미상정'])}건 · 발의 1년 넘은 계류 {n(R['bill22_age']['일년초과'])}건 · 2년 넘은 계류 {n(R['bill22_age']['이년초과'])}건</p>
<h3>22대·21대 비교</h3>{table(T['법률안_비교'].reset_index().rename(columns={'index': '구분'}))}
<h3>소관 위원회별 (계류율 높은 순)</h3>{table(bw, pct=('계류율(%)', '반영률(%)'))}
</section>

<section id="wait"><h2>법사위·본회의 대기</h2>
<p class="lead">상임위를 통과한 위원회 대안 가운데 법제사법위원회 체계·자구 심사에 걸려 있는 것이 {R['b304']['건수']}건이고, 그중 {R['b304']['육십일초과']}건은 회부 후 60일을 넘겼습니다(국회법 제86조③). 법사위 심사까지 마치고 본회의에 부의됐지만 표결되지 않은 법률안은 {R['b312']['건수']}건입니다.</p>
<details><summary>법사위 체계·자구 심사 대기 대안 {R['b304']['건수']}건 보기</summary>{table(b304)}</details>
<details><summary>본회의 부의 후 미표결 법률안 {R['b312']['건수']}건 보기</summary>{table(b312)}</details>
</section>



<section id="att"><h2>출결과 세비 <span style="font-size:14px;font-weight:400;color:var(--mut)">출결 기준일 본회의 {dot(pa['기간'].split('~')[1])} · 상임위 {dot(ca['기간'].split('~')[1])}</span></h2>
<p class="lead">출결은 국회가 공개한 자료까지입니다. 본회의는 {dot(pa['기간'].split('~')[0])}~{dot(pa['기간'].split('~')[1])}(제{pa['회기'].replace('~', '~제')}회), 상임위 전체회의는 {dot(ca['기간'].split('~')[0])}~{dot(ca['기간'].split('~')[1])}입니다. 출결 자료는 공개되는 대로 따로 반영합니다.</p>
<ul class="st">
<li>본회의 출석률 {pa['출석률']}% (출장 포함 {pa['출석출장률']}%) · 무단결석 {n(pa['결석'])}건 중 한 정당 의원 절반 이상이 함께 빠진 집단 불참 {pa['집단불참일']}일의 결석이 {n(pa['집단결석'])}건</li>
<li>상임위 전체회의 출석률 {ca['출석률']}% · 무단결석 {n(ca['결석'])}건 중 집단 불참 {n(ca['집단결석'])}건 · 집단 불참 회의 {ca['집단불참_회의']}개</li>
</ul>
<h3>본회의 정당별</h3>{table(T['본회의_정당별'][['정당', '의원수', '연인원', '출석', '무단결석', '청가', '출장', '집단불참결석', '개인결석', '출석률(%)']], pct=('출석률(%)',))}
<h3>국회의원 수당 등 연액</h3>{table(sebi, pct=('특별활동비 비중(%)',))}
<p class="note">{sd["연도"]}년 수당 등 연액 {n(sd["연액"])}원을 365일로 나누면 하루 약 {n(sd["하루"])}원입니다. 무단결석(청가서·결석신고서 없는 결석) 때 깎이는 돈은 회기 중 특별활동비 하루 31,360원뿐으로, 하루 보수의 {sd["감액비율"]}%입니다(국회법 제32조②).</p>{sebi27}
</section>

{members_html}
<section id="method"><h2>계산 방법</h2>
<ul class="st note">
<li>대상 위원회: 국회운영·정보·여성가족(성평등가족)위원회를 뺀 14개 상임위(국회법 제49조의2③, 제57조⑥ 단서). 기획재정→재정경제기획, 환경노동→기후에너지환경노동은 한 위원회로 이었습니다.</li>
<li>회의 횟수는 「회의록별 상세정보」의 회의록을 한 건씩 센 것입니다. 회의록이 늦게 올라오면 최근 며칠 숫자는 나중에 늘 수 있습니다.</li>
<li>법률안 처리 = 원안·수정가결, 대안반영폐기, 수정안반영폐기, 부결, 폐기, 철회. 반영률 = 가결 + 대안·수정안 반영.</li>
<li>자료: 열린국회정보 Open API(회의록별 상세정보, 법률안 심사 및 처리, 의안정보 통합), 국회 본회의·상임위원회 출결현황, 국회의원 수당 지급기준. 계산 코드는 이 저장소에 공개돼 있습니다.</li>
</ul>
<h3 style="font-size:16px;margin:18px 0 6px">매일 자동으로 갱신되는 자료와 그렇지 않은 자료</h3>
<p class="note">회의 개최 횟수, 법률안 접수·처리, 법사위·본회의 대기 법안, 의원 인적사항과 소속 위원회, 본회의 표결, 대표발의 성과는 매일 아침 열린국회정보 Open API에서 새로 받아 계산합니다. 반면 Open API로 제공되지 않는 자료는 국회가 공개한 파일을 작성자가 직접 내려받아 반영하기 때문에 갱신이 늦을 수 있습니다. 본회의 출결현황은 회기가 끝난 뒤 회기별로 공개되고, 상임위원회 출결현황은 월별로 공개되며, 국회의원 수당 지급기준(세비)은 해마다 연초에 바뀝니다. 회기 목록도 새 회기가 열릴 때 직접 추가합니다. 새 연도 세비가 반영되기 전에는 가장 최근 연도 기준으로 계산합니다.</p>
</section>
</main>
<footer><div class="wrap">인용 시 출처: 서휘원(덕성여자대학교 정치외교학과 겸임교수), 「일하는 국회」, 기준일 {dot(M['기준일'])}.</div></footer>
<script>

const MEM={json.dumps(mem_records, ensure_ascii=False)};
function fmt(v,d){{return (v===null||v===undefined||v==='')?'':(typeof v==='number'?(d?v.toFixed(d):v.toLocaleString()):v);}}
function drawMem(){{
 const q=document.getElementById('mq').value.trim(); const pt=document.getElementById('mp').value; const cur=document.getElementById('mc').checked;
 const rows=MEM.filter(r=>(!q||r['의원'].includes(q)||(r['선거구']||'').includes(q))&&(!pt||r['정당']===pt)&&(!cur||r['현직']==='현직'));
 const cols={json.dumps(MCOLS, ensure_ascii=False)};
 const tb=document.querySelector('#mt tbody'); const lim=(q||pt||cur||window.__all)?rows.length:20; tb.innerHTML=rows.slice(0,lim).map(r=>'<tr>'+cols.map(([c,d])=>typeof r[c]==='number'?`<td class="num" data-v="${{r[c]}}">${{fmt(r[c],d)}}</td>`:`<td>${{fmt(r[c])}}</td>`).join('')+'</tr>').join('');
 document.getElementById('mn').textContent=rows.length+'명'+(lim<rows.length?' 중 '+lim+'명 표시':''); document.getElementById('more').style.display=lim<rows.length?'inline-block':'none';
}}
['mq','mp','mc'].forEach(id=>document.getElementById(id).addEventListener('input',drawMem)); document.getElementById('more').addEventListener('click',()=>{{window.__all=true;drawMem();}}); drawMem();

document.querySelectorAll('table.sortable th').forEach((th,i)=>th.addEventListener('click',()=>{{
 const tb=th.closest('table').tBodies[0]; const rows=[...tb.rows]; const asc=th.dataset.s!=='a'; th.dataset.s=asc?'a':'d';
 rows.sort((a,b)=>{{const x=a.cells[i],y=b.cells[i]; const xv=x.dataset.v,yv=y.dataset.v;
  const r=(xv!==undefined&&yv!==undefined)?(parseFloat(xv)-parseFloat(yv)):x.textContent.localeCompare(y.textContent,'ko'); return asc?r:-r;}});
 rows.forEach(r=>tb.appendChild(r));}}));
</script>
</body></html>"""
page = page.replace('{members_html}', members_html)
open(os.path.join(SITE, 'index.html'), 'w', encoding='utf-8').write(page)
json.dump(R, open(os.path.join(SITE, 'figures.json'), 'w'), ensure_ascii=False, indent=1)
print('site ok')
