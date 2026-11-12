package com.daelim.kbo.ranking;
import com.daelim.kbo.player.PlayerData;
import java.time.Instant;
public record RankedPlayer(long rank,Long id,PlayerData data,Instant importedAt) {}
