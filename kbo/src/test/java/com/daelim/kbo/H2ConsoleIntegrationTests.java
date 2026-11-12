package com.daelim.kbo;

import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import org.junit.jupiter.api.Test;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.web.server.LocalServerPort;
import org.springframework.test.context.ActiveProfiles;
import static org.assertj.core.api.Assertions.assertThat;

@ActiveProfiles("local")
@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT, properties = {
    "spring.datasource.url=jdbc:h2:mem:console-test;DB_CLOSE_DELAY=-1",
    "kbo.community.demo-enabled=false"
})
class H2ConsoleIntegrationTests {
    @LocalServerPort int port;
    private final HttpClient client = HttpClient.newBuilder()
        .followRedirects(HttpClient.Redirect.NORMAL).build();

    @Test void consoleIsAccessibleWhileMemberEndpointsRemainProtected() throws Exception {
        var console = request("/h2-console/", false);
        assertThat(console.statusCode()).isEqualTo(200);
        assertThat(console.body()).contains("H2 Console");
        assertThat(console.headers().firstValue("X-Frame-Options")).contains("SAMEORIGIN");
        assertThat(request("/h2-console/", true).statusCode()).isEqualTo(200);
        assertThat(request("/api/v1/me", false).statusCode()).isEqualTo(401);
        assertThat(request("/api/v1/community/posts", true).statusCode()).isEqualTo(403);
    }

    private HttpResponse<String> request(String path, boolean post) throws Exception {
        var builder = HttpRequest.newBuilder(URI.create("http://localhost:" + port + path));
        if (post) builder.POST(HttpRequest.BodyPublishers.noBody());
        return client.send(builder.build(), HttpResponse.BodyHandlers.ofString());
    }
}
