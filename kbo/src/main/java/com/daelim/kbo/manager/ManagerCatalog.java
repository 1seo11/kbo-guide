package com.daelim.kbo.manager;

import com.daelim.kbo.dataset.DatasetService;
import org.springframework.stereotype.Component;
import java.util.*;

@Component
public class ManagerCatalog {
    public static final long BUDGET=6_000_000_000L;
    public static final List<String> SLOTS=List.of("포수","1루수","2루수","3루수","유격수","좌익수","중견수","우익수","지명타자","선발1","선발2","선발3","선발4","선발5","불펜1","불펜2","불펜3","불펜4");
    public record Player(String id,int season,String name,String role,String position,String team,long salary,double rating,String photo) {}
    private final Map<Integer,List<Player>> seasons=new TreeMap<>(Comparator.reverseOrder());
    public ManagerCatalog(DatasetService dataset) {
        for(var r:dataset.managerRows()) {
            try {
                String currency=r.get("salary_currency"),role=r.get("role");
                if(!Set.of("batter","starter","reliever").contains(role)||!Set.of("KRW","USD").contains(currency))continue;
                double salary=Double.parseDouble(r.get("salary_amount"))*(currency.equals("USD")?1400:1);
                double rating=Double.parseDouble(r.get("performance_score"));
                if(!Double.isFinite(salary)||salary<=0||salary>BUDGET||!Double.isFinite(rating))continue;
                int year=Integer.parseInt(r.get("season"));
                String id=r.get("player_id");
                seasons.computeIfAbsent(year,k->new ArrayList<>()).add(new Player(id,year,r.get("season_name"),role,r.get("primary_position"),r.get("teams"),Math.round(salary),Math.clamp(rating,20,90),r.getOrDefault("display_photo_local_path","").isBlank()?null:"/api/v1/dataset/photos/"+id+"/"+year));
            } catch(NumberFormatException ignored) { /* Unknown salary/score is not a free player. */ }
        }
        seasons.replaceAll((year,list)->list.stream().sorted(Comparator.comparingDouble(Player::rating).reversed().thenComparing(Player::id).thenComparing(Player::role)).toList());
    }
    public List<Integer> seasons(){return List.copyOf(seasons.keySet());}
    public List<Player> players(int season){var list=seasons.get(season);if(list==null)throw new IllegalArgumentException("선수 데이터가 없는 시즌입니다.");return list;}
    public static boolean fits(Player p,int slot){return slot<9?p.role.equals("batter")&&(slot==8||p.position.equals(SLOTS.get(slot))):p.role.equals(slot<14?"starter":"reliever");}
    public List<Player> validate(int season,List<String> ids) {
        if(ids==null||ids.size()!=18||new HashSet<>(ids).size()!=18)throw new IllegalArgumentException("중복 없이 타자 9명·선발 5명·불펜 4명을 구성하세요.");
        var result=new ArrayList<Player>();
        for(int i=0;i<18;i++){
            final int slot=i;String id=ids.get(i);
            result.add(players(season).stream().filter(p->p.id.equals(id)&&fits(p,slot)).findFirst().orElseThrow(()->new IllegalArgumentException(SLOTS.get(slot)+"에 맞는 데이터 선수를 선택하세요.")));
        }
        if(cost(result)>BUDGET)throw new IllegalArgumentException("연봉 예산 60억 원을 초과했습니다.");
        return List.copyOf(result);
    }
    public static long cost(List<Player> roster){return roster.stream().mapToLong(Player::salary).sum();}
    public List<Player> suggest(int season,long seed) {
        var roster=new ArrayList<Player>();var used=new HashSet<String>();var random=new Random(seed);
        // Start with a feasible, inexpensive roster, then improve within the cap.
        for(int slot=0;slot<18;slot++){
            final int s=slot;
            var p=players(season).stream().filter(x->fits(x,s)&&!used.contains(x.id)).min(Comparator.comparingLong(Player::salary).thenComparing(Player::id)).orElseThrow(()->new IllegalArgumentException("이 시즌은 포지션별 선수가 부족합니다."));
            roster.add(p);used.add(p.id);
        }
        if(cost(roster)>BUDGET)throw new IllegalArgumentException("이 시즌은 예산 내 팀을 구성할 수 없습니다.");
        var order=new ArrayList<Integer>();for(int i=0;i<18;i++)order.add(i);Collections.shuffle(order,random);
        for(int slot:order){
            long available=BUDGET-cost(roster)+roster.get(slot).salary;
            var candidates=players(season).stream().filter(p->fits(p,slot)&&p.salary<=available&&(!used.contains(p.id)||p.id.equals(roster.get(slot).id))).toList();
            Player best=roster.get(slot);double bestValue=-1;
            for(var p:candidates){double v=p.rating+random.nextDouble()*18-p.salary/150_000_000.0;if(v>bestValue){best=p;bestValue=v;}}
            used.remove(roster.get(slot).id);roster.set(slot,best);used.add(best.id);
        }
        return validate(season,roster.stream().map(Player::id).toList());
    }
}
