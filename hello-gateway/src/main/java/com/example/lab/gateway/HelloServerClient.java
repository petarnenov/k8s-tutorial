package com.example.lab.gateway;

import com.example.lab.request.RequestId;
import io.micronaut.http.annotation.Get;
import io.micronaut.http.annotation.Header;
import io.micronaut.http.client.annotation.Client;

@Client("${hello-server.url}")
public interface HelloServerClient {
    @Get("/")
    String hello(@Header(RequestId.HEADER) String requestId);
}
