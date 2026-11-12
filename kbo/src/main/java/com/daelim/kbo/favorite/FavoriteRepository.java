package com.daelim.kbo.favorite;
import java.util.List;
import org.springframework.data.jpa.repository.JpaRepository;
public interface FavoriteRepository extends JpaRepository<Favorite,Long> {
    List<Favorite> findByMemberIdOrderByIdAsc(Long memberId);
    boolean existsByMemberIdAndPlayerId(Long memberId,Long playerId);
    void deleteByMemberIdAndPlayerId(Long memberId,Long playerId);
    void deleteByMemberId(Long memberId);
}
