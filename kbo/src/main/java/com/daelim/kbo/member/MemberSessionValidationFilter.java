package com.daelim.kbo.member;
import jakarta.servlet.*;
import jakarta.servlet.http.*;
import java.io.IOException;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.web.filter.OncePerRequestFilter;

public class MemberSessionValidationFilter extends OncePerRequestFilter {
    private final MemberRepository members;
    public MemberSessionValidationFilter(MemberRepository members){this.members=members;}
    @Override protected void doFilterInternal(HttpServletRequest request,HttpServletResponse response,FilterChain chain) throws ServletException,IOException {
        var authentication=SecurityContextHolder.getContext().getAuthentication();
        if(authentication!=null && authentication.getPrincipal() instanceof MemberPrincipal principal){
            var current=members.findById(principal.getMemberId());
            if(current.isEmpty() || current.get().getAuthVersion()!=principal.getAuthVersion()){
                if(request.getSession(false)!=null) request.getSession(false).invalidate();
                SecurityContextHolder.clearContext();
            }
        }
        chain.doFilter(request,response);
    }
}
