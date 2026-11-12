package com.daelim.kbo.member;
import jakarta.validation.constraints.*;
public final class MemberRequests {
    private MemberRequests() {}
    public record Signup(@NotBlank @Pattern(regexp="[a-z0-9_]{4,30}") String username,
        @NotBlank @Size(min=10,max=60) String password,@NotBlank @Size(max=30) String nickname,
        @NotBlank @Email @Size(max=254) String email,TeamCode preferredTeam) {}
    public record AdminSignup(@jakarta.validation.Valid @NotNull Signup member,@NotBlank @Size(max=256) String token) {}
    public record TeamPreference(@NotNull TeamCode team) {}
    public record Withdrawal(@NotBlank @Size(max=60) String password) {}
    public record Login(@NotBlank String username,@NotBlank @Size(max=60) String password) {}
    public record Profile(@NotBlank @Size(max=30) String nickname,@NotBlank @Email @Size(max=254) String email) {}
    public record Password(@NotBlank @Size(max=60) String currentPassword,@NotBlank @Size(min=10,max=60) String newPassword) {}
}
