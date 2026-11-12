package com.daelim.kbo.manager;

import org.springframework.web.bind.annotation.*;
import java.security.Principal;
import java.util.*;
import jakarta.validation.Valid;
import jakarta.validation.constraints.*;

@RestController
@RequestMapping("/api/v1/manager")
public class ManagerController {
    private final ManagerCatalog catalog;private final ManagerService service;
    public ManagerController(ManagerCatalog catalog,ManagerService service){this.catalog=catalog;this.service=service;}
    public record Start(@Min(2000) int season,@NotBlank @Size(max=24) String teamName,@NotNull @Size(min=18,max=18) List<@NotBlank String> players) {}
    public record Advance(@Min(0) int expectedTurn,@NotNull ManagerEngine.Tactic tactic) {}
    public record Transfer(@Min(0) int expectedTurn,@Min(0) int expectedMoves,@Min(0) @Max(17) int slot,@Min(-1) @Max(9) int sourceClub,@NotBlank String playerId,@NotBlank String role) {}
    @GetMapping("/seasons/{id}/market") public Map<String,Object> market(Principal p,@PathVariable UUID id,@RequestParam int slot,@RequestParam int sourceClub){return service.market(p.getName(),id,slot,sourceClub);}
    @PostMapping("/seasons/{id}/transfers") public Map<String,Object> transfer(Principal p,@PathVariable UUID id,@Valid @RequestBody Transfer r){return service.transfer(p.getName(),id,r.expectedTurn,r.expectedMoves,r.slot,r.sourceClub,r.playerId,r.role);}
    @GetMapping("/catalog") public Map<String,Object> catalog(@RequestParam(required=false) Integer season){int year=season==null?catalog.seasons().getFirst():season;return Map.of("season",year,"seasons",catalog.seasons(),"budget",ManagerCatalog.BUDGET,"slots",ManagerCatalog.SLOTS,"players",catalog.players(year));}
    @GetMapping("/suggest") public List<ManagerCatalog.Player> suggest(@RequestParam int season){return catalog.suggest(season,2026);}
    @GetMapping("/rankings") public List<Map<String,Object>> ranking(@RequestParam int season){return service.ranking(season);}
    @GetMapping("/current") public Map<String,Object> current(Principal p){return service.current(p.getName());}
    @PostMapping("/seasons") @ResponseStatus(org.springframework.http.HttpStatus.CREATED)
    public Map<String,Object> start(Principal p,@Valid @RequestBody Start r){return service.create(p.getName(),r.season,r.teamName,r.players);}
    @PostMapping("/seasons/{id}/advance") public Map<String,Object> advance(Principal p,@PathVariable UUID id,@Valid @RequestBody Advance r){return service.advance(p.getName(),id,r.expectedTurn,r.tactic);}
}
