package com.daelim.kbo.member;
import jakarta.persistence.*;
@Entity
@Table(name="member_account")
public class Member {
    @Id @GeneratedValue(strategy=GenerationType.IDENTITY) private Long id;
    @Column(nullable=false,unique=true) private String username;
    @Column(nullable=false) private String passwordHash;
    @Column(nullable=false) private String nickname;
    @Column(nullable=false) private String email;
    @Enumerated(EnumType.STRING)
    @Column(nullable=false,columnDefinition="varchar(16) default 'USER'")
    private MemberRole role=MemberRole.USER;
    @Enumerated(EnumType.STRING) private TeamCode preferredTeam;
    @Column(nullable=false,columnDefinition="bigint default 0") private long authVersion;
    private java.time.Instant createdAt;
    protected Member() {}
    public Member(String username,String passwordHash,String nickname,String email) {
        this.username=username; this.passwordHash=passwordHash; this.nickname=nickname; this.email=email;
        this.createdAt=java.time.Instant.now();
    }
    public Member(String username,String passwordHash,String nickname,String email,MemberRole role,TeamCode preferredTeam) {
        this(username,passwordHash,nickname,email); this.role=role; this.preferredTeam=preferredTeam;
    }
    public Long getId(){return id;}
    public String getUsername(){return username;}
    public String getPasswordHash(){return passwordHash;}
    public MemberRole getRole(){return role;}
    public long getAuthVersion(){return authVersion;}
    public MemberView toView(){return new MemberView(id,username,nickname,email,role,preferredTeam,createdAt);}
    public void setPreferredTeam(TeamCode team){this.preferredTeam=team;}
    public void updateProfile(String nickname,String email){this.nickname=nickname;this.email=email;}
    public void changePassword(String hash){this.passwordHash=hash;this.authVersion++;}
}
