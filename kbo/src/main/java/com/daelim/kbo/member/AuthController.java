package com.daelim.kbo.member;
import jakarta.servlet.http.*;
import jakarta.validation.Valid;
import java.util.Map;
import org.springframework.http.HttpStatus;
import org.springframework.security.authentication.*;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.security.core.AuthenticationException;
import org.springframework.security.web.context.HttpSessionSecurityContextRepository;
import org.springframework.security.web.csrf.CsrfToken;
import org.springframework.web.bind.annotation.*;

@RestController @RequestMapping("/api/v1/auth")
public class AuthController {
    private final MemberService members;
    private final AuthenticationManager authentication;
    private final HttpSessionSecurityContextRepository contexts;
    public AuthController(MemberService members,AuthenticationManager authentication,HttpSessionSecurityContextRepository contexts){
        this.members=members;this.authentication=authentication;this.contexts=contexts;
    }
    @GetMapping("/csrf") public Map<String,String> csrf(CsrfToken token){return Map.of("headerName",token.getHeaderName(),"token",token.getToken());}
    @PostMapping("/signup") @ResponseStatus(HttpStatus.CREATED) public MemberView signup(@Valid @RequestBody MemberRequests.Signup input){return members.signup(input);}
    @PostMapping("/admin/signup") @ResponseStatus(HttpStatus.CREATED) public MemberView signupAdmin(@Valid @RequestBody MemberRequests.AdminSignup input){return members.signupAdmin(input);}
    @PostMapping("/login") public MemberView login(@Valid @RequestBody MemberRequests.Login input,HttpServletRequest request,HttpServletResponse response){
        var result=authentication.authenticate(UsernamePasswordAuthenticationToken.unauthenticated(input.username(),input.password()));
        if(request.getSession(false)!=null) request.changeSessionId();
        var context=SecurityContextHolder.createEmptyContext();context.setAuthentication(result);SecurityContextHolder.setContext(context);
        contexts.saveContext(context,request,response);
        return members.me(result.getName());
    }
    @ExceptionHandler(AuthenticationException.class) @ResponseStatus(HttpStatus.UNAUTHORIZED)
    public Map<String,String> badLogin(){return Map.of("message","아이디 또는 비밀번호를 확인하세요.");}
}
