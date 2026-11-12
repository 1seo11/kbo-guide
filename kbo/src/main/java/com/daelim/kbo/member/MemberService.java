package com.daelim.kbo.member;
import com.daelim.kbo.common.NotFoundException;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class MemberService {
    private final MemberRepository repository;
    private final PasswordEncoder passwords;
    private final AdminSignupTokenVerifier adminTokens;
    private final com.daelim.kbo.favorite.FavoriteRepository favorites;
    public MemberService(MemberRepository repository,PasswordEncoder passwords,AdminSignupTokenVerifier adminTokens,com.daelim.kbo.favorite.FavoriteRepository favorites){
        this.repository=repository;this.passwords=passwords;this.adminTokens=adminTokens;this.favorites=favorites;
    }
    @Transactional public MemberView signup(MemberRequests.Signup input) {
        return create(input,MemberRole.USER);
    }
    @Transactional public MemberView signupAdmin(MemberRequests.AdminSignup input){
        adminTokens.verify(input.token());return create(input.member(),MemberRole.ADMIN);
    }
    private MemberView create(MemberRequests.Signup input,MemberRole role){
        if(repository.existsByUsername(input.username())) throw new IllegalArgumentException("이미 사용 중인 아이디입니다.");
        validatePassword(input.password());
        return repository.saveAndFlush(new Member(input.username(),passwords.encode(input.password()),input.nickname(),input.email(),role,input.preferredTeam())).toView();
    }
    @Transactional(readOnly=true) public MemberView me(String username){return find(username).toView();}
    @Transactional public MemberView update(String username,MemberRequests.Profile input){var m=find(username);m.updateProfile(input.nickname(),input.email());return m.toView();}
    @Transactional public void changePassword(String username,MemberRequests.Password input){
        var m=locked(username);if(!passwords.matches(input.currentPassword(),m.getPasswordHash())) throw new IllegalArgumentException("현재 비밀번호를 확인하세요.");
        validatePassword(input.newPassword());m.changePassword(passwords.encode(input.newPassword()));
    }
    @Transactional public MemberView preferredTeam(String username,TeamCode team){var m=locked(username);m.setPreferredTeam(team);return m.toView();}
    @Transactional public void withdraw(String username,String password){
        var m=locked(username);
        if(!passwords.matches(password,m.getPasswordHash())) throw new IllegalArgumentException("비밀번호를 확인하세요.");
        favorites.deleteByMemberId(m.getId());repository.delete(m);repository.flush();
    }
    @Transactional(readOnly=true) public com.daelim.kbo.common.PageResponse<MemberView> list(int page,int size){
        if(page<0||size<1||size>100) throw new IllegalArgumentException("페이지 범위를 확인하세요.");
        return com.daelim.kbo.common.PageResponse.from(repository.findAll(org.springframework.data.domain.PageRequest.of(page,size,org.springframework.data.domain.Sort.by("id"))).map(Member::toView));
    }
    private Member locked(String username){return repository.findForUpdateByUsername(username).orElseThrow(()->new NotFoundException("회원이 없습니다."));}
    private static void validatePassword(String value){
        if(value.getBytes(java.nio.charset.StandardCharsets.UTF_8).length>72) throw new IllegalArgumentException("비밀번호는 UTF-8 기준 72바이트 이하입니다.");
    }
    private Member find(String username){return repository.findByUsername(username).orElseThrow(()->new NotFoundException("회원이 없습니다."));}
}
