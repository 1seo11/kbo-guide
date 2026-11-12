package com.daelim.kbo;
import com.daelim.kbo.manager.*;
import java.util.*;
import org.junit.jupiter.api.Test;
import static org.assertj.core.api.Assertions.*;
import static com.daelim.kbo.manager.ManagerCatalog.*;
import static com.daelim.kbo.manager.ManagerEngine.*;

class ManagerMarketTests {
    Player p(String id,int slot,long salary,double rating){return new Player(id,2026,id,slot<9?"batter":slot<14?"starter":"reliever",slot<9?SLOTS.get(slot):"투수","LG",salary,rating,null);}
    State state(){var s=new State();s.season=2026;s.turn=1;s.round=1;for(int club=0;club<10;club++){var players=new ArrayList<Player>();for(int slot=0;slot<18;slot++)players.add(p(club+"-"+slot,slot,100_000_000,50));s.clubs.add(new Club("팀"+club,players));}s.marketPlayers=new ArrayList<>(List.of(p("FA",9,200_000_000,60)));s.peakPayroll=cost(s.clubs.getFirst().roster);return s;}
    @Test void faChangesNextStarterAndHistoryAndKeepsPeakPayroll(){
        var s=state();s.turn=5;
        ManagerMarket.execute(s,5,0,9,-1,"FA","starter");
        assertThat(s.clubs.getFirst().roster.get(9).id()).isEqualTo("FA");assertThat(s.transferSpent).isEqualTo(10_000_000);assertThat(s.peakPayroll).isEqualTo(1_900_000_000);assertThat(s.transfers).hasSize(1);
        advance(s,42,Tactic.BALANCED);assertThat(s.games.stream().filter(g->g.home()==0||g.away()==0).findFirst().orElseThrow().starter()).isEqualTo("FA");
        s.marketPlayers.add(p("CHEAP",9,30_000_000,40));ManagerMarket.execute(s,s.turn,1,9,-1,"CHEAP","starter");assertThat(s.peakPayroll).isEqualTo(1_900_000_000);
    }
    @Test void tradeSwapsBothRostersAndPricesSkillDifference(){
        var s=state();var target=p("STAR",9,200_000_000,60);s.clubs.get(1).roster.set(9,target);
        ManagerMarket.execute(s,1,0,9,1,"STAR","starter");assertThat(s.clubs.get(0).roster.get(9)).isEqualTo(target);assertThat(s.clubs.get(1).roster.get(9).id()).isEqualTo("0-9");assertThat(s.transferSpent).isEqualTo(120_000_000);assertThat(s.clubs).allSatisfy(c->assertThat(c.roster).hasSize(18));
        assertThatThrownBy(()->ManagerMarket.execute(s,1,0,9,1,"STAR","starter")).hasMessageContaining("상태가 변경");
    }
    @Test void rejectsClosedMarketUnknownPlayerBudgetAndFundsWithoutMutation(){
        var s=state();s.round=0;assertThatThrownBy(()->ManagerMarket.execute(s,1,0,9,-1,"FA","starter")).hasMessageContaining("첫 경기");
        s.round=28;assertThatThrownBy(()->ManagerMarket.execute(s,1,0,9,-1,"FA","starter")).hasMessageContaining("마감");
        s.round=1;s.phase="POSTSEASON";assertThatThrownBy(()->ManagerMarket.execute(s,1,0,9,-1,"FA","starter")).hasMessageContaining("마감");s.phase="REGULAR";
        assertThatThrownBy(()->ManagerMarket.execute(s,1,0,9,-1,"UNKNOWN","starter")).hasMessageContaining("영입할 수 없는");
        s.marketPlayers.add(p("EXPENSIVE",9,BUDGET,80));assertThatThrownBy(()->ManagerMarket.execute(s,1,0,9,-1,"EXPENSIVE","starter")).hasMessageContaining("연봉");
        s.transferSpent=ManagerMarket.FUNDS;assertThatThrownBy(()->ManagerMarket.execute(s,1,0,9,-1,"FA","starter")).hasMessageContaining("자금 부족");assertThat(s.transfers).isEmpty();assertThat(s.clubs.getFirst().roster.get(9).id()).isEqualTo("0-9");
    }
    @Test void faExcludesRosteredPlayersAndFourMoveLimitIsEnforced(){
        var s=state();s.marketPlayers.add(s.clubs.get(2).roster.get(9));assertThat(ManagerMarket.offers(s,9,-1)).extracting(ManagerMarket.Offer::playerId).containsExactly("FA");
        for(int i=0;i<4;i++){String id="NEW"+i;s.marketPlayers.add(p(id,9,100_000_000,50));ManagerMarket.execute(s,1,i,9,-1,id,"starter");}
        assertThatThrownBy(()->ManagerMarket.execute(s,1,4,9,-1,"FA","starter")).hasMessageContaining("4회");
    }
    @Test void aiRefusesDuplicatePositionMismatchAndSalaryOverflow(){
        var s=state();s.clubs.get(1).roster.set(10,s.clubs.getFirst().roster.get(9));assertThat(ManagerMarket.offers(s,9,1)).allSatisfy(o->assertThat(o.blocked()).contains("이미 등록"));
        s=state();s.clubs.get(1).roster.set(8,p("CATCHER",0,100_000_000,50));var offer=ManagerMarket.offers(s,8,1).stream().filter(o->o.playerId().equals("1-0")).findFirst().orElseThrow();assertThat(offer.blocked()).contains("포지션");
        s=state();s.clubs.get(0).roster.set(9,p("OUT",9,1_000_000_000,50));for(int i=0;i<18;i++)s.clubs.get(1).roster.set(i,p("HIGH"+i,i,330_000_000,50));assertThat(ManagerMarket.offers(s,9,1)).allSatisfy(o->assertThat(o.blocked()).contains("상대 구단 연봉"));
    }
    @Test void finalEfficiencyChargesPeakAndFees(){
        var s=state();s.phase="POSTSEASON";s.stageIndex=3;s.challenger=0;s.defender=1;s.challengerWins=3;s.defenderWins=3;s.clubs.get(0).wins=18;s.peakPayroll=5_000_000_000L;s.transferSpent=500_000_000;
        advance(s,12,Tactic.BALANCED);assertThat(s.phase).isEqualTo("COMPLETE");assertThat(s.efficiencyPoints).isEqualTo(83);
    }
}
