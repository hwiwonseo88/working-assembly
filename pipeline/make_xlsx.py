import pandas as pd, json
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter as L
import os
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT=os.path.join(ROOT,'out')
T=pd.read_pickle(os.path.join(OUT,'tables.pkl')); R=json.load(open(os.path.join(OUT,'figures.json')))
M=R['meta']; CUT=M['기준일']; LM=M['판정_마지막달']; m22=R['m22']; DAYS=R['bill_days']; C21=R['bill_cut'][1]
PA=R['plen_att']; CA=R['cmt_att']
fmt=lambda s: s.replace('-','.')
FONT='맑은 고딕'; F=lambda **k: Font(name=FONT,size=k.pop('size',10),**k)
HEAD=PatternFill('solid',fgColor='DCE6F1'); GREY=PatternFill('solid',fgColor='E7E6E6'); RED=PatternFill('solid',fgColor='F8D7DA'); GRN=PatternFill('solid',fgColor='D9EAD3')
thin=Side(style='thin',color='BFBFBF'); BOX=Border(left=thin,right=thin,top=thin,bottom=thin)
wb=Workbook(); wb.remove(wb.active)
def sheet(name): ws=wb.create_sheet(name); ws.sheet_view.showGridLines=False; return ws
def title(ws,t,sub=None,row=1):
    ws.cell(row,1,t).font=F(size=13,bold=True)
    if sub: ws.cell(row+1,1,sub).font=F(size=9,italic=True,color='595959')
def table(ws,df,r0,c0=1,pct_cols=(),widths=None,num_fmt='#,##0'):
    for j,col in enumerate(df.columns):
        c=ws.cell(r0,c0+j,str(col)); c.font=F(bold=True); c.fill=HEAD; c.border=BOX; c.alignment=Alignment(horizontal='center',vertical='center',wrap_text=True)
    for i,row in enumerate(df.itertuples(index=False),1):
        for j,v in enumerate(row):
            if isinstance(v,float) and pd.isna(v): v=None
            if hasattr(v,'item'): v=v.item()
            if isinstance(v,pd.Timestamp): v=v.strftime('%Y-%m-%d')
            c=ws.cell(r0+i,c0+j,v); c.font=F(); c.border=BOX
            if isinstance(v,(int,float)) and not isinstance(v,bool): c.number_format='0.0' if df.columns[j] in pct_cols else num_fmt
    return r0+len(df)
def autow(ws,minw=8,maxw=60):
    for col in ws.columns:
        w=max((len(str(c.value))*1.6 if c.value is not None and any('가'<=ch<='힣' for ch in str(c.value)) else len(str(c.value or ''))) for c in col)
        ws.column_dimensions[L(col[0].column)].width=max(minw,min(maxw,w+2))
def note(ws,r,text,c=1): x=ws.cell(r,c,text); x.font=F(size=9,color='595959'); return r+1

# ---------- 읽어보기 ----------
ws=sheet('읽어보기'); title(ws,'22대 국회 일하는 국회·세비·윤리 실태 분석 자료',f'서휘원(덕성여자대학교 정치외교학과 겸임교수) | 기준일 {CUT} (열린국회정보 API로 매일 자동 갱신) | 모든 수치는 국회 공개자료로 직접 계산')
rows=[('구분','기준','근거·자료'),
('분석 기간',f'22대: 2024.5.30 개원 ~ {fmt(CUT)}. 회의 개최 월 판정은 끝난 달({fmt(LM)})까지, 이번 달은 참고표. 출결은 공개분 기준: 본회의 제{PA["회기"].split("~")[1]}회({PA["기간"].split("~")[1]})까지, 위원회 {CA["기간"].split("~")[1]}까지','회의록별 상세정보(#23), 출결현황'),
('비교 기간',f'21대: 일하는 국회법 시행(2021.3.23) 이후 2021.4~2024.5. 법률안은 개원 후 같은 {DAYS}일째({fmt(C21)}) 시점 비교','회기정보(#96)'),
('대상 위원회','운영·정보·여성가족(성평등가족)위를 뺀 14개 상임위. 기재→재정경제기획, 환노→기후에너지환경노동은 한 위원회로 연결','국회법 제49조의2③, 제57조⑥ 단서'),
('전체회의 월 2회','위원회별·월별로 판정(평균 아님). 원구성 공백월(21대 2022.6~7, 22대 2026.6) 제외, 국정감사·국정조사 실시기간과 겹친 위원회-월 제외','국회법 제49조의2② 단서'),
('법안소위 월 3회','법률안을 심사하는 소위원회마다 판정(소위원회 단위). 안건조정위원회·예결산·청원소위 제외. 국감 예외 없음','국회법 제57조⑥'),
('회의 횟수 검증','회의록 집계와 국회 공식 「상임위 회의 개회 현황」(2024~2026) 대조: 전체회의 510칸 중 2칸 차이, 법안소위 차이는 공식 집계의 안건조정위 포함분','상임위 회의 개회 현황(#112)'),
('법률안','처리=원안·수정가결, 대안반영폐기, 수정안반영폐기, 부결, 폐기, 철회. 반영률=가결+대안·수정안반영. 계류 단계는 소관위 회부·처리, 법사위 회부·처리일로 구분','법률안 심사 및 처리(의안검색)(#111), 위원회 계류법률안(#233)으로 교차확인'),
('세비','연도별 국회의원 수당 지급기준표. 특별활동비는 회기 중 1일 31,360원(300일 기준)','연도별 국회의원 수당 지급기준표(#340), 2026년 지급기준'),
('출결','무단결석=청가서·결석신고서 없이 결석(국회법 제32조② 특별활동비 감액 대상). 집단 불참=한 회의에서 같은 정당 소속 의원(위원)의 50% 이상이 무단결석(본회의 소속 10명 이상, 위원회 5명 이상인 정당)','본회의 출결현황(회기별), 상임위원회 출결현황(월별)'),
('출결 한계','본회의 입장 후 퇴장(예: 2024.12.7)은 출석으로 기록되어 집단 불참에 잡히지 않음. 위원회 출결은 전체회의만 공개(소위원회 제외)',''),
('징계안·체포동의안',f'22대 제출 징계안 {R["jing"]["건수"]}건, 체포동의안 {R["arrest_n"]}건','의안정보 통합 API')]
for i,r in enumerate(rows):
    for j,v in enumerate(r):
        c=ws.cell(4+i,1+j,v); c.font=F(bold=(i==0)); c.border=BOX; c.alignment=Alignment(wrap_text=True,vertical='top')
        if i==0: c.fill=HEAD
ws.column_dimensions['A'].width=18; ws.column_dimensions['B'].width=90; ws.column_dimensions['C'].width=50

# ---------- 회의 월별 시트 (formulas) ----------
def meeting_sheets(dn):
    fc=T[f'회의_{dn}_전체']; mask=T[f'회의_{dn}_mask']; bc=T[f'회의_{dn}_소위']; months=list(fc.columns); n=len(months)
    ws=sheet(f'전체회의_{dn}대'); title(ws,f'{dn}대 상임위 전체회의 월별 개최 횟수와 월 2회 판정',f"회색 칸=국정감사·국정조사 실시기간(의무 제외). 판정표: 1=준수, 0=미준수, \"제외\"=의무 제외. 기간 {months[0]}~{months[-1]}, 원구성 공백월 제외")
    r0=4; ws.cell(r0,1,'위원회').font=F(bold=True); ws.cell(r0,1).fill=HEAD
    for j,m in enumerate(months): c=ws.cell(r0,2+j,m); c.font=F(bold=True); c.fill=HEAD; c.alignment=Alignment(horizontal='center')
    for i,cm in enumerate(fc.index,1):
        ws.cell(r0+i,1,cm).font=F()
        for j,m in enumerate(months):
            c=ws.cell(r0+i,2+j,int(fc.loc[cm,m])); c.font=F(); c.border=BOX; c.alignment=Alignment(horizontal='center')
            if not mask.loc[cm,m]: c.fill=GREY
    r1=r0+len(fc)+3; ws.cell(r1-1,1,'판정표').font=F(bold=True)
    ws.cell(r1,1,'위원회').font=F(bold=True); ws.cell(r1,1).fill=HEAD
    for j,m in enumerate(months): c=ws.cell(r1,2+j,m); c.font=F(bold=True); c.fill=HEAD
    sc=2+n+1
    for k,h in enumerate(['의무 적용 월','준수 월','준수율','전체회의 0회 월']): c=ws.cell(r1,sc+k,h); c.font=F(bold=True); c.fill=HEAD
    for i,cm in enumerate(fc.index,1):
        ws.cell(r1+i,1,cm).font=F()
        for j,m in enumerate(months):
            src=f'{L(2+j)}{r0+i}'
            f=f'="제외"' if not mask.loc[cm,m] else f'=IF({src}>=2,1,0)'
            c=ws.cell(r1+i,2+j,f); c.font=F(); c.border=BOX; c.alignment=Alignment(horizontal='center')
        rng=f'{L(2)}{r1+i}:{L(1+n)}{r1+i}'; crng=f'{L(2)}{r0+i}:{L(1+n)}{r0+i}'
        ws.cell(r1+i,sc,f'=COUNT({rng})'); ws.cell(r1+i,sc+1,f'=SUM({rng})'); ws.cell(r1+i,sc+2,f'=IF({L(sc)}{r1+i}=0,0,{L(sc+1)}{r1+i}/{L(sc)}{r1+i})').number_format='0.0%'
        ws.cell(r1+i,sc+3,f'=COUNTIFS({rng},0,{crng},0)')
        for k in range(4): ws.cell(r1+i,sc+k).font=F()
    rt=r1+len(fc)+1; ws.cell(rt,1,'합계').font=F(bold=True)
    for k in [0,1,3]: ws.cell(rt,sc+k,f'=SUM({L(sc+k)}{r1+1}:{L(sc+k)}{rt-1})').font=F(bold=True)
    ws.cell(rt,sc+2,f'={L(sc+1)}{rt}/{L(sc)}{rt}').number_format='0.0%'; ws.cell(rt,sc+2).font=F(bold=True)
    ws.cell(rt+1,1,'월별 준수 위원회 수').font=F(bold=True)
    for j in range(n): ws.cell(rt+1,2+j,f'=COUNTIF({L(2+j)}{r1+1}:{L(2+j)}{rt-1},1)').font=F()
    ws.column_dimensions['A'].width=36
    for j in range(n+6): ws.column_dimensions[L(2+j)].width=8.5
    for k in range(4): ws.column_dimensions[L(sc+k)].width=12
    ws.freeze_panes='B5'
    refs={'전체_대상':f"'{ws.title}'!{L(sc)}{rt}",'전체_준수':f"'{ws.title}'!{L(sc+1)}{rt}",'전체_준수율':f"'{ws.title}'!{L(sc+2)}{rt}",'전체_0회':f"'{ws.title}'!{L(sc+3)}{rt}"}
    # 법안소위
    ws=sheet(f'법안소위_{dn}대'); title(ws,f'{dn}대 법안심사소위원회 월별 개최 횟수와 월 3회 판정(소위원회 단위)','빨간 칸=그 달 0회. 국회법 제57조⑥은 국정감사 예외가 없음. 안건조정위원회는 법안소위 횟수에서 제외')
    r0=4
    for j,h in enumerate(['위원회','법안소위']+months+['개최 합계','월3회 준수 월','0회 월']): c=ws.cell(r0,1+j,h); c.font=F(bold=True); c.fill=HEAD
    for i,(cm,sl) in enumerate(bc.index,1):
        ws.cell(r0+i,1,cm).font=F(); ws.cell(r0+i,2,sl).font=F()
        for j,m in enumerate(months):
            v=int(bc.loc[(cm,sl),m]); c=ws.cell(r0+i,3+j,v); c.font=F(); c.border=BOX; c.alignment=Alignment(horizontal='center')
            if v==0: c.fill=RED
            elif v>=3: c.fill=GRN
        rng=f'{L(3)}{r0+i}:{L(2+n)}{r0+i}'
        ws.cell(r0+i,3+n,f'=SUM({rng})'); ws.cell(r0+i,4+n,f'=COUNTIF({rng},">=3")'); ws.cell(r0+i,5+n,f'=COUNTIF({rng},0)')
        for k in range(3): ws.cell(r0+i,3+n+k).font=F()
    rt=r0+len(bc)+1; ws.cell(rt,1,'합계').font=F(bold=True)
    for k in range(3): ws.cell(rt,3+n+k,f'=SUM({L(3+n+k)}{r0+1}:{L(3+n+k)}{rt-1})').font=F(bold=True)
    ws.cell(rt+1,1,'소위·월 칸 수').font=F(bold=True); ws.cell(rt+1,3+n,f'=COUNT({L(3)}{r0+1}:{L(2+n)}{rt-1})').font=F(bold=True)
    ws.cell(rt+2,1,'월3회 준수율(소위·월)').font=F(bold=True); c=ws.cell(rt+2,3+n,f'={L(4+n)}{rt}/{L(3+n)}{rt+1}'); c.number_format='0.0%'; c.font=F(bold=True)
    ws.cell(rt+3,1,'0회 비율(소위·월)').font=F(bold=True); c=ws.cell(rt+3,3+n,f'={L(5+n)}{rt}/{L(3+n)}{rt+1}'); c.number_format='0.0%'; c.font=F(bold=True)
    ws.column_dimensions['A'].width=36; ws.column_dimensions['B'].width=28
    for j in range(n+3): ws.column_dimensions[L(3+j)].width=8.5
    ws.freeze_panes='C5'
    refs.update({'소위_칸':f"'{ws.title}'!{L(3+n)}{rt+1}",'소위_준수':f"'{ws.title}'!{L(4+n)}{rt}",'소위_준수율':f"'{ws.title}'!{L(3+n)}{rt+2}",'소위_0회율':f"'{ws.title}'!{L(3+n)}{rt+3}"})
    return refs
refs22=meeting_sheets(22); refs21=meeting_sheets(21)
# 위원회별 요약(값)
ws=sheet('위원회별_회의요약'); title(ws,'위원회별 회의 개최 요약 (22대·21대)','값 표. 판정 근거는 전체회의_·법안소위_ 시트')
r=4; ws.cell(r-1,1,f'22대 ({m22["기간"]}, 2026.6 제외)').font=F(bold=True)
r=table(ws,T['회의_22_요약'],r,pct_cols=('준수율(%)','법안소위 준수율(%)'))+3
ws.cell(r-1,1,f'22대 법안소위별 (소위마다 대상 {m22["개월"]}개월, 국정감사 예외 없음)').font=F(bold=True)
r=table(ws,T['회의_22_소위요약'],r,pct_cols=('준수율(%)','0회 비율(%)'))
r=note(ws,r+1,f'위 위원회 표의 \'소위·월 수\'는 법안소위가 2개인 위원회에서 소위 2개 × {m22["개월"]}개월을 더한 값이다. 이 표는 그것을 소위별로 나눈 것이다.')+2
ws.cell(r-1,1,f'참고: 이번 달({M["이번달"]}) 1일~{CUT[-2:]}일 개최 횟수. 달이 끝나지 않아 월 단위 준수 판정에는 넣지 않음').font=F(bold=True)
r=table(ws,T['회의_22_이번달'],r)+2
r=table(ws,T['회의_22_이번달_소위'],r)+3
ws.cell(r-1,1,'21대 재계산 (2021.4~2024.5, 2022.6~7 제외)').font=F(bold=True); table(ws,T['회의_21_요약'],r,pct_cols=('준수율(%)','법안소위 준수율(%)')); autow(ws,maxw=34)

# ---------- 본회의·회기 ----------
ws=sheet('본회의·회기'); title(ws,'본회의 월별 개최와 회기','국회법 제5조의2②: 2~6월 1일·8월 16일 임시회 집회, 총선거가 있는 해 제외')
r=4
for dn in ('21','22'):
    mon=R[f'plen{dn}']['월별']; ys=sorted({k[:4] for k in mon})
    ws.cell(r,1,f'{dn}대 본회의 월별 개최 횟수 (총 {R[f"plen{dn}"]["본회의"]}회)').font=F(bold=True); r+=1
    for j,h in enumerate(['연도']+[f'{m}월' for m in range(1,13)]): c=ws.cell(r,1+j,h); c.font=F(bold=True); c.fill=HEAD
    for y in ys:
        r+=1; ws.cell(r,1,y).font=F()
        for m in range(1,13):
            k=f'{y}-{m:02d}'; v=mon.get(k)
            first=min(mon); last=max(mon)
            if k<first or k>last: v='-'
            elif v is None: v=0
            c=ws.cell(r,1+m,v); c.font=F(); c.border=BOX; c.alignment=Alignment(horizontal='center')
            if v==0: c.fill=RED
    r+=3
ws.cell(r,1,'회기 목록').font=F(bold=True); table(ws,T['회기'],r+1); autow(ws,maxw=14)

# ---------- 법률안 ----------
ws=sheet('법률안'); title(ws,'법률안 처리 현황',f'22대는 {fmt(CUT)} 기준(개원 후 {DAYS}일), 21대는 같은 {DAYS}일째인 {fmt(C21)} 시점과 최종치')
keys=['접수','계류','처리','가결','대안반영','철회','폐기','부결']
hdr=['구분','22대 현재','21대 같은 시점','21대 최종']
for j,h in enumerate(hdr): c=ws.cell(4,1+j,h); c.font=F(bold=True); c.fill=HEAD
lab={'계류':'계류(21대 최종은 임기만료폐기)','가결':'본회의 가결(원안·수정)','대안반영':'대안·수정안 반영폐기'}
for i,k in enumerate(keys,5):
    ws.cell(i,1,lab.get(k,k)).font=F()
    for j,src in enumerate(['bill22','bill21same','bill21final']): c=ws.cell(i,2+j,R[src][k]); c.number_format='#,##0'; c.font=F()
rr=5+len(keys)
for lbl,num in [('계류율',6),('처리율',7),('가결률',8)]:
    ws.cell(rr,1,lbl).font=F(bold=True)
    for j in range(3): c=ws.cell(rr,2+j,f'={L(2+j)}{num}/{L(2+j)}5'); c.number_format='0.0%'; c.font=F(bold=True)
    rr+=1
ws.cell(rr,1,'반영률(가결+반영)').font=F(bold=True)
for j in range(3): c=ws.cell(rr,2+j,f'=({L(2+j)}8+{L(2+j)}9)/{L(2+j)}5'); c.number_format='0.0%'; c.font=F(bold=True)
rr+=3; ws.cell(rr,1,'22대 계류 법안의 단계').font=F(bold=True)
st=pd.DataFrame([(k,v) for k,v in R['bill22_stage'].items()],columns=['단계','건수']); st['단계']=st['단계'].replace({'본회의 부의 대기':'소관위 통과 후 대안 처리 대기'})
rr=table(ws,st,rr+1)+1; ws.cell(rr,1,'소관위 계류 중 한 번도 상정 안 됨').font=F(); ws.cell(rr,2,R['bill22_age']['미상정']).number_format='#,##0'
ws.cell(rr+1,1,'발의 1년 초과 계류').font=F(); ws.cell(rr+1,2,R['bill22_age']['일년초과']).number_format='#,##0'
ws.cell(rr+2,1,'발의 2년 초과 계류').font=F(); ws.cell(rr+2,2,R['bill22_age']['이년초과']).number_format='#,##0'
rr+=5; ws.cell(rr,1,'22대 제안자별').font=F(bold=True); rr=table(ws,T['법률안_제안자별'],rr+1,pct_cols=('계류율(%)','반영률(%)'))+3
ws.cell(rr,1,'22대 소관위원회별 (계류율 높은 순)').font=F(bold=True); table(ws,T['법률안_위원회별'],rr+1,pct_cols=('계류율(%)','반영률(%)'))
ws.column_dimensions['A'].width=44
for c in 'BCDEFG': ws.column_dimensions[c].width=15
ws=sheet('법사위·본회의 대기'); title(ws,f'법사위 체계·자구 심사 대기 대안({R["b304"]["건수"]}건)과 본회의 부의 후 미표결 법안({R["b312"]["건수"]}건), {fmt(CUT)} 기준','국회법 제86조③: 법사위가 이유 없이 회부 후 60일 내 심사를 마치지 않으면 소관 위원장이 본회의 부의 요구 가능')
r=table(ws,T['법사위대기_대안'],4)+3; ws.cell(r,1,'본회의 부의 후 미표결 법안. 대기일은 법사위 처리일(법사위 소관 법안은 소관위 처리일)부터 기준일까지').font=F(bold=True); table(ws,T['본회의부의대기'],r+1); autow(ws,maxw=60)

# ---------- 세비 ----------
ws=sheet('세비'); title(ws,'국회의원 수당 등 연액 (2017~2026)','출처: 연도별 국회의원 수당 지급기준표. 2021·2022년 인상분은 코로나19 의연금으로 모금(각주). 특별활동비=회기 중 1일 31,360원')
sb=T['세비'].copy(); cols=['연도','일반수당','관리업무수당','정액급식비','정근수당','명절휴가비','입법활동비','특별활동비']
for j,h in enumerate(cols+['연액 합계','전년 대비 증감','특별활동비 비중']): c=ws.cell(4,1+j,h); c.font=F(bold=True); c.fill=HEAD; c.alignment=Alignment(wrap_text=True,horizontal='center')
for i,row in enumerate(sb[cols].itertuples(index=False),5):
    for j,v in enumerate(row):
        c=ws.cell(i,1+j,str(v) if j==0 else int(v)); c.font=F(color='0000FF' if j else '000000'); c.number_format='#,##0'; c.border=BOX
    ws.cell(i,9,f'=SUM(B{i}:H{i})').number_format='#,##0'
    ws.cell(i,10,'' if i==5 else f'=I{i}-I{i-1}').number_format='#,##0;(#,##0);-'
    c=ws.cell(i,11,f'=H{i}/I{i}'); c.number_format='0.0%'
    for k in (9,10,11): ws.cell(i,k).font=F(); ws.cell(i,k).border=BOX
last=4+len(sb); r=last+2
ws.cell(r,1,'특별활동비 1일 단가(원)').font=F(); ws.cell(r,2,31360).font=F(color='0000FF'); ws.cell(r,2).number_format='#,##0'
ws.cell(r,3,'출처: 2026년도 국회의원 수당 등 지급기준(300일 기준)').font=F(size=9,color='595959')
ws.cell(r+1,1,'1년 특별활동비 전액(원)').font=F(); ws.cell(r+1,2,'=B{0}*300'.format(r)).number_format='#,##0'
ws.cell(r+2,1,'22대 본회의 무단결석(건)').font=F(); ws.cell(r+2,2,"='본회의 출결'!B7").number_format='#,##0'
ws.cell(r+3,1,'무단결석 전부 감액 시 총액(원)').font=F(bold=True); c=ws.cell(r+3,2,f'=B{r}*B{r+2}'); c.number_format='#,##0'; c.font=F(bold=True)
ws.column_dimensions['A'].width=30
for j in range(2,12): ws.column_dimensions[L(j)].width=14

# ---------- 본회의 출결 ----------
ws=sheet('본회의 출결'); title(ws,f'22대 본회의 출결 (제{PA["회기"].replace("~","회~제")}회, {PA["기간"]}) — 국회가 공개한 회기까지','출처: 국회 본회의 출결현황(회기별). 연인원=의원×회의일')
pa=R['plen_att']; items=[('회의일',pa['회의일']),('연인원',pa['연인원']),('출석',pa['출석']),('무단결석',pa['결석']),('청가',pa['청가']),('출장',pa['출장']),('결석신고서',pa['결석신고서'])]
for j,h in enumerate(['구분','건수','비율(연인원 대비)']): c=ws.cell(3,1+j,h); c.font=F(bold=True); c.fill=HEAD
for i,(k,v) in enumerate(items,4):
    ws.cell(i,1,k).font=F(); c=ws.cell(i,2,v); c.number_format='#,##0'; c.font=F(color='0000FF')
    if i>=6: c=ws.cell(i,3,f'=B{i}/$B$5'); c.number_format='0.0%'; c.font=F()
assert ws.cell(7,1).value=='무단결석'
ws.cell(12,1,'무단결석 중 집단 불참일 결석').font=F(); c=ws.cell(12,2,pa['집단결석']); c.font=F(color='0000FF'); c.number_format='#,##0'
ws.cell(13,1,'무단결석 중 개인 결석').font=F(); ws.cell(13,2,'=B7-B12').number_format='#,##0'
ws.cell(14,1,'개인 결석률').font=F(); c=ws.cell(14,2,'=B13/B5'); c.number_format='0.0%'
ws.cell(15,1,'집단 불참일 수').font=F(); ws.cell(15,2,pa['집단불참일'])
r=table(ws,T['본회의_정당별'],18)+3; ws.cell(17,1,'정당별').font=F(bold=True)
ws.cell(r,1,'집단 불참일 (같은 정당 소속 의원 50% 이상 무단결석)').font=F(bold=True); bb=T['본회의_집단불참일'].copy(); bb['결석 비율']=(bb['결석 비율']*100).round(1)
table(ws,bb,r+1,pct_cols=('결석 비율',)); autow(ws,maxw=30)
# ---------- 위원회 출결 ----------
ws=sheet('위원회 출결'); title(ws,f'22대 상임위 전체회의 출결 ({CA["기간"]}) — 국회가 공개한 달까지','출처: 국회 상임위원회 출결현황(월별 공개). 소위원회 출결은 공개 대상이 아님(국회법 제49조의3)')
ca=R['cmt_att']; items=[('출결 기록',ca['기록']),('출석',ca['출석']),('무단결석',ca['결석']),('청가',ca['청가']),('출장',ca['출장']),('결석신고서',ca['결석신고서'])]
for j,h in enumerate(['구분','건수','비율']): c=ws.cell(3,1+j,h); c.font=F(bold=True); c.fill=HEAD
for i,(k,v) in enumerate(items,4):
    ws.cell(i,1,k).font=F(); c=ws.cell(i,2,v); c.number_format='#,##0'; c.font=F(color='0000FF')
    if i>=5: c=ws.cell(i,3,f'=B{i}/$B$4'); c.number_format='0.0%'
ws.cell(11,1,'무단결석 중 집단 불참').font=F(); c=ws.cell(11,2,ca['집단결석']); c.font=F(color='0000FF')
ws.cell(12,1,'무단결석 중 개인 결석').font=F(); ws.cell(12,2,'=B6-B11')
ws.cell(13,1,'집단 불참 위원회 회의(정당별 합)').font=F(); ws.cell(13,2,ca['집단불참_회의'])
r=table(ws,T['위원회_출결_위원회별'],17,pct_cols=('출석률(%)','개인결석률(%)'))+3; ws.cell(16,1,'위원회별').font=F(bold=True)
ws.cell(r,1,'정당별').font=F(bold=True); r=table(ws,T['위원회_출결_정당별'],r+1,pct_cols=('출석률(%)','개인결석률(%)'))+3
cb=T['위원회_집단불참'].copy(); cb['결석 비율']=(cb['결석 비율']*100).round(1)
ws.cell(r,1,'집단 불참 위원회 회의 (정당별)').font=F(bold=True); table(ws,cb,r+1,pct_cols=('결석 비율',)); autow(ws,maxw=34)
# ---------- 징계·체포 ----------
ws=sheet('징계안'); title(ws,f'22대 국회의원 징계안 {R["jing"]["건수"]}건 (처리 {R["jing"]["처리"]}건)',f'22대 윤리특별위원회 회의록 {R["ethics_meetings"]}건. 정당은 출결 기록상 소속 기준')
r=table(ws,T['징계안'],4)+2
ct=pd.crosstab(T['징계안']['발의정당'],T['징계안']['대상정당']).reset_index().rename(columns={'발의정당':'발의 정당 \\ 대상 정당'})
ws.cell(r,1,'발의 정당 × 대상 정당').font=F(bold=True); table(ws,ct,r+1); autow(ws,maxw=30)
ws=sheet('체포동의안'); title(ws,'22대 체포동의안','국회법 제26조②: 보고 후 24~72시간 내 표결, 미표결 시 이후 최초 본회의 표결(무기명)')
table(ws,T['체포동의안'],4); autow(ws,maxw=30)
# ---------- 요약 (first) ----------
ws=wb.create_sheet('요약',1); ws.sheet_view.showGridLines=False; title(ws,'핵심 수치 요약','파란 글씨=원자료 입력값, 검은 글씨=다른 시트에서 계산한 값')
rows=[('구분','22대','21대(재계산)','비고'),
('전체회의 월 2회 준수율(위원회·월)',f"={refs22['전체_준수율']}",f"={refs21['전체_준수율']}",'국감·국조 기간, 원구성 공백 제외'),
('전체회의 0회 위원회·월',f"={refs22['전체_0회']}",f"={refs21['전체_0회']}",''),
('법안소위 월 3회 준수율(소위·월)',f"={refs22['소위_준수율']}",f"={refs21['소위_준수율']}",'국회법 제57조⑥, 소위원회 단위'),
('법안소위 0회 비율(소위·월)',f"={refs22['소위_0회율']}",f"={refs21['소위_0회율']}",''),
('법안소위 월 3회 준수율(위원회 합산)',R['m22']['위원회합산_소위준수율']/100,R['m21']['위원회합산_소위준수율']/100,'공식 통계 방식(안건조정위 제외)'),
('법률안 계류율','=법률안!B13','=법률안!C13',f'21대는 같은 {DAYS}일째 시점'),
('법률안 반영률','=법률안!B16','=법률안!C16',''),
('본회의 출석률',"='본회의 출결'!C6",'',f"출결 기준일 {fmt(PA['기간'].split('~')[1])}(공개분)"),
('위원회 출석률',"='위원회 출결'!C5",'',f"출결 기준일 {fmt(CA['기간'].split('~')[1])}(공개분)"),
('2026년 세비(원)','=세비!I14','=세비!I12','21대 열 2024년'),
('무단결석 전부 감액 시 총액(원)','=세비!B19','',f'본회의, {PA["기간"]}'),
('징계안 제출/처리',f"{R['jing']['건수']}건 / {R['jing']['처리']}건",'53건 / 1건 가결',f"22대 윤리특위 회의 {R['ethics_meetings']}회"),
('체포동의안',f"{R['arrest_n']}건("+', '.join(f'{k} {v}' for k,v in R['arrest'].items())+')','9건(가결 5, 부결 4)','')]
for i,row in enumerate(rows):
    for j,v in enumerate(row):
        c=ws.cell(4+i,1+j,v); c.font=F(bold=(i==0)); c.border=BOX
        if i==0: c.fill=HEAD
        if i in (1,3,4,5,6,7,8,9) and j in (1,2): c.number_format='0.0%'
        if i in (2,) and j in (1,2): c.number_format='#,##0'
        if i in (10,11) and j in (1,2): c.number_format='#,##0'
for i in (5,): 
    for j in (1,2): ws.cell(4+i,1+j).font=F(color='0000FF')
for c,w in zip('ABCD',[38,20,20,40]): ws.column_dimensions[c].width=w
wb.save(os.path.join(OUT,'site','22대_일하는국회_분석자료.xlsx')); print('saved')
