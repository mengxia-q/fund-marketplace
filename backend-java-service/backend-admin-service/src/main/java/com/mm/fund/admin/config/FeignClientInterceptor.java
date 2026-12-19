package com.mm.fund.admin.config;

import com.mm.fund.util.InternalServiceToken;
import feign.RequestInterceptor;
import feign.RequestTemplate;
import jakarta.servlet.http.HttpServletRequest;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Component;
import org.springframework.web.context.request.RequestContextHolder;
import org.springframework.web.context.request.ServletRequestAttributes;

@Component
public class FeignClientInterceptor implements RequestInterceptor {

    private final String internalToken;

    public FeignClientInterceptor(@Value("${internal.service-token:}") String internalToken) {
        this.internalToken = internalToken;
    }

    @Override
    public void apply(RequestTemplate template) {
        // Internal endpoints (task scheduling, user list) accept only the shared service token.
        if (!template.headers().containsKey(InternalServiceToken.HEADER)) {
            template.header(InternalServiceToken.HEADER, internalToken);
        }
        ServletRequestAttributes attributes = (ServletRequestAttributes) RequestContextHolder.getRequestAttributes();
        if (attributes != null) {
            HttpServletRequest request = attributes.getRequest();
            String authorizationHeader = request.getHeader("Authorization");
            if (authorizationHeader != null && !template.headers().containsKey("Authorization")) {
                template.header("Authorization", authorizationHeader);
            }
        }
    }
}
