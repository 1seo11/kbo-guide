package com.daelim.kbo.community;

import com.daelim.kbo.member.TeamCode;
import jakarta.persistence.*;
import java.time.Instant;

@Entity
@Table(name="community_post", indexes={@Index(name="idx_post_created",columnList="createdAt"),@Index(name="idx_post_team_created",columnList="team,createdAt")})
public class Post {
    @Id @GeneratedValue(strategy=GenerationType.IDENTITY) Long id;
    @Column(nullable=false) Long authorId;
    @Column(nullable=false,length=120) String title;
    @Column(nullable=false,length=10000) String content;
    @Enumerated(EnumType.STRING) TeamCode team;
    @Column(nullable=false) Instant createdAt;
    @Column(nullable=false) Instant updatedAt;
    @Column(nullable=false) int likeCount;
    @Column(nullable=false) int commentCount;
    @Column(nullable=false) boolean deleted;
    protected Post() {}
    Post(Long authorId, CommunityRequests.PostInput input) {
        this.authorId=authorId; createdAt=Instant.now(); update(input);
    }
    void update(CommunityRequests.PostInput input) {
        title=input.title().strip(); content=input.content().strip(); team=input.team(); updatedAt=Instant.now();
    }
}
