package com.daelim.kbo.ranking;

import com.daelim.kbo.player.*;
import com.daelim.kbo.common.NotFoundException;
import java.util.*;
import jakarta.persistence.criteria.Predicate;
import org.springframework.data.domain.*;
import org.springframework.data.jpa.domain.Specification;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
@Transactional(readOnly=true)
public class RankingService {
    private final PlayerRepository repository;
    public RankingService(PlayerRepository repository){this.repository=repository;}
    public Page<PlayerView> search(int season,PlayerType type,String q,Long minSalary,Long maxSalary,int page,int size,String sort,String direction) {
        if(season<1982||season>2100||page<0||size<1||size>100) throw new IllegalArgumentException("시즌/페이지 범위를 확인하세요.");
        if(q!=null&&q.length()>50) throw new IllegalArgumentException("검색어는 50자 이하입니다.");
        if((minSalary!=null&&minSalary<0)||(maxSalary!=null&&maxSalary<0)||(minSalary!=null&&maxSalary!=null&&minSalary>maxSalary))
            throw new IllegalArgumentException("연봉 범위를 확인하세요.");
        if(!Set.of("valuePercent","finalScore","salaryWon","name").contains(sort)) throw new IllegalArgumentException("지원하지 않는 정렬입니다.");
        if(!Set.of("asc","desc").contains(direction)) throw new IllegalArgumentException("정렬 방향은 asc/desc입니다.");
        Specification<PlayerRecord> spec=(root,query,cb)->{
            var predicates=new ArrayList<Predicate>(); predicates.add(cb.equal(root.get("season"),season));
            if(type!=null) predicates.add(cb.equal(root.get("playerType"),type));
            if(minSalary!=null) predicates.add(cb.ge(root.get("salaryWon"),minSalary));
            if(maxSalary!=null) predicates.add(cb.le(root.get("salaryWon"),maxSalary));
            if(q!=null&&!q.isBlank()) {
                String escaped=q.strip().replace("\\","\\\\").replace("%","\\%").replace("_","\\_");
                String pattern="%"+escaped.toLowerCase(Locale.ROOT)+"%";
                predicates.add(cb.or(cb.like(cb.lower(root.get("name")),pattern,'\\'),cb.like(cb.lower(root.get("nameInitials")),pattern,'\\')));
            }
            return cb.and(predicates.toArray(Predicate[]::new));
        };
        var order=Sort.by(Sort.Direction.fromString(direction),sort).and(Sort.by("id"));
        return repository.findAll(spec,PageRequest.of(page,size,order)).map(PlayerRecord::toView);
    }
    public PlayerView detail(long id) {return repository.findById(id).orElseThrow(()->new NotFoundException("선수가 없습니다.")).toView();}
    public List<PlayerView> compare(int season,List<Long> ids) {
        if(ids.size()<2||ids.size()>4||new HashSet<>(ids).size()!=ids.size()) throw new IllegalArgumentException("서로 다른 선수 2~4명을 선택하세요.");
        return ids.stream().map(this::detail).peek(v->{if(v.data().season()!=season) throw new IllegalArgumentException("같은 시즌의 선수만 비교할 수 있습니다.");}).toList();
    }
}
