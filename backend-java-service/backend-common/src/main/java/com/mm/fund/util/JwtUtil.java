package com.mm.fund.util;

import io.jsonwebtoken.Claims;
import io.jsonwebtoken.Jwts;
import io.jsonwebtoken.SignatureAlgorithm;
import io.jsonwebtoken.security.Keys;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.security.core.GrantedAuthority;
import org.springframework.security.core.authority.SimpleGrantedAuthority;
import org.springframework.stereotype.Component;

import java.security.Key;
import java.util.stream.Collectors;
import java.util.Date;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.function.Function;

@Component
public class JwtUtil {

    @Value("${jwt.secret:mySecretKeyForFundMarketplace}")
    private String SECRET_KEY;

    @Value("${jwt.access-token-expiration:900000}") // 15 minutes in milliseconds
    private Long ACCESS_TOKEN_EXPIRATION;

    @Value("${jwt.refresh-token-expiration:604800000}") // 7 days in milliseconds
    private Long REFRESH_TOKEN_EXPIRATION;

    // Distinguishes access from refresh tokens, so a 7-day refresh token cannot be used as an access token.
    private static final String TOKEN_TYPE_CLAIM = "type";
    private static final String ACCESS_TYPE = "access";
    private static final String REFRESH_TYPE = "refresh";

    private Key getSigningKey() {
        return Keys.hmacShaKeyFor(SECRET_KEY.getBytes());
    }

    public String extractUsername(String token) {
        return extractClaim(token, Claims::getSubject);
    }

    public Date extractExpiration(String token) {
        return extractClaim(token, Claims::getExpiration);
    }

    public List<GrantedAuthority> extractAuthorities(String token) {
        final Claims claims = extractAllClaims(token);
        List<String> authorities = claims.get("authorities", List.class);
        if (authorities != null) {
            return authorities.stream().map(SimpleGrantedAuthority::new).collect(Collectors.toList());
        }
        return List.of();
    }

    public <T> T extractClaim(String token, Function<Claims, T> claimsResolver) {
        final Claims claims = extractAllClaims(token);
        return claimsResolver.apply(claims);
    }

    private Claims extractAllClaims(String token) {
        return Jwts.parserBuilder()
                .setSigningKey(getSigningKey())
                .build()
                .parseClaimsJws(token)
                .getBody();
    }

    private Boolean isTokenExpired(String token) {
        return extractExpiration(token).before(new Date());
    }

    public String generateAccessToken(String username, List<String> authorities) {
        return generateAccessToken(username, null, authorities);
    }

    public String generateAccessToken(String username, Long userId, List<String> authorities) {
        Map<String, Object> claims = new HashMap<>();
        claims.put("authorities", authorities);
        claims.put(TOKEN_TYPE_CLAIM, ACCESS_TYPE);
        if (userId != null) {
            claims.put("userId", userId);
        }
        return createToken(claims, username, ACCESS_TOKEN_EXPIRATION);
    }

    public String generateRefreshToken(String username, List<String> authorities) {
        Map<String, Object> claims = new HashMap<>();
        claims.put("authorities", authorities);
        claims.put(TOKEN_TYPE_CLAIM, REFRESH_TYPE);
        return createToken(claims, username, REFRESH_TOKEN_EXPIRATION);
    }

    private String createToken(Map<String, Object> claims, String subject, Long expiration) {
        return Jwts.builder()
                .setClaims(claims)
                .setSubject(subject)
                .setIssuedAt(new Date(System.currentTimeMillis()))
                .setExpiration(new Date(System.currentTimeMillis() + expiration))
                .signWith(getSigningKey(), SignatureAlgorithm.HS256)
                .compact();
    }

    public Boolean validateToken(String token, String username) {
        final String extractedUsername = extractUsername(token);
        return (extractedUsername.equals(username) && !isTokenExpired(token));
    }

    /** An access token is any valid token that is not a refresh token. */
    public Boolean validateAccessToken(String token, String username) {
        return validateToken(token, username) && !REFRESH_TYPE.equals(extractClaim(token, c -> c.get(TOKEN_TYPE_CLAIM)));
    }

    public Boolean validateRefreshToken(String token, String username) {
        return validateToken(token, username) && !ACCESS_TYPE.equals(extractClaim(token, c -> c.get(TOKEN_TYPE_CLAIM)));
    }

    /** The userId claim of an "Authorization: Bearer ..." header, or null if there is none. */
    public Long extractUserIdFromBearer(String authorizationHeader) {
        if (authorizationHeader == null || !authorizationHeader.startsWith("Bearer ")) {
            return null;
        }
        return extractUserId(authorizationHeader.substring(7));
    }

    public Long extractUserId(String token) {
        final Claims claims = extractAllClaims(token);
        Object userId = claims.get("userId");
        if (userId instanceof Number) {
            return ((Number) userId).longValue();
        }
        return null;
    }
}