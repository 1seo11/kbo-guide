package com.daelim.kbo.manager;

import com.daelim.kbo.common.NotFoundException;
import com.daelim.kbo.member.MemberRepository;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.data.domain.PageRequest;
import tools.jackson.databind.json.JsonMapper;
import java.security.SecureRandom;
import java.time.Instant;
import java.util.*;
import static com.daelim.kbo.manager.ManagerEngine.*;

@Service
@Transactional
public class ManagerService {
    private final ManagerCatalog catalog;
    private final ManagerSeasonRepository seasons;
    private final MemberRepository members;
    private final JsonMapper json=JsonMapper.builder().build();
    private final SecureRandom random=new SecureRandom();
    public ManagerService(ManagerCatalog catalog,ManagerSeasonRepository seasons,MemberRepository members){this.catalog=catalog;this.seasons=seasons;this.members=members;}
    public Map<String,Object> create(String username,int season,String teamName,List<String> ids){
        if(teamName==null||teamName.isBlank()||teamName.strip().length()>24)throw new IllegalArgumentException("팀 이름은 1~24자로 입력하세요.");
        var member=members.findForUpdateByUsername(username).orElseThrow(()->new NotFoundException("회원을 찾을 수 없습니다."));
        if(seasons.existsByOwnerIdAndCompletedFalse(member.getId()))throw new IllegalArgumentException("진행 중인 시즌을 먼저 마쳐 주세요.");
        var roster=catalog.validate(season,ids);long seed=random.nextLong();
        var entity=new ManagerSeason(member,season,teamName.strip(),seed);var s=new State();s.season=season;s.clubs.add(new Club(entity.teamName,roster));
        var names=List.of("서울 스타즈","부산 웨이브","광주 피닉스","대구 라이온하츠","인천 랜더스","대전 이글아이","수원 위저즈","창원 다이노스","고척 히어로즈");
        for(int i=0;i<9;i++)s.clubs.add(new Club(names.get(i),catalog.suggest(season,seed+i)));
        s.rulesVersion=2;s.marketPlayers=catalog.players(season);s.peakPayroll=ManagerCatalog.cost(roster);
        store(entity,s);seasons.save(entity);return view(entity,s);
    }
    @Transactional(readOnly=true)
    public Map<String,Object> current(String username){
        var member=members.findByUsername(username).orElseThrow(()->new NotFoundException("회원을 찾을 수 없습니다."));
        return seasons.findFirstByOwnerIdOrderByCreatedAtDesc(member.getId()).map(e->view(e,read(e))).orElse(Map.of());
    }
    public Map<String,Object> advance(String username,UUID id,int expectedTurn,Tactic tactic){
        if(tactic==null)throw new IllegalArgumentException("경기 전략을 선택하세요.");
        var entity=seasons.ownedForUpdate(id,username).orElseThrow(()->new NotFoundException("시즌을 찾을 수 없습니다."));
        var s=read(entity);
        if(s.turn!=expectedTurn)throw new IllegalArgumentException("다른 요청에서 경기가 진행되었습니다. 새로고침 후 다시 진행하세요.");
        ManagerEngine.advance(s,entity.seed,tactic);store(entity,s);return view(entity,s);
    }
    @Transactional(readOnly=true)
    public List<Map<String,Object>> ranking(int season){
        catalog.players(season);
        return seasons.leaders(season,PageRequest.of(0,100)).stream().map(e->Map.<String,Object>of("team",e.teamName,"manager",e.owner.toView().nickname(),"score",e.score,"finishedAt",e.finishedAt.toString())).toList();
    }
    public Map<String,Object> market(String username,UUID id,int slot,int source){
        var entity=seasons.ownedForUpdate(id,username).orElseThrow(()->new NotFoundException("시즌을 찾을 수 없습니다."));
        var s=read(entity);
        return Map.of("turn",s.turn,"moves",s.transfers.size(),"remaining",ManagerMarket.FUNDS-s.transferSpent,"closed",ManagerMarket.closed(s),"offers",ManagerMarket.offers(s,slot,source));
    }
    public Map<String,Object> transfer(String username,UUID id,int expectedTurn,int expectedMoves,int slot,int source,String playerId,String role){
        var entity=seasons.ownedForUpdate(id,username).orElseThrow(()->new NotFoundException("시즌을 찾을 수 없습니다."));
        var s=read(entity);ManagerMarket.execute(s,expectedTurn,expectedMoves,slot,source,playerId,role);
        store(entity,s);return view(entity,s);
    }
    private State read(ManagerSeason e){
        var s=json.readValue(e.payload,State.class);
        if(s.marketPlayers.isEmpty())s.marketPlayers=catalog.players(s.season);
        s.peakPayroll=Math.max(s.peakPayroll,ManagerCatalog.cost(s.clubs.getFirst().roster));
        return s;
    }
    private void store(ManagerSeason e,State s){e.payload=json.writeValueAsString(s);e.completed=s.phase.equals("COMPLETE");e.score=s.score;if(e.completed)e.finishedAt=Instant.now();}
    private Map<String,Object> view(ManagerSeason e,State s){return Map.of("id",e.id,"state",s,"standings",standings(s),"stage",stage(s),"budget",ManagerCatalog.BUDGET,"salary",ManagerCatalog.cost(s.clubs.get(0).roster));}
}
