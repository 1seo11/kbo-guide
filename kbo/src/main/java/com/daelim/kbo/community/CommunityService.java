package com.daelim.kbo.community;

import com.daelim.kbo.common.*;
import com.daelim.kbo.member.*;
import static com.daelim.kbo.community.CommunityViews.*;
import java.time.*;
import java.util.*;
import org.springframework.data.domain.*;
import org.springframework.data.jpa.domain.Specification;
import org.springframework.security.access.AccessDeniedException;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service @Transactional(readOnly=true)
public class CommunityService {
    private static final int HOT_MIN_LIKES=3;
    private final PostRepository posts;
    private final CommentRepository comments;
    private final PostLikeRepository likes;
    private final MemberRepository members;
    public CommunityService(PostRepository posts,CommentRepository comments,PostLikeRepository likes,MemberRepository members){this.posts=posts;this.comments=comments;this.likes=likes;this.members=members;}
    private Member viewer(String username){return username==null?null:members.findByUsername(username).orElse(null);}
    private Member writer(String username){return members.findForUpdateByUsername(username).orElseThrow(()->new AccessDeniedException("로그인이 필요합니다."));}
    private Post post(long id){return posts.findByIdAndDeletedFalse(id).orElseThrow(()->new NotFoundException("게시글을 찾을 수 없습니다."));}
    private Post lockedPost(long id){return posts.lockById(id).orElseThrow(()->new NotFoundException("게시글을 찾을 수 없습니다."));}
    private boolean canManage(Member m,long author){return m!=null&&(m.getId()==author||m.getRole()==MemberRole.ADMIN);}
    private void requireOwner(Member m,long author){if(!canManage(m,author))throw new AccessDeniedException("작성자 또는 관리자만 변경할 수 있습니다.");}
    private String author(long id){return members.findById(id).map(m->m.toView().nickname()).orElse("탈퇴한 회원");}
    private PostSummary summary(Post p){return new PostSummary(p.id,p.title,author(p.authorId),p.team,p.likeCount,p.commentCount,p.createdAt,p.updatedAt,p.likeCount>=HOT_MIN_LIKES&&!p.createdAt.isBefore(Instant.now().minus(Duration.ofDays(7))));}
    private Pageable pageable(int page,int size,Sort sort){if(page<0||size<1||size>50)throw new IllegalArgumentException("페이지는 0 이상, 크기는 1~50입니다.");return PageRequest.of(page,size,sort);}
    public PageResponse<PostSummary> list(String q,TeamCode team,String sort,int page,int size){
        if(!Set.of("latest","hot").contains(sort))throw new IllegalArgumentException("정렬은 latest 또는 hot입니다.");
        if(q!=null&&q.length()>100)throw new IllegalArgumentException("검색어는 100자 이하여야 합니다.");
        Specification<Post> spec=(r,query,cb)->cb.isFalse(r.get("deleted"));
        if(team!=null)spec=spec.and((r,query,cb)->cb.equal(r.get("team"),team));
        if(q!=null&&!q.isBlank()){
            String term="%"+q.strip().toLowerCase(Locale.ROOT).replace("\\","\\\\").replace("%","\\%").replace("_","\\_")+"%";
            spec=spec.and((r,query,cb)->cb.or(cb.like(cb.lower(r.get("title")),term,'\\'),cb.like(cb.lower(r.get("content")),term,'\\')));
        }
        if(sort.equals("hot")){Instant cutoff=Instant.now().minus(Duration.ofDays(7));spec=spec.and((r,query,cb)->cb.and(cb.greaterThanOrEqualTo(r.get("likeCount"),HOT_MIN_LIKES),cb.greaterThanOrEqualTo(r.get("createdAt"),cutoff)));}
        Sort ordering=sort.equals("hot")?Sort.by(Sort.Direction.DESC,"likeCount","createdAt","id"):Sort.by(Sort.Direction.DESC,"createdAt","id");
        return PageResponse.from(posts.findAll(spec,pageable(page,size,ordering)).map(this::summary));
    }
    public PostDetail detail(long id,String username){Post p=post(id);Member m=viewer(username);return new PostDetail(summary(p),p.content,m!=null&&likes.existsById(PostLike.key(id,m.getId())),canManage(m,p.authorId));}
    @Transactional public PostDetail create(String username,CommunityRequests.PostInput input){Member m=writer(username);Post p=posts.save(new Post(m.getId(),input));return detail(p.id,username);}
    @Transactional public PostDetail update(long id,String username,CommunityRequests.PostInput input){Member m=writer(username);Post p=lockedPost(id);requireOwner(m,p.authorId);p.update(input);return detail(id,username);}
    @Transactional public void delete(long id,String username){Member m=writer(username);Post p=lockedPost(id);requireOwner(m,p.authorId);p.deleted=true;}
    @Transactional public LikeState like(long id,String username,boolean liked){
        Member m=writer(username);Post p=lockedPost(id);String key=PostLike.key(id,m.getId());boolean exists=likes.existsById(key);
        if(liked&&!exists){likes.save(new PostLike(id,m.getId()));p.likeCount++;}
        if(!liked&&exists){likes.deleteById(key);p.likeCount--;}
        return new LikeState(p.likeCount,liked);
    }
    private CommentView commentView(Comment c,Member m){return new CommentView(c.id,author(c.authorId),c.content,c.createdAt,c.updatedAt,canManage(m,c.authorId));}
    public PageResponse<CommentView> comments(long id,String username,int page,int size){post(id);Member m=viewer(username);return PageResponse.from(comments.findByPostId(id,pageable(page,size,Sort.by("createdAt","id"))).map(c->commentView(c,m)));}
    @Transactional public CommentView addComment(long id,String username,CommunityRequests.CommentInput input){Member m=writer(username);Post p=lockedPost(id);Comment c=comments.save(new Comment(id,m.getId(),input.content()));p.commentCount++;return commentView(c,m);}
    @Transactional public CommentView updateComment(long id,long commentId,String username,CommunityRequests.CommentInput input){Member m=writer(username);lockedPost(id);Comment c=comments.findByIdAndPostId(commentId,id).orElseThrow(()->new NotFoundException("댓글을 찾을 수 없습니다."));requireOwner(m,c.authorId);c.content=input.content().strip();c.updatedAt=Instant.now();return commentView(c,m);}
    @Transactional public void deleteComment(long id,long commentId,String username){Member m=writer(username);Post p=lockedPost(id);Comment c=comments.findByIdAndPostId(commentId,id).orElseThrow(()->new NotFoundException("댓글을 찾을 수 없습니다."));requireOwner(m,c.authorId);comments.delete(c);p.commentCount--;}
}
