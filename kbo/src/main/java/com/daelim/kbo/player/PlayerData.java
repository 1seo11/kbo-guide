package com.daelim.kbo.player;
import java.math.BigDecimal;
public record PlayerData(int season, String name, PlayerType playerType, long salaryWon, int careerYears,
    String careerGroup, BigDecimal valuePercent, BigDecimal finalScore, Integer plateAppearances,
    BigDecimal ops, BigDecimal battingDetail, BigDecimal swingPenalty, BigDecimal productivity,
    Integer outsPitched, BigDecimal ra9, BigDecimal pitchingDetail, BigDecimal firstPitchBonus,
    BigDecimal suppression, BigDecimal groupProductivity, BigDecimal groupSalary) {}
