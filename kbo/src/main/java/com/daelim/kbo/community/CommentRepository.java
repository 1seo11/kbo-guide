package com.daelim.kbo.community;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.domain.*;
import java.util.Optional;
public interface CommentRepository extends JpaRepository<Comment,Long> {
    Page<Comment> findByPostId(long postId,Pageable page);
    Optional<Comment> findByIdAndPostId(long id,long postId);
}
