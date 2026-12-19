package com.mm.fund.task;

import com.mm.fund.util.InternalServiceToken;
import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Component;
import org.springframework.web.filter.OncePerRequestFilter;

import java.io.IOException;

/**
 * The task API schedules jobs that publish to any Kafka topic, so only other services may call it:
 * every /api/tasks request must carry the shared service token. Fails closed when none is configured.
 */
@Component
public class InternalTokenFilter extends OncePerRequestFilter {

    private final String token;

    public InternalTokenFilter(@Value("${internal.service-token:}") String token) {
        this.token = token;
    }

    @Override
    protected boolean shouldNotFilter(HttpServletRequest request) {
        return !request.getRequestURI().startsWith("/api/tasks");
    }

    @Override
    protected void doFilterInternal(HttpServletRequest request, HttpServletResponse response, FilterChain chain)
            throws ServletException, IOException {
        if (!InternalServiceToken.matches(token, request.getHeader(InternalServiceToken.HEADER))) {
            // Written directly: sendError would re-dispatch to /error, which Spring Security answers with 403.
            response.setStatus(HttpServletResponse.SC_UNAUTHORIZED);
            response.setContentType("application/json");
            response.getWriter().write("{\"error\":\"Internal service token required\"}");
            return;
        }
        chain.doFilter(request, response);
    }
}
