package com.daelim.kbo;

import com.daelim.kbo.community.*;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.DefaultApplicationArguments;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.test.context.ActiveProfiles;
import static org.assertj.core.api.Assertions.assertThat;

@ActiveProfiles("local")
@SpringBootTest(properties={"spring.datasource.url=jdbc:h2:mem:demo-test;DB_CLOSE_DELAY=-1", "kbo.community.demo-enabled=true"})
class CommunityDemoIntegrationTests {
    @Autowired CommunityDemoInitializer initializer;
    @Autowired CommunityService community;
    @Autowired JdbcTemplate jdbc;

    @Test void previewDataIsPersistentConsistentAndNotDuplicatedOnRestart() {
        assertThat(community.list("[예시]",null,"latest",0,20).totalElements()).isEqualTo(8);
        assertThat(community.list("[예시]",null,"hot",0,20).totalElements()).isEqualTo(4);
        var count=jdbc.queryForObject("select count(*) from member_account",Long.class);
        initializer.run(new DefaultApplicationArguments());
        assertThat(jdbc.queryForObject("select count(*) from member_account",Long.class)).isEqualTo(count);
        assertThat(community.list("[예시]",null,"latest",0,20).totalElements()).isEqualTo(8);
        for(var post:community.list("[예시]",null,"latest",0,20).content()) {
            assertThat(community.comments(post.id(),null,0,20).totalElements()).isEqualTo(post.commentCount());
            assertThat(jdbc.queryForObject("select count(*) from community_post_like where id like ?",Long.class,post.id()+":%"))
                    .isEqualTo((long)post.likeCount());
        }
    }
}
