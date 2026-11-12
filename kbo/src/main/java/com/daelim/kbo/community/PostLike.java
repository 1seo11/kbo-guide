package com.daelim.kbo.community;
import jakarta.persistence.*;
@Entity @Table(name="community_post_like")
public class PostLike {
    @Id @Column(length=50) String id;
    protected PostLike() {}
    PostLike(long postId,long memberId){id=key(postId,memberId);}
    static String key(long postId,long memberId){return postId+":"+memberId;}
}
