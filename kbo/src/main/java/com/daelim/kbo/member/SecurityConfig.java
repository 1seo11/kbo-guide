package com.daelim.kbo.member;
import org.springframework.context.annotation.*;
import org.springframework.security.authentication.*;
import org.springframework.security.authentication.dao.DaoAuthenticationProvider;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.crypto.bcrypt.BCryptPasswordEncoder;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.security.web.SecurityFilterChain;
import org.springframework.security.web.context.HttpSessionSecurityContextRepository;

@Configuration
@org.springframework.security.config.annotation.method.configuration.EnableMethodSecurity
public class SecurityConfig {
    @Bean static org.springframework.security.core.annotation.AnnotationTemplateExpressionDefaults templateExpressionDefaults(){
        return new org.springframework.security.core.annotation.AnnotationTemplateExpressionDefaults();
    }
    @Bean PasswordEncoder passwordEncoder(){return new BCryptPasswordEncoder();}
    @Bean AuthenticationManager authenticationManager(DatabaseUserDetailsService users,PasswordEncoder passwords){
        var provider=new DaoAuthenticationProvider(users);provider.setPasswordEncoder(passwords);return new ProviderManager(provider);
    }
    @Bean HttpSessionSecurityContextRepository contextRepository(){return new HttpSessionSecurityContextRepository();}
    @Bean SecurityFilterChain filterChain(HttpSecurity http,HttpSessionSecurityContextRepository contexts,MemberRepository members) throws Exception {
        return http.securityContext(c->c.securityContextRepository(contexts))
            .addFilterAfter(new MemberSessionValidationFilter(members),org.springframework.security.web.context.SecurityContextHolderFilter.class)
            .authorizeHttpRequests(a->a
                .requestMatchers(org.springframework.http.HttpMethod.GET,"/manager.html","/manager.js","/manager.css","/api/v1/manager/catalog","/api/v1/manager/suggest","/api/v1/manager/rankings").permitAll()
                .requestMatchers("/api/v1/manager/**").authenticated()
                .requestMatchers(org.springframework.http.HttpMethod.GET,"/data-players.html","/data-players.js","/data-players.css","/api/v1/dataset/status","/api/v1/dataset/players","/api/v1/dataset/players/*/*","/api/v1/dataset/photos/*/*").permitAll()
                .requestMatchers(org.springframework.http.HttpMethod.GET,"/community.html","/community.js","/community.css","/api/v1/community/posts","/api/v1/community/posts/*","/api/v1/community/posts/*/comments").permitAll()
                .requestMatchers("/api/v1/community/**").authenticated()
                .requestMatchers(org.springframework.http.HttpMethod.GET,"/","/index.html","/viewer.css","/viewer.js","/home.css","/home.js","/account.html","/account.js").permitAll()
                .requestMatchers("/api/v1/auth/csrf","/api/v1/auth/signup","/api/v1/auth/admin/signup","/api/v1/auth/login").permitAll()
                .requestMatchers(org.springframework.http.HttpMethod.GET,"/api/v1/teams").permitAll()
                .requestMatchers(org.springframework.http.HttpMethod.GET,"/api/v1/rankings","/api/v1/players","/api/v1/players/*","/api/v1/comparisons","/api/v1/metrics","/api/v1/seasons","/api/v1/data-status").permitAll()
                .requestMatchers("/api/v1/me","/api/v1/me/**","/api/v1/admin/**","/api/v1/auth/logout").authenticated()
                .anyRequest().denyAll())
            .exceptionHandling(e->e.authenticationEntryPoint((req,res,ex)->{res.setStatus(401);res.setContentType("application/json;charset=UTF-8");res.getWriter().write("{\"message\":\"로그인이 필요합니다.\"}");})
                .accessDeniedHandler((req,res,ex)->{res.setStatus(403);res.setContentType("application/json;charset=UTF-8");res.getWriter().write("{\"message\":\"권한 또는 CSRF 토큰을 확인하세요.\"}");}))
            .logout(l->l.logoutUrl("/api/v1/auth/logout").deleteCookies("JSESSIONID").logoutSuccessHandler((req,res,a)->res.setStatus(204)))
            .build();
    }
}
