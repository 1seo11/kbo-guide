package com.daelim.kbo.player;
import org.springframework.data.jpa.repository.*;
public interface PlayerRepository extends JpaRepository<PlayerRecord,Long>, JpaSpecificationExecutor<PlayerRecord> {
    boolean existsBySeason(int season);
}
