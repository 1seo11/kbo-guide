package com.daelim.kbo.manager;

import java.util.*;
import org.springframework.data.jpa.repository.*;
import org.springframework.data.repository.query.Param;
import org.springframework.data.domain.Pageable;
import jakarta.persistence.LockModeType;

public interface ManagerSeasonRepository extends JpaRepository<ManagerSeason,UUID> {
    Optional<ManagerSeason> findFirstByOwnerIdOrderByCreatedAtDesc(Long ownerId);
    boolean existsByOwnerIdAndCompletedFalse(Long ownerId);
    @Lock(LockModeType.PESSIMISTIC_WRITE)
    @Query("select s from ManagerSeason s where s.id=:id and s.owner.username=:username")
    Optional<ManagerSeason> ownedForUpdate(@Param("id") UUID id,@Param("username") String username);
    @Query("select s from ManagerSeason s join fetch s.owner where s.completed=true and s.season=:season and not exists (select better.id from ManagerSeason better where better.owner=s.owner and better.season=s.season and better.completed=true and (better.score>s.score or (better.score=s.score and better.createdAt<s.createdAt))) order by s.score desc,s.finishedAt asc")
    List<ManagerSeason> leaders(@Param("season") int season,Pageable page);
}
