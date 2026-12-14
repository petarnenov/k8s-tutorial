package com.example.lab.request;

import java.util.UUID;
import java.util.regex.Pattern;

public final class RequestId {
    public static final String HEADER = "X-Request-ID";
    private static final Pattern VALID_ID = Pattern.compile("[A-Za-z0-9._-]{1,64}");

    private RequestId() {
    }

    public static String resolve(String received) {
        return received != null && VALID_ID.matcher(received).matches()
                ? received
                : UUID.randomUUID().toString();
    }
}
