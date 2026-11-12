package com.daelim.kbo.player;

import jakarta.persistence.*;
import java.math.BigDecimal;
import java.time.Instant;

@Entity
@Table(name="player_record", uniqueConstraints=@UniqueConstraint(columnNames={"season", "name", "player_type"}))
public class PlayerRecord {
    @Id @GeneratedValue(strategy=GenerationType.IDENTITY) private Long id;
    @Column(nullable=false) private int season;
    @Column(nullable=false) private String name;
    private String nameInitials;
    @Enumerated(EnumType.STRING) @Column(name="player_type", nullable=false) private PlayerType playerType;
    private long salaryWon;
    private int careerYears;
    private String careerGroup;
    @Column(precision=24,scale=10) private BigDecimal valuePercent;
    @Column(precision=24,scale=10) private BigDecimal finalScore;
    private Integer plateAppearances;
    @Column(precision=24,scale=10) private BigDecimal ops;
    @Column(precision=24,scale=10) private BigDecimal battingDetail;
    @Column(precision=24,scale=10) private BigDecimal swingPenalty;
    @Column(precision=24,scale=10) private BigDecimal productivity;
    private Integer outsPitched;
    @Column(precision=24,scale=10) private BigDecimal ra9;
    @Column(precision=24,scale=10) private BigDecimal pitchingDetail;
    @Column(precision=24,scale=10) private BigDecimal firstPitchBonus;
    @Column(precision=24,scale=10) private BigDecimal suppression;
    @Column(precision=24,scale=10) private BigDecimal groupProductivity;
    @Column(precision=24,scale=10) private BigDecimal groupSalary;
    private Instant importedAt;
    protected PlayerRecord() {}
    public PlayerRecord(PlayerData d, Instant importedAt) {
        season=d.season(); name=d.name(); nameInitials=KoreanSearch.initials(name); playerType=d.playerType(); salaryWon=d.salaryWon();
        careerYears=d.careerYears(); careerGroup=d.careerGroup(); valuePercent=d.valuePercent(); finalScore=d.finalScore();
        plateAppearances=d.plateAppearances(); ops=d.ops(); battingDetail=d.battingDetail(); swingPenalty=d.swingPenalty();
        productivity=d.productivity(); outsPitched=d.outsPitched(); ra9=d.ra9(); pitchingDetail=d.pitchingDetail();
        firstPitchBonus=d.firstPitchBonus(); suppression=d.suppression(); groupProductivity=d.groupProductivity(); groupSalary=d.groupSalary();
        this.importedAt=importedAt;
    }
    public PlayerView toView() {
        return new PlayerView(id, new PlayerData(season,name,playerType,salaryWon,careerYears,careerGroup,valuePercent,finalScore,
            plateAppearances,ops,battingDetail,swingPenalty,productivity,outsPitched,ra9,pitchingDetail,firstPitchBonus,suppression,groupProductivity,groupSalary), importedAt);
    }
}
