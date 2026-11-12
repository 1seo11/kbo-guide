package com.daelim.kbo.member;
import org.springframework.security.core.authority.AuthorityUtils;
import org.springframework.security.core.userdetails.User;
public class MemberPrincipal extends User {
    private final Long memberId;
    private final long authVersion;
    public MemberPrincipal(Member member){
        super(member.getUsername(),member.getPasswordHash(),AuthorityUtils.createAuthorityList(
            member.getRole()==MemberRole.ADMIN ? new String[]{"ROLE_USER","ROLE_ADMIN"}:new String[]{"ROLE_USER"}));
        memberId=member.getId();authVersion=member.getAuthVersion();
    }
    public Long getMemberId(){return memberId;}
    public long getAuthVersion(){return authVersion;}
}
