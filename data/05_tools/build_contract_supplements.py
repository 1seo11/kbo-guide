"""Curated, season-specific contract facts from reviewed source pages."""
from assign_value_cohorts import DATA,read,write
def main():
    players=read(DATA/'02_players/player_seasons.csv');rows=[]
    def add(year,name,team,url,salary='',bonus='',option='',transfer='',category='foreign',note=''):
        ps=[r for r in players if r['season']==str(year) and r['season_name']==name and team in r['teams'].split('|')]
        assert len(ps)==1,(year,name);p=ps[0]
        rows.append({'player_id':p['player_id'],'season':year,'name':name,'team':team,'category':category,'salary_amount':salary,'salary_currency':'USD' if salary!='' else '',
            'signing_bonus_amount':bonus,'option_amount':option,'transfer_fee_amount':transfer,'salary_type':'remaining_season_salary' if salary!='' else '',
            'source_url':url,'source_kind':'club_announcement_reported_by_media','note':note})
    photo='https://www.koreabaseball.com/MediaNews/News/KboPhoto/View.aspx?bdSe='
    preview='https://www.koreabaseball.com/MediaNews/News/Preview/View.aspx?bdSe='
    add(2024,'앤더슨','SK','https://www.yna.co.kr/view/AKR20240430162500007',570000)
    add(2024,'디아즈','SS','https://www.imaeil.com/page/view/2024081416271869844',50000,option=20000,transfer=100000)
    add(2024,'요키시','NC',preview+'57616',note='10만 달러 총액은 연봉 분리 불명확하여 미반영')
    add(2024,'발라조빅','OB',photo+'463212',note='25만 달러 총액은 연봉 분리 미확인')
    add(2024,'제러드','OB','https://news.mt.co.kr/mtview.php?no=202407240030778547O')
    add(2024,'바리아','HH',photo+'444898',480000,70000)
    add(2024,'라우어','HT',photo+'455572',300000,50000)
    add(2024,'에르난데스','LG','https://www.edaily.co.kr/News/Read?mediaCodeNo=258&newsId=01207046638956488',440000)
    add(2024,'카데나스','SS','https://mobile.newsis.com/view/NISX20240710_0002806093')
    add(2025,'감보아','LT',photo+'485724',300000,option=30000,transfer=100000)
    add(2025,'가라비토','SS',photo+'492878',356666,transfer=200000)
    add(2025,'벨라스케즈','LT',preview+'59844',330000)
    add(2025,'스티븐슨','KT',photo+'500706',200000)
    add(2025,'패트릭','KT',photo+'497586',note='기사 연봉277000과 현재 프로필274000 불일치; 금액 보류')
    add(2025,'톨허스트','LG',photo+'506765')
    add(2025,'메르세데스','WO','https://m.heroesbaseball.co.kr/story/heroesNews/view.do?num=22273',note='공식 총액280000은 이적료 포함; 연봉 분리 불가')
    add(2025,'알칸타라','WO','https://sports.news.nate.com/view/20250519n22181',250000,option=150000)
    kbs='https://www.youtube.com/watch?v=AAfgKRAsN58'
    for name,team in [('잭로그','OB'),('블레인','NC'),('로건','KT'),('세베리노','OB'),('해치','SK'),('아빌라','SK')]:
        add(2026,name,team,kbs,note='KBS N SPORTS 2026-09-08 외국인 선수별 팀 명단 설명란 확인')
    add(2026,'로젠버그','WO','https://www.yna.co.kr/amp/view/AKR20260528113900007',note='단기 계약 연장 포함; 총액을 시즌 연봉으로 합산하지 않음')
    add(2026,'대니엘','KT',preview+'62022')
    add(2026,'벤자민','OB','https://www.yna.co.kr/view/AKR20260708147000007')
    add(2026,'페덱','SS',preview+'61792',note='총액473333은 연봉 분리 미확인')
    add(2026,'리오스','LG','https://web3.newspim.com/news/view/20260603000138',350000,option=100000)
    add(2026,'카라스코','LG',photo+'542623',360000)
    # CSV registration spelling differs from article spelling; UUID matched to reviewed profile.
    matches=[r for r in players if r['season']=='2026' and r['teams']=='HH' and r['season_name'].startswith('짐머')];assert len(matches)==1
    add(2026,matches[0]['season_name'],'HH','https://web1.koreabaseball.com/MediaNews/News/Preview/View.aspx?bdSe=61894',300000,70000,70000)
    add(2026,'히우라','WO','https://heroesbaseball.co.kr/files/times.1/2026/06/05/a11979f9-16f1-468e-bddc-a75a6f7058fb.pdf',note='구단 웹진 공식 영입 확인; 총액500000의 연봉 분리 보류')
    add(2026,'시라카와','HT','https://m.newspim.com/news/view/20260529001159',category='asia_quota',note='2024외국인과2026아시아쿼터 구분. 확정 영입 후 감독 인터뷰')
    for r in rows:
        if 'youtube.com' in r['source_url']:r['source_kind']='broadcaster_original_team_roster_description'
        elif 'heroesbaseball.co.kr' in r['source_url']:r['source_kind']='official_club_publication'
        elif 'koreabaseball.com' in r['source_url']:r['source_kind']='KBO_hosted_news_or_preview'
    write(DATA/'02_players/contract_supplement_evidence.csv',rows);print('Supplement evidence',len(rows))
if __name__=='__main__':main()
