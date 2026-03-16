package com.mm.fund.config;

import com.mm.fund.util.JwtUtil;
import io.jsonwebtoken.ExpiredJwtException;
import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.security.authentication.UsernamePasswordAuthenticationToken;
import org.springframework.security.core.GrantedAuthority;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.security.core.userdetails.UserDetails;
import org.springframework.security.core.userdetails.UserDetailsService;
import org.springframework.security.web.authentication.WebAuthenticationDetailsSource;
import org.springframework.stereotype.Component;
import org.springframework.util.AntPathMatcher;
import org.springframework.util.StringUtils;
import org.springframework.web.filter.OncePerRequestFilter;

import java.io.IOException;
import java.util.Arrays;
import java.util.List;

@Component
public class JwtAuthenticationTokenFilter extends OncePerRequestFilter {

    private static final Logger logger = LoggerFactory.getLogger(JwtAuthenticationTokenFilter.class);

    private final JwtUtil jwtUtil;
    private final AntPathMatcher pathMatcher = new AntPathMatcher();
    private final List<String> publicPaths = Arrays.asList(
            "/admin/user/register",
            "/admin/user/login",
            "/admin/user/refresh",
            "/public/user/**",
            "/public/product/**",
            "/public/order/**",
            "/public/asset/**",
            "/api/tasks/**", // Allow Task Service endpoints
            "/actuator/**" // Allow health check endpoints
    );

    public JwtAuthenticationTokenFilter(JwtUtil jwtUtil) {
        this.jwtUtil = jwtUtil;
    }

    @Override
    protected void doFilterInternal(HttpServletRequest request, HttpServletResponse response, FilterChain chain)
            throws ServletException, IOException {

        String requestURI = request.getRequestURI();
        logger.info("Processing request: {}", requestURI);

        if (isPublicPath(requestURI)) {
            logger.info("Public path matched: {}", requestURI);
            chain.doFilter(request, response);
            return;
        } else {
            logger.info("Not a public path: {}", requestURI);
        }

        try {
            String jwt = parseJwt(request);
            if (jwt != null && jwtUtil.validateToken(jwt, jwtUtil.extractUsername(jwt))) {
                String username = jwtUtil.extractUsername(jwt);

                // Extract authorities (roles/permissions) from JWT
                List<GrantedAuthority> authorities = jwtUtil.extractAuthorities(jwt);

                logger.info("User: {}, Authorities: {}", username, authorities);

                UsernamePasswordAuthenticationToken authToken = new UsernamePasswordAuthenticationToken(
                        username, null, authorities);

                authToken.setDetails(new WebAuthenticationDetailsSource().buildDetails(request));

                SecurityContextHolder.getContext().setAuthentication(authToken);
            }
        } catch (Exception e) {
            logger.error("Cannot set user authentication: {}", e);
        }

        chain.doFilter(request, response);
    }

    private boolean isPublicPath(String path) {
        return publicPaths.stream().anyMatch(p -> pathMatcher.match(p, path));
    }

    private String parseJwt(HttpServletRequest request) {
        String headerAuth = request.getHeader("Authorization");

        if (StringUtils.hasText(headerAuth) && headerAuth.startsWith("Bearer ")) {
            return headerAuth.substring(7);
        }

        return null;
    }
}