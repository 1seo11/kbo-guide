package com.daelim.kbo.favorite;
import jakarta.persistence.*;
@Entity
@Table(uniqueConstraints=@UniqueConstraint(columnNames={"member_id","player_id"}))
public class Favorite {
    @Id @GeneratedValue(strategy=GenerationType.IDENTITY) private Long id;
    @Column(name="member_id",nullable=false) private Long memberId;
    @Column(name="player_id",nullable=false) private Long playerId;
    protected Favorite() {}
    public Favorite(Long memberId,Long playerId){this.memberId=memberId;this.playerId=playerId;}
    public Long getPlayerId(){return playerId;}
}
