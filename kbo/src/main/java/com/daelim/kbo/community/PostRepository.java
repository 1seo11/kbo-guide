package com.daelim.kbo.community;
import java.util.Optional;
import org.springframework.data.jpa.repository.*;
import org.springframework.data.repository.query.Param;
import jakarta.persistence.LockModeType;
public interface PostRepository extends JpaRepository<Post,Long>, JpaSpecificationExecutor<Post> {
    @Lock(LockModeType.PESSIMISTIC_WRITE)
    @Query("select p from Post p where p.id=:id and p.deleted=false")
    Optional<Post> lockById(@Param("id") long id);
    Optional<Post> findByIdAndDeletedFalse(long id);
}
