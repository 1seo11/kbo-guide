package com.daelim.kbo.member;
import org.springframework.security.core.userdetails.*;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
@Service
public class DatabaseUserDetailsService implements UserDetailsService {
    private final MemberRepository members;
    public DatabaseUserDetailsService(MemberRepository members){this.members=members;}
    @Override @Transactional(readOnly=true) public UserDetails loadUserByUsername(String username){
        return new MemberPrincipal(members.findByUsername(username).orElseThrow(()->new UsernameNotFoundException("로그인 정보를 확인하세요.")));
    }
}
