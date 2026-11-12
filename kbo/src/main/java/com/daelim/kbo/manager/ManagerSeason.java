package com.daelim.kbo.manager;

import jakarta.persistence.*;
import com.daelim.kbo.member.Member;
import java.time.Instant;
import java.util.UUID;

@Entity
@Table(name="manager_season",indexes={@Index(name="manager_owner",columnList="owner_id"),@Index(name="manager_ranking",columnList="season,completed,score")})
public class ManagerSeason {
    @Id UUID id;
    @ManyToOne(optional=false,fetch=FetchType.LAZY)
    @org.hibernate.annotations.OnDelete(action=org.hibernate.annotations.OnDeleteAction.CASCADE)
    Member owner;
    int season;
    String teamName;
    long seed;
    boolean completed;
    int score;
    @Lob String payload;
    Instant createdAt,finishedAt;
    protected ManagerSeason() {}
    ManagerSeason(Member owner,int season,String name,long seed){this.id=UUID.randomUUID();this.owner=owner;this.season=season;teamName=name;this.seed=seed;createdAt=Instant.now();}
}
