package com.daelim.kbo.favorite;
import com.daelim.kbo.member.*;
import com.daelim.kbo.player.*;
import com.daelim.kbo.common.NotFoundException;
import java.util.List;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
@Service
public class FavoriteService {
    private final FavoriteRepository favorites;
    private final MemberRepository members;
    private final PlayerRepository players;
    public FavoriteService(FavoriteRepository favorites,MemberRepository members,PlayerRepository players){this.favorites=favorites;this.members=members;this.players=players;}
    private Long memberId(String username){return members.findByUsername(username).orElseThrow(()->new NotFoundException("회원이 없습니다.")).getId();}
    @Transactional(readOnly=true) public List<PlayerView> list(String username){
        var ids=favorites.findByMemberIdOrderByIdAsc(memberId(username)).stream().map(Favorite::getPlayerId).toList();
        return players.findAllById(ids).stream().map(PlayerRecord::toView).toList();
    }
    @Transactional public void add(String username,long playerId){
        var member=members.findForUpdateByUsername(username).orElseThrow(()->new NotFoundException("회원이 없습니다."));
        if(!players.existsById(playerId)) throw new NotFoundException("선수가 없습니다.");
        if(!favorites.existsByMemberIdAndPlayerId(member.getId(),playerId)) favorites.save(new Favorite(member.getId(),playerId));
    }
    @Transactional public void remove(String username,long playerId){favorites.deleteByMemberIdAndPlayerId(memberId(username),playerId);}
}
