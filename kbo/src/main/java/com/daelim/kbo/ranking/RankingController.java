package com.daelim.kbo.ranking;
import com.daelim.kbo.player.*;
import com.daelim.kbo.common.PageResponse;
import jakarta.servlet.http.HttpServletRequest;
import java.util.List;
import org.springframework.data.domain.Page;
import org.springframework.web.bind.annotation.*;

@RestController
@RequestMapping("/api/v1")
public class RankingController {
    private final RankingService service;
    public RankingController(RankingService service){this.service=service;}
    @GetMapping({"/rankings","/players"})
    public PageResponse<?> search(@RequestParam(defaultValue="2025") int season,
        @RequestParam(required=false) PlayerType type,@RequestParam(required=false) String q,
        @RequestParam(required=false) Long minSalary,@RequestParam(required=false) Long maxSalary,
        @RequestParam(defaultValue="0") int page,@RequestParam(defaultValue="20") int size,
        @RequestParam(defaultValue="valuePercent") String sort,@RequestParam(defaultValue="desc") String direction,
        @RequestParam(required=false) String team,@RequestParam(required=false) String position,@RequestParam(required=false) Boolean qualified,HttpServletRequest request) {
        if(team!=null||position!=null||qualified!=null) throw new IllegalArgumentException("현재 CSV에는 구단·수비 포지션·규정 판정 데이터가 없습니다.");
        var result=service.search(season,type,q,minSalary,maxSalary,page,size,sort,direction);
        if(request.getRequestURI().endsWith("/rankings")) {
            var rank=new java.util.concurrent.atomic.AtomicLong((long)page*size);
            return PageResponse.from(result.map(v->new RankedPlayer(rank.incrementAndGet(),v.id(),v.data(),v.importedAt())));
        }
        return PageResponse.from(result);
    }
    @GetMapping("/players/{id}") public PlayerView detail(@PathVariable long id){return service.detail(id);}
    @GetMapping("/comparisons") public List<PlayerView> compare(@RequestParam int season,@RequestParam List<Long> playerIds){return service.compare(season,playerIds);}
}
