package com.daelim.kbo.player;
import java.time.Instant;
public record PlayerView(Long id, PlayerData data, Instant importedAt) {}
