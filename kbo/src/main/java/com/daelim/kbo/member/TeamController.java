package com.daelim.kbo.member;
import java.util.*;
import org.springframework.web.bind.annotation.*;
@RestController
public class TeamController {
    public record TeamView(TeamCode code,String name) {}
    @GetMapping("/api/v1/teams") public List<TeamView> teams(){return Arrays.stream(TeamCode.values()).map(t->new TeamView(t,t.getDisplayName())).toList();}
}
