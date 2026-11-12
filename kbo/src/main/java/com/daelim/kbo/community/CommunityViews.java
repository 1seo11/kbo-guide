package com.daelim.kbo.community;
import com.daelim.kbo.member.TeamCode;
import java.time.Instant;
public final class CommunityViews {
    private CommunityViews() {}
    public record PostSummary(long id,String title,String author,TeamCode team,int likeCount,int commentCount,Instant createdAt,Instant updatedAt,boolean hot) {}
    public record PostDetail(PostSummary post,String content,boolean liked,boolean canManage) {}
    public record CommentView(long id,String author,String content,Instant createdAt,Instant updatedAt,boolean canManage) {}
    public record LikeState(int likeCount,boolean liked) {}
}
