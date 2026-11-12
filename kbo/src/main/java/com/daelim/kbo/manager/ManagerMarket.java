package com.daelim.kbo.manager;
import java.util.*;
import static com.daelim.kbo.manager.ManagerCatalog.*;
import static com.daelim.kbo.manager.ManagerEngine.*;

/** Game-only free agency and one-for-one trades, priced entirely on the server. */
public final class ManagerMarket {
    public static final long FUNDS=1_000_000_000L;
    public record Offer(int slot,int sourceClub,String playerId,String role,String name,double rating,long salary,long fee,long resultingPayroll,String partner,String blocked) {}
    private ManagerMarket() {}
    public static String closed(State s){
        if(!s.phase.equals("REGULAR")||s.round>27)return "이적 시장이 마감되었습니다. 정규시즌 27경기까지 이용 가능합니다.";
        if(s.round<1)return "첫 경기를 마치면 이적 시장이 열립니다.";
        if(s.transfers.size()>=4)return "시즌 영입 한도 4회를 모두 사용했습니다.";
        return "";
    }
    public static List<Offer> offers(State s,int slot,int source){
        if(slot<0||slot>=18||source< -1||source==0||source>=s.clubs.size())throw new IllegalArgumentException("교체 슬롯과 상대 구단을 확인하세요.");
        var mine=s.clubs.getFirst().roster;var outgoing=mine.get(slot);
        var occupied=new HashSet<String>();s.clubs.forEach(c->c.roster.forEach(p->occupied.add(p.id())));
        List<Player> pool=source==-1?s.marketPlayers.stream().filter(p->!occupied.contains(p.id())).toList():s.clubs.get(source).roster;
        var result=new ArrayList<Offer>();
        for(var p:pool){
            if(!fits(p,slot)||mine.stream().anyMatch(x->x.id().equals(p.id())))continue;
            long fee=source==-1?Math.round(p.salary()*0.05):Math.round(p.salary()*0.1+Math.max(0,p.rating()-outgoing.rating())*10_000_000);
            long payroll=cost(mine)-outgoing.salary()+p.salary();String blocked=closed(s);
            if(blocked.isEmpty()&&payroll>BUDGET)blocked="우리 팀 연봉 60억 초과";
            if(blocked.isEmpty()&&s.transferSpent+fee>FUNDS)blocked="영입 자금 부족";
            if(source!=-1){
                var other=s.clubs.get(source).roster;int otherSlot=other.indexOf(p);
                if(blocked.isEmpty()&&!fits(outgoing,otherSlot))blocked="상대 구단의 수비 포지션 불일치";
                if(blocked.isEmpty()&&other.stream().anyMatch(x->x.id().equals(outgoing.id())))blocked="상대 구단에 이미 등록된 선수";
                if(blocked.isEmpty()&&cost(other)-p.salary()+outgoing.salary()>BUDGET)blocked="상대 구단 연봉 60억 초과";
            }
            result.add(new Offer(slot,source,p.id(),p.role(),p.name(),p.rating(),p.salary(),fee,payroll,source==-1?"FA 시장":s.clubs.get(source).name,blocked));
        }
        return result.stream().sorted(Comparator.comparingDouble(Offer::rating).reversed()).toList();
    }
    public static void execute(State s,int expectedTurn,int expectedMoves,int slot,int source,String playerId,String role){
        if(s.turn!=expectedTurn||s.transfers.size()!=expectedMoves)throw new IllegalArgumentException("시즌 상태가 변경되었습니다. 새로고침 후 다시 선택하세요.");
        String closed=closed(s);if(!closed.isEmpty())throw new IllegalArgumentException(closed);
        var offer=offers(s,slot,source).stream().filter(o->o.playerId.equals(playerId)&&o.role.equals(role)).findFirst().orElseThrow(()->new IllegalArgumentException("현재 영입할 수 없는 선수입니다."));
        if(!offer.blocked.isEmpty())throw new IllegalArgumentException(offer.blocked);
        var pool=source==-1?s.marketPlayers:s.clubs.get(source).roster;
        var incoming=pool.stream().filter(p->p.id().equals(playerId)&&p.role().equals(role)).findFirst().orElseThrow();
        var mine=new ArrayList<>(s.clubs.getFirst().roster);var outgoing=mine.set(slot,incoming);
        s.peakPayroll=Math.max(s.peakPayroll,Math.max(cost(s.clubs.getFirst().roster),offer.resultingPayroll));
        if(source!=-1){var other=new ArrayList<>(s.clubs.get(source).roster);other.set(other.indexOf(incoming),outgoing);s.clubs.get(source).roster=List.copyOf(other);}
        s.clubs.getFirst().roster=List.copyOf(mine);s.transferSpent+=offer.fee;
        s.transfers.add(new Transfer(s.round,source==-1?"FA":"TRADE",outgoing.name(),incoming.name(),offer.partner,offer.fee,offer.resultingPayroll));
    }
}
