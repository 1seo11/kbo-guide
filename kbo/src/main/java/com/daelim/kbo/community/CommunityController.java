package com.daelim.kbo.community;
import com.daelim.kbo.common.PageResponse;
import com.daelim.kbo.member.*;
import static com.daelim.kbo.community.CommunityViews.*;
import java.security.Principal;
import jakarta.validation.Valid;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.*;
@RestController @RequestMapping("/api/v1/community/posts")
public class CommunityController {
    private final CommunityService service;
    public CommunityController(CommunityService service){this.service=service;}
    private String username(Principal p){return p==null?null:p.getName();}
    @GetMapping public PageResponse<PostSummary> list(@RequestParam(required=false) String q,@RequestParam(required=false) TeamCode team,@RequestParam(defaultValue="latest") String sort,@RequestParam(defaultValue="0") int page,@RequestParam(defaultValue="20") int size){return service.list(q,team,sort,page,size);}
    @GetMapping("/{id}") public PostDetail detail(@PathVariable long id,Principal p){return service.detail(id,username(p));}
    @PostMapping @Role @ResponseStatus(HttpStatus.CREATED) public PostDetail create(Principal p,@Valid @RequestBody CommunityRequests.PostInput input){return service.create(p.getName(),input);}
    @PutMapping("/{id}") @Role public PostDetail update(@PathVariable long id,Principal p,@Valid @RequestBody CommunityRequests.PostInput input){return service.update(id,p.getName(),input);}
    @DeleteMapping("/{id}") @Role @ResponseStatus(HttpStatus.NO_CONTENT) public void delete(@PathVariable long id,Principal p){service.delete(id,p.getName());}
    @PutMapping("/{id}/like") @Role public LikeState like(@PathVariable long id,Principal p){return service.like(id,p.getName(),true);}
    @DeleteMapping("/{id}/like") @Role public LikeState unlike(@PathVariable long id,Principal p){return service.like(id,p.getName(),false);}
    @GetMapping("/{id}/comments") public PageResponse<CommentView> comments(@PathVariable long id,Principal p,@RequestParam(defaultValue="0") int page,@RequestParam(defaultValue="20") int size){return service.comments(id,username(p),page,size);}
    @PostMapping("/{id}/comments") @Role @ResponseStatus(HttpStatus.CREATED) public CommentView comment(@PathVariable long id,Principal p,@Valid @RequestBody CommunityRequests.CommentInput input){return service.addComment(id,p.getName(),input);}
    @PutMapping("/{id}/comments/{commentId}") @Role public CommentView updateComment(@PathVariable long id,@PathVariable long commentId,Principal p,@Valid @RequestBody CommunityRequests.CommentInput input){return service.updateComment(id,commentId,p.getName(),input);}
    @DeleteMapping("/{id}/comments/{commentId}") @Role @ResponseStatus(HttpStatus.NO_CONTENT) public void deleteComment(@PathVariable long id,@PathVariable long commentId,Principal p){service.deleteComment(id,commentId,p.getName());}
}
