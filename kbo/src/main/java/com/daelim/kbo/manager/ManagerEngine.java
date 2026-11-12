package com.daelim.kbo.manager;

import java.util.*;
import static com.daelim.kbo.manager.ManagerCatalog.*;

/** Fantasy rules v1. All randomness and scoring are controlled by the server. */
public final class ManagerEngine {
    private ManagerEngine() {}
    public enum Tactic { BALANCED, ATTACK, BULLPEN }
    public static class Club {
        public String name;
        public List<Player> roster;
        public int wins,losses,runsFor,runsAgainst;
        public Club() {}
        public Club(String name,List<Player> roster){this.name=name;this.roster=roster;}
    }
    public record Game(int turn,String stage,int home,int away,int homeRuns,int awayRuns,String starter,String tactic) {}
    public record Transfer(int round,String type,String outgoing,String incoming,String partner,long fee,long payroll) {}
    public static class State {
        public int rulesVersion=1,season,turn,round,stageIndex=-1,challenger=-1,defender=-1,challengerWins,defenderWins,champion=-1;
        public String phase="REGULAR";
        public List<Club> clubs=new ArrayList<>();
        public List<Game> games=new ArrayList<>();
        public List<Integer> seeds=new ArrayList<>();
        public List<Player> marketPlayers=new ArrayList<>();
        public List<Transfer> transfers=new ArrayList<>();
        public long transferSpent,peakPayroll;
        public int leaguePoints,postseasonPoints,efficiencyPoints,score;
        public State() {}
    }
    public static List<Integer> standings(State s){
        var ids=new ArrayList<Integer>();for(int i=0;i<10;i++)ids.add(i);
        ids.sort(Comparator.<Integer>comparingInt(i->s.clubs.get(i).wins).reversed()
            .thenComparing(Comparator.<Integer>comparingInt(i->s.clubs.get(i).runsFor-s.clubs.get(i).runsAgainst).reversed())
            .thenComparing(Comparator.<Integer>comparingInt(i->s.clubs.get(i).runsFor).reversed()).thenComparingInt(i->i));
        return ids;
    }
    public static String stage(State s){return s.phase.equals("REGULAR")?"정규시즌":s.phase.equals("COMPLETE")?"시즌 종료":List.of("와일드카드","준플레이오프","플레이오프","한국시리즈").get(s.stageIndex);}
    public static List<int[]> fixtures(int round){
        var rotation=new ArrayList<Integer>();for(int i=0;i<10;i++)rotation.add(i);
        for(int i=0;i<round%9;i++)rotation.add(1,rotation.removeLast());
        var pairs=new ArrayList<int[]>();
        for(int i=0;i<5;i++){int a=rotation.get(i),b=rotation.get(9-i);pairs.add((round/9)%2==0?new int[]{a,b}:new int[]{b,a});}
        return pairs;
    }
    public static void advance(State s,long seed,Tactic tactic){
        if(s.phase.equals("COMPLETE"))throw new IllegalArgumentException("이미 종료된 시즌입니다.");
        var rng=new Random(seed+104729L*s.turn);
        if(s.phase.equals("REGULAR")){
            for(var pair:fixtures(s.round))play(s,pair[0],pair[1],rng,tactic,true);
            s.round++;
            if(s.round==36){s.seeds=standings(s);s.phase="POSTSEASON";s.stageIndex=0;s.challenger=s.seeds.get(4);s.defender=s.seeds.get(3);s.defenderWins=1;}
        } else {
            boolean homeDefender=(s.challengerWins+s.defenderWins)%2==0;
            int winner=play(s,homeDefender?s.defender:s.challenger,homeDefender?s.challenger:s.defender,rng,tactic,false);
            if(winner==s.challenger)s.challengerWins++;else s.defenderWins++;
            int target=s.stageIndex==0?2:s.stageIndex==3?4:3;
            if(s.challengerWins>=target||s.defenderWins>=target){
                if(s.stageIndex==3){s.champion=winner;s.phase="COMPLETE";finish(s);}
                else {s.stageIndex++;s.challenger=winner;s.defender=s.seeds.get(3-s.stageIndex);s.challengerWins=0;s.defenderWins=0;}
            }
        }
        s.turn++;
    }
    private static int play(State s,int home,int away,Random rng,Tactic tactic,boolean regular){
        Club a=s.clubs.get(home),b=s.clubs.get(away);
        int ar=poisson(rng,expected(a,b,s.turn,home==0?tactic:Tactic.BALANCED,away==0?tactic:Tactic.BALANCED)+0.15);
        int br=poisson(rng,expected(b,a,s.turn,away==0?tactic:Tactic.BALANCED,home==0?tactic:Tactic.BALANCED));
        // A fantasy extra-inning tiebreaker guarantees a winner.
        if(ar==br){if(rng.nextBoolean())ar++;else br++;}
        int winner=ar>br?home:away;
        if(regular){a.runsFor+=ar;a.runsAgainst+=br;b.runsFor+=br;b.runsAgainst+=ar;if(winner==home){a.wins++;b.losses++;}else{b.wins++;a.losses++;}}
        String starter=home==0||away==0?s.clubs.get(0).roster.get(9+s.turn%5).name():"";
        s.games.add(new Game(s.turn,stage(s),home,away,ar,br,starter,home==0||away==0?tactic.name():"BALANCED"));
        return winner;
    }
    private static double expected(Club attack,Club defense,int turn,Tactic own,Tactic opposing){
        double batting=attack.roster.subList(0,9).stream().mapToDouble(Player::rating).average().orElse(50);
        double starter=defense.roster.get(9+turn%5).rating();
        double bullpen=defense.roster.subList(14,18).stream().mapToDouble(Player::rating).average().orElse(50);
        double pitching=starter*(opposing==Tactic.BULLPEN?0.4:0.7)+bullpen*(opposing==Tactic.BULLPEN?0.6:0.3);
        double rate=4.4*Math.exp((batting-pitching)/55);
        if(own==Tactic.ATTACK)rate+=0.45;
        if(opposing==Tactic.ATTACK)rate+=0.35;
        if(own==Tactic.BULLPEN)rate-=0.2;
        return Math.clamp(rate,1.4,9);
    }
    private static int poisson(Random rng,double mean){int n=0;double p=1,limit=Math.exp(-mean);do{n++;p*=rng.nextDouble();}while(p>limit);return n-1;}
    private static void finish(State s){
        double winRate=s.clubs.get(0).wins/36.0;
        s.leaguePoints=(int)Math.round(6000*winRate);
        int reached=s.games.stream().filter(g->g.home==0||g.away==0).mapToInt(g->switch(g.stage){case "한국시리즈"->1200;case "플레이오프"->800;case "준플레이오프"->400;case "와일드카드"->200;default->0;}).max().orElse(0);
        s.postseasonPoints=s.champion==0?2000:reached;
        long charged=Math.max(s.peakPayroll,cost(s.clubs.get(0).roster))+s.transferSpent;
        s.efficiencyPoints=(int)Math.round(2000*Math.max(0,1-charged/(double)BUDGET)*winRate);
        s.score=s.leaguePoints+s.postseasonPoints+s.efficiencyPoints;
    }
}
