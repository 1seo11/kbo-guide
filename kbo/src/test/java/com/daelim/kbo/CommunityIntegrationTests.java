package com.daelim.kbo;

import com.daelim.kbo.community.*;
import com.daelim.kbo.member.*;
import java.util.*;
import java.util.concurrent.*;
import org.junit.jupiter.api.*;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.test.web.servlet.*;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;
import org.springframework.web.context.WebApplicationContext;
import static org.assertj.core.api.Assertions.*;
import static org.springframework.security.test.web.servlet.setup.SecurityMockMvcConfigurers.springSecurity;
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.*;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

@SpringBootTest(properties="spring.datasource.url=jdbc:h2:mem:community-test;DB_CLOSE_DELAY=-1")
class CommunityIntegrationTests {
    @Autowired WebApplicationContext context;
    @Autowired MemberRepository members;
    @Autowired CommunityService service;
    @Autowired JdbcTemplate jdbc;
    MockMvc mvc;
    String owner,other,admin;
    @BeforeEach void setup(){
        mvc=MockMvcBuilders.webAppContextSetup(context).apply(springSecurity()).build();
        String suffix=UUID.randomUUID().toString();owner="owner"+suffix;other="other"+suffix;admin="admin"+suffix;
        members.save(new Member(owner,"unused","작성자","owner@example.com"));
        members.save(new Member(other,"unused","다른 회원","other@example.com"));
        members.save(new Member(admin,"unused","관리자","admin@example.com",MemberRole.ADMIN,null));
    }
    @Test void publicReadAndOwnershipCsrfAndCommentLifecycle() throws Exception {
        String body="{\"title\":\"오늘의 경기\",\"content\":\"<script>alert(1)</script>\",\"team\":\"LG\"}";
        mvc.perform(get("/community.html")).andExpect(status().isOk());
        mvc.perform(post("/api/v1/community/posts").with(csrf()).contentType("application/json").content(body)).andExpect(status().isUnauthorized());
        mvc.perform(post("/api/v1/community/posts").with(user(owner)).contentType("application/json").content(body)).andExpect(status().isForbidden());
        mvc.perform(post("/api/v1/community/posts").with(user(owner)).with(csrf()).contentType("application/json").content("{\"title\":\" \",\"content\":\"내용\"}")).andExpect(status().isBadRequest());
        mvc.perform(post("/api/v1/community/posts").with(user(owner)).with(csrf()).contentType("application/json").content(body)).andExpect(status().isCreated()).andExpect(jsonPath("$.canManage").value(true));
        long id=service.create(owner,new CommunityRequests.PostInput("권한 확인","내용",TeamCode.LG)).post().id();
        String path="/api/v1/community/posts/"+id;
        mvc.perform(get(path)).andExpect(status().isOk()).andExpect(jsonPath("$.canManage").value(false));
        mvc.perform(put(path).with(user(other)).with(csrf()).contentType("application/json").content(body)).andExpect(status().isForbidden());
        mvc.perform(delete(path).with(user(other)).with(csrf())).andExpect(status().isForbidden());
        mvc.perform(post(path+"/comments").with(user(other)).with(csrf()).contentType("application/json").content("{\"content\":\"좋은 경기\"}")).andExpect(status().isCreated());
        var comment=service.comments(id,other,0,20).content().getFirst();
        mvc.perform(delete(path+"/comments/"+comment.id()).with(user(owner)).with(csrf())).andExpect(status().isForbidden());
        mvc.perform(put(path+"/comments/"+comment.id()).with(user(other)).with(csrf()).contentType("application/json").content("{\"content\":\"댓글 수정\"}")).andExpect(status().isOk());
        mvc.perform(get(path)).andExpect(jsonPath("$.post.commentCount").value(1));
        mvc.perform(delete(path+"/comments/"+comment.id()).with(user(admin).roles("USER","ADMIN")).with(csrf())).andExpect(status().isNoContent());
        mvc.perform(get(path)).andExpect(jsonPath("$.post.commentCount").value(0));
        mvc.perform(delete(path).with(user(admin).roles("USER","ADMIN")).with(csrf())).andExpect(status().isNoContent());
        mvc.perform(get(path)).andExpect(status().isNotFound());
        mvc.perform(get(path+"/comments")).andExpect(status().isNotFound());
        mvc.perform(put(path+"/like").with(user(owner)).with(csrf())).andExpect(status().isNotFound());
    }
    @Test void likesAreIdempotentUnderConcurrencyAndHotSearchFiltersAreAccurate() throws Exception {
        String title="희귀검색"+UUID.randomUUID()+"%_";
        long id=service.create(owner,new CommunityRequests.PostInput(title,"내용",TeamCode.KIA)).post().id();
        try(var executor=Executors.newFixedThreadPool(4)){
            List<Callable<Void>> jobs=new ArrayList<>();for(int i=0;i<8;i++)jobs.add(()->{service.like(id,other,true);return null;});
            for(Future<Void> f:executor.invokeAll(jobs))f.get();
        }
        assertThat(service.detail(id,other).post().likeCount()).isEqualTo(1);
        service.like(id,owner,true);service.like(id,admin,true);
        mvc.perform(get("/api/v1/community/posts").param("q",title).param("sort","hot").param("team","KIA")).andExpect(jsonPath("$.totalElements").value(1));
        mvc.perform(get("/api/v1/community/posts").param("q",title).param("team","LG")).andExpect(jsonPath("$.totalElements").value(0));
        mvc.perform(get("/api/v1/community/posts").param("size","51")).andExpect(status().isBadRequest());
        service.like(id,other,false);service.like(id,other,false);
        assertThat(service.detail(id,null).post().likeCount()).isEqualTo(2);
        assertThat(service.list(title,null,"hot",0,20).totalElements()).isZero();
        service.like(id,other,true);
        jdbc.update("update community_post set created_at=? where id=?",java.sql.Timestamp.from(java.time.Instant.now().minus(java.time.Duration.ofDays(8))),id);
        assertThat(service.list(title,null,"hot",0,20).totalElements()).isZero();
        assertThat(service.list(title,null,"latest",0,20).totalElements()).isEqualTo(1);
    }
}

