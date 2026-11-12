package com.daelim.kbo.community;
import jakarta.persistence.*;
import java.time.Instant;
@Entity
@Table(name="community_comment",indexes=@Index(name="idx_comment_post",columnList="postId,createdAt"))
public class Comment {
    @Id @GeneratedValue(strategy=GenerationType.IDENTITY) Long id;
    @Column(nullable=false) Long postId;
    @Column(nullable=false) Long authorId;
    @Column(nullable=false,length=2000) String content;
    @Column(nullable=false) Instant createdAt;
    @Column(nullable=false) Instant updatedAt;
    protected Comment() {}
    Comment(long postId,long authorId,String content){this.postId=postId;this.authorId=authorId;this.content=content.strip();createdAt=updatedAt=Instant.now();}
}
