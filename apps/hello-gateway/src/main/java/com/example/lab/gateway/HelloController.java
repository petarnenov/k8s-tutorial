package com.example.lab.gateway;

import com.example.lab.request.RequestId;
import io.micronaut.http.HttpRequest;
import io.micronaut.http.HttpResponse;
import io.micronaut.http.HttpStatus;
import io.micronaut.http.MediaType;
import io.micronaut.http.MutableHttpResponse;
import io.micronaut.http.annotation.Controller;
import io.micronaut.http.annotation.Get;
import io.micronaut.http.client.exceptions.HttpClientException;
import io.micronaut.scheduling.TaskExecutors;
import io.micronaut.scheduling.annotation.ExecuteOn;

@Controller
public class HelloController {
    private final HelloServerClient client;

    public HelloController(HelloServerClient client) {
        this.client = client;
    }

    @Get(value = "/api/hello", produces = MediaType.TEXT_PLAIN)
    @ExecuteOn(TaskExecutors.BLOCKING)
    public HttpResponse<String> hello(HttpRequest<?> request) {
        String requestId = RequestId.resolve(request.getHeaders().get(RequestId.HEADER));
        MutableHttpResponse<String> response;
        try {
            response = HttpResponse.ok(client.hello(requestId));
        } catch (HttpClientException error) {
            response = HttpResponse.<String>status(HttpStatus.BAD_GATEWAY)
                    .body("hello-server unavailable\n");
        }
        return response.header(RequestId.HEADER, requestId);
    }

    @Get(value = "/health", produces = MediaType.TEXT_PLAIN)
    public String health() {
        return "ok";
    }
}
