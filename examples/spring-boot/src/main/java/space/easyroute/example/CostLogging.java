package space.easyroute.example;

import okhttp3.Response;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.ai.openai.http.okhttp.OpenAiHttpClientBuilderCustomizer;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

/** Spring AI reports tokens but not money, so the cost is taken from the response headers. */
@Configuration(proxyBeanMethods = false)
class CostLogging {

    private static final Logger log = LoggerFactory.getLogger(CostLogging.class);

    @Bean
    OpenAiHttpClientBuilderCustomizer costLogger() {
        return http -> http.interceptor(chain -> {
            Response response = chain.proceed(chain.request());
            log.info(
                    "EasyRoute request {}: status {}, cost {} USD",
                    response.header("X-Request-Id"),
                    response.code(),
                    response.header("X-EasyRoute-Cost", "unknown"));
            return response;
        });
    }
}
