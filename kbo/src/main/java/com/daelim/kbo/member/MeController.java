package com.daelim.kbo.member;
import java.security.Principal;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.validation.Valid;
import org.springframework.http.HttpStatus;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.web.bind.annotation.*;
@RestController @RequestMapping("/api/v1/me")
@Role
public class MeController {
    private final MemberService members;
    public MeController(MemberService members){this.members=members;}
    @GetMapping public MemberView me(Principal user){return members.me(user.getName());}
    @PatchMapping public MemberView update(Principal user,@Valid @RequestBody MemberRequests.Profile input){return members.update(user.getName(),input);}
    @PutMapping("/preferred-team") public MemberView team(Principal user,@Valid @RequestBody MemberRequests.TeamPreference input){return members.preferredTeam(user.getName(),input.team());}
    @DeleteMapping("/preferred-team") public MemberView clearTeam(Principal user){return members.preferredTeam(user.getName(),null);}
    @DeleteMapping @ResponseStatus(HttpStatus.NO_CONTENT)
    public void withdraw(Principal user,@Valid @RequestBody MemberRequests.Withdrawal input,HttpServletRequest request){
        members.withdraw(user.getName(),input.password());
        if(request.getSession(false)!=null) request.getSession(false).invalidate();
        SecurityContextHolder.clearContext();
    }
    @PutMapping("/password") @ResponseStatus(HttpStatus.NO_CONTENT)
    public void password(Principal user,@Valid @RequestBody MemberRequests.Password input,HttpServletRequest request){
        members.changePassword(user.getName(),input);request.getSession().invalidate();SecurityContextHolder.clearContext();
    }
}
