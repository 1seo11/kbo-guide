package com.daelim.kbo.favorite;
import com.daelim.kbo.player.PlayerView;
import java.security.Principal;
import java.util.List;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.*;
@RestController @RequestMapping("/api/v1/me/favorites")
@com.daelim.kbo.member.Role
public class FavoriteController {
    private final FavoriteService service;
    public FavoriteController(FavoriteService service){this.service=service;}
    @GetMapping public List<PlayerView> list(Principal user){return service.list(user.getName());}
    @PutMapping("/{playerId}") @ResponseStatus(HttpStatus.NO_CONTENT) public void add(Principal user,@PathVariable long playerId){service.add(user.getName(),playerId);}
    @DeleteMapping("/{playerId}") @ResponseStatus(HttpStatus.NO_CONTENT) public void remove(Principal user,@PathVariable long playerId){service.remove(user.getName(),playerId);}
}
