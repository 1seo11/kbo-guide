package com.daelim.kbo.community;

import com.daelim.kbo.member.Member;
import com.daelim.kbo.member.MemberRepository;
import com.daelim.kbo.member.TeamCode;
import java.time.Instant;
import java.time.temporal.ChronoUnit;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;
import org.springframework.boot.ApplicationArguments;
import org.springframework.boot.ApplicationRunner;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.context.annotation.Profile;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Transactional;

/** Local preview data, inserted once with real comment and like records. */
@Component
@Profile("local")
@ConditionalOnProperty(name="kbo.community.demo-enabled", havingValue="true")
public class CommunityDemoInitializer implements ApplicationRunner {
    private static final String MARKER = "_kbo_demo_author";
    private final MemberRepository members;
    private final PostRepository posts;
    private final CommentRepository comments;
    private final PostLikeRepository likes;
    private final PasswordEncoder passwords;

    public CommunityDemoInitializer(MemberRepository members, PostRepository posts,
            CommentRepository comments, PostLikeRepository likes, PasswordEncoder passwords) {
        this.members=members; this.posts=posts; this.comments=comments; this.likes=likes; this.passwords=passwords;
    }

    @Override @Transactional
    public void run(ApplicationArguments args) {
        if (members.existsByUsername(MARKER)) return;
        List<Member> authors=new ArrayList<>();
        for (int i=0; i<6; i++) {
            String username=i==0?MARKER:"demo_"+UUID.randomUUID().toString().replace("-", "").substring(0,20);
            authors.add(members.save(new Member(username, passwords.encode(UUID.randomUUID().toString()),
                    new String[]{"야구입문자","주말직관러","기록보는팬","야구한스푼","응원석주민","가성비탐험가"}[i]+" (예시)", username+"@example.invalid")));
        }
        String[][] samples={
            {"처음 야구 보러 가는데 어떤 자리 추천하시나요?", "처음 직관을 준비 중이에요. 경기 흐름을 보기 좋은 자리와 챙겨 가면 좋은 물건을 알려주세요."},
            {"연봉보다 활약! 가성비 순위 같이 살펴봐요", "선수 순위에서 연봉과 성적을 함께 보니 새로운 선수를 발견하게 되네요. 여러분이 주목하는 선수는 누구인가요?"},
            {"타율과 출루율, 처음 보는 팬을 위한 질문", "안타를 치는 것과 볼넷으로 나가는 것의 차이가 궁금했어요. 지표정리를 보면서 하나씩 배워보려고 합니다."},
            {"이번 주말 직관 준비물 체크리스트", "모자, 물, 보조배터리, 그리고 응원할 마음! 다른 팬분들의 직관 준비물도 궁금합니다."},
            {"투수 가성비를 볼 때 어떤 기록을 먼저 보나요?", "투구 이닝과 연봉을 함께 비교해 보고 있어요. 투수를 볼 때 중요하게 생각하는 기록을 이야기해 주세요."},
            {"우리 팀 응원가 중 가장 좋아하는 곡은?", "응원석에서 다 같이 부르면 더 신나는 응원가가 있죠. 가장 좋아하는 응원 순간을 들려주세요."},
            {"선수 두 명 비교 기능 써봤어요", "전체 순위표에서 선수를 선택하고 비교하면 연봉과 분석 지표를 나란히 볼 수 있어서 편하네요."},
            {"야구 입문자를 위한 자유로운 질문방", "야구 규칙부터 기록 보는 방법까지, 처음이라 궁금한 내용을 편하게 남겨주세요."}
        };
        TeamCode[] teams={null,TeamCode.KIA,null,TeamCode.LG,null,TeamCode.LOTTE,TeamCode.HANWHA,null};
        int[] reactions={5,4,3,3,2,1,0,0};
        Instant now=Instant.now();
        for(int i=0;i<samples.length;i++) {
            Post p=new Post(authors.get(i%authors.size()).getId(), new CommunityRequests.PostInput(
                    "[예시] "+samples[i][0], samples[i][1]+"\n\n홈 화면과 게시판을 확인하기 위한 예시 게시글입니다.",teams[i]));
            p.createdAt=now.minus(i*37L,ChronoUnit.MINUTES); p.updatedAt=p.createdAt;
            posts.saveAndFlush(p);
            for(int j=0;j<reactions[i];j++)likes.save(new PostLike(p.id,authors.get(j).getId()));
            p.likeCount=reactions[i];
            for(int j=0;j<2;j++) {
                Comment c=new Comment(p.id,authors.get((i+j+1)%authors.size()).getId(),
                        j==0?"[예시 댓글] 저도 궁금했던 내용이에요. 같이 이야기해요!":"[예시 댓글] 선수 상세와 지표정리도 함께 보시면 도움이 돼요.");
                c.createdAt=c.updatedAt=p.createdAt.plusSeconds(10+j*10L); comments.save(c);
            }
            p.commentCount=2;
        }
    }
}
