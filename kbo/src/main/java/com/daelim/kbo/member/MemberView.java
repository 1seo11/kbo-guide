package com.daelim.kbo.member;
public record MemberView(Long id,String username,String nickname,String email,MemberRole role,TeamCode preferredTeam,java.time.Instant createdAt) {}
