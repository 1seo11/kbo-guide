package com.daelim.kbo.community;
import com.daelim.kbo.member.TeamCode;
import jakarta.validation.constraints.*;
public final class CommunityRequests {
    private CommunityRequests() {}
    public record PostInput(@NotBlank @Size(max=120) String title,@NotBlank @Size(max=10000) String content,TeamCode team) {}
    public record CommentInput(@NotBlank @Size(max=2000) String content) {}
}
