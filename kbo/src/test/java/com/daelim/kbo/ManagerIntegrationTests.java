package com.daelim.kbo;

import com.daelim.kbo.manager.*;
import com.daelim.kbo.member.*;
import java.util.*;
import java.util.concurrent.*;
import org.junit.jupiter.api.*;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;
import org.springframework.web.context.WebApplicationContext;
import static org.assertj.core.api.Assertions.*;
import static org.springframework.security.test.web.servlet.setup.SecurityMockMvcConfigurers.springSecurity;
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.*;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

@SpringBootTest(properties="spring.datasource.url=jdbc:h2:mem:manager-test;DB_CLOSE_DELAY=-1")
class ManagerIntegrationTests {
    @Autowired ManagerCatalog catalog;
    @Autowired ManagerService service;
    @Autowired MemberRepository members;
    @Autowired MemberService memberService;
    @Autowired org.springframework.security.crypto.password.PasswordEncoder passwords;
    @Autowired ManagerSeasonRepository seasons;
    @Autowired WebApplicationContext context;
    MockMvc mvc;String owner,other;int year;
    @BeforeEach void setup(){
        mvc=MockMvcBuilders.webAppContextSetup(context).apply(springSecurity()).build();
        owner="manager"+UUID.randomUUID();other="other"+UUID.randomUUID();
        members.save(new Member(owner,"unused","감독","manager@example.com"));
        members.save(new Member(other,"unused","타인","other@example.com"));year=catalog.seasons().getFirst();
    }
    List<String> ids(){return catalog.suggest(year,42).stream().map(ManagerCatalog.Player::id).toList();}
    @Test void marketPersistsAndConcurrentContractsOnlyApplyOnce() throws Exception {
        UUID id=(UUID)service.create(owner,year,"이적 구단",ids()).get("id");
        service.advance(owner,id,0,ManagerEngine.Tactic.BALANCED);
        var state=(ManagerEngine.State)service.current(owner).get("state");
        ManagerMarket.Offer found=null;
        for(int slot=0;slot<18&&found==null;slot++)found=ManagerMarket.offers(state,slot,-1).stream().filter(o->o.blocked().isEmpty()).findFirst().orElse(null);
        assertThat(found).isNotNull();final var offer=found;
        mvc.perform(get("/api/v1/manager/seasons/"+id+"/market").param("slot","0").param("sourceClub","-1").with(user(other))).andExpect(status().isNotFound());
        mvc.perform(post("/api/v1/manager/seasons/"+id+"/transfers").with(user(owner)).contentType("application/json").content("{}")).andExpect(status().isForbidden());
        try(var executor=Executors.newFixedThreadPool(2)){
            Callable<Boolean> job=()->{try{service.transfer(owner,id,1,0,offer.slot(),-1,offer.playerId(),offer.role());return true;}catch(IllegalArgumentException e){return false;}};
            int success=0;for(var f:executor.invokeAll(List.of(job,job)))if(f.get())success++;assertThat(success).isEqualTo(1);
        }
        var restored=(ManagerEngine.State)service.current(owner).get("state");assertThat(restored.transfers).hasSize(1);assertThat(restored.transferSpent).isEqualTo(offer.fee());assertThat(restored.clubs.getFirst().roster.get(offer.slot()).id()).isEqualTo(offer.playerId());
        assertThat(restored.games).hasSize(5);assertThat(restored.turn).isEqualTo(1);
    }
    @Test void catalogRosterValidationAndAccessControl() throws Exception {
        mvc.perform(get("/manager.html")).andExpect(status().isOk());
        mvc.perform(get("/api/v1/manager/catalog")).andExpect(status().isOk()).andExpect(jsonPath("$.players").isNotEmpty());
        mvc.perform(get("/api/v1/manager/current")).andExpect(status().isUnauthorized());
        mvc.perform(post("/api/v1/manager/seasons").with(user(owner)).contentType("application/json").content("{}")).andExpect(status().isForbidden());
        mvc.perform(post("/api/v1/manager/seasons").with(user(owner)).with(csrf()).contentType("application/json").content("{}")).andExpect(status().isBadRequest());
        for(int seed=0;seed<20;seed++)assertThat(ManagerCatalog.cost(catalog.suggest(year,seed))).isLessThanOrEqualTo(ManagerCatalog.BUDGET);
        var duplicate=new ArrayList<>(ids());duplicate.set(1,duplicate.getFirst());
        assertThatThrownBy(()->catalog.validate(year,duplicate)).isInstanceOf(IllegalArgumentException.class);
        var wrong=new ArrayList<>(ids());Collections.swap(wrong,0,9);
        assertThatThrownBy(()->catalog.validate(year,wrong)).isInstanceOf(IllegalArgumentException.class);
        var unknown=new ArrayList<>(ids());unknown.set(0,UUID.randomUUID().toString());
        assertThatThrownBy(()->catalog.validate(year,unknown)).isInstanceOf(IllegalArgumentException.class);
        var game=service.create(owner,year,"우리 팀",ids());var id=(UUID)game.get("id");
        mvc.perform(post("/api/v1/manager/seasons/"+id+"/advance").with(user(other)).with(csrf()).contentType("application/json").content("{\"expectedTurn\":0,\"tactic\":\"BALANCED\"}")).andExpect(status().isNotFound());
        assertThatThrownBy(()->service.create(owner,year,"중복 시즌",ids())).isInstanceOf(IllegalArgumentException.class);
    }
    @Test void completeSeasonPersistsBalancedSchedulePostseasonAndComputedRanking(){
        var first=service.create(owner,year,"끝까지 가는 팀",ids());var id=(UUID)first.get("id");
        Map<String,Object> view=first;
        for(int turn=0;turn<36;turn++)view=service.advance(owner,id,turn,ManagerEngine.Tactic.BALANCED);
        var s=(ManagerEngine.State)view.get("state");
        assertThat(s.phase).isEqualTo("POSTSEASON");assertThat(s.games).hasSize(180);
        for(var c:s.clubs)assertThat(c.wins+c.losses).isEqualTo(36);
        assertThat(s.clubs.stream().mapToInt(c->c.wins).sum()).isEqualTo(180);
        for(int a=0;a<10;a++)for(int b=a+1;b<10;b++){
            int x=a,y=b;
            assertThat(s.games.stream().filter(g->g.home()==x&&g.away()==y).count()).isEqualTo(2);
            assertThat(s.games.stream().filter(g->g.home()==y&&g.away()==x).count()).isEqualTo(2);
        }
        while(!s.phase.equals("COMPLETE")){assertThat(s.turn).isLessThan(56);view=service.advance(owner,id,s.turn,ManagerEngine.Tactic.BULLPEN);s=(ManagerEngine.State)view.get("state");}
        assertThat(s.champion).isBetween(0,9);assertThat(s.score).isEqualTo(s.leaguePoints+s.postseasonPoints+s.efficiencyPoints);
        assertThat(s.score).isBetween(0,10000);
        var restored=(ManagerEngine.State)service.current(owner).get("state");assertThat(restored.score).isEqualTo(s.score);assertThat(restored.games).hasSameSizeAs(s.games);
        assertThat(service.ranking(year)).anyMatch(r->r.get("team").equals("끝까지 가는 팀")&&r.get("score").equals(restored.score));
        int completedTurn=s.turn;assertThatThrownBy(()->service.advance(owner,id,completedTurn,ManagerEngine.Tactic.ATTACK)).isInstanceOf(IllegalArgumentException.class);
        assertThat(service.create(owner,year,"새 시즌",ids())).containsKey("id");
    }
    @Test void concurrentAdvanceOnlyPlaysOnce() throws Exception {
        UUID id=(UUID)service.create(owner,year,"동시 요청",ids()).get("id");
        try(var executor=Executors.newFixedThreadPool(2)){
            Callable<Boolean> job=()->{try{service.advance(owner,id,0,ManagerEngine.Tactic.ATTACK);return true;}catch(IllegalArgumentException e){return false;}};
            var results=executor.invokeAll(List.of(job,job));int success=0;for(var result:results)if(result.get())success++;
            assertThat(success).isEqualTo(1);
        }
        var s=(ManagerEngine.State)service.current(owner).get("state");assertThat(s.turn).isEqualTo(1);assertThat(s.games).hasSize(5);
    }
    @Test void withdrawingAccountAlsoRemovesItsSeason(){
        var member=members.findByUsername(owner).orElseThrow();member.changePassword(passwords.encode("ManagerTest123!"));members.saveAndFlush(member);
        UUID id=(UUID)service.create(owner,year,"탈퇴 테스트",ids()).get("id");
        memberService.withdraw(owner,"ManagerTest123!");
        assertThat(members.findByUsername(owner)).isEmpty();assertThat(seasons.existsById(id)).isFalse();
    }
    @Test void budgetAndHttpRoundTrip() throws Exception {
        var expensive=new ArrayList<ManagerCatalog.Player>();var used=new HashSet<String>();
        for(int i=0;i<18;i++){int slot=i;var p=catalog.players(year).stream().filter(x->ManagerCatalog.fits(x,slot)&&!used.contains(x.id())).max(Comparator.comparingLong(ManagerCatalog.Player::salary)).orElseThrow();expensive.add(p);used.add(p.id());}
        assertThat(ManagerCatalog.cost(expensive)).isGreaterThan(ManagerCatalog.BUDGET);
        assertThatThrownBy(()->catalog.validate(year,expensive.stream().map(ManagerCatalog.Player::id).toList())).isInstanceOf(IllegalArgumentException.class).hasMessageContaining("예산");
        var json=tools.jackson.databind.json.JsonMapper.builder().build();
        String body=json.writeValueAsString(Map.of("season",year,"teamName","API 구단","players",ids()));
        var response=mvc.perform(post("/api/v1/manager/seasons").with(user(owner)).with(csrf()).contentType("application/json").content(body)).andExpect(status().isCreated()).andExpect(jsonPath("$.state.turn").value(0)).andExpect(jsonPath("$.seed").doesNotExist()).andReturn();
        String id=json.readTree(response.getResponse().getContentAsString()).get("id").asString();
        mvc.perform(post("/api/v1/manager/seasons/"+id+"/advance").with(user(owner)).with(csrf()).contentType("application/json").content("{\"expectedTurn\":0,\"tactic\":\"ATTACK\"}")).andExpect(status().isOk()).andExpect(jsonPath("$.state.turn").value(1));
        mvc.perform(get("/api/v1/manager/current").with(user(owner))).andExpect(status().isOk()).andExpect(jsonPath("$.state.turn").value(1));
    }
}
