package com.mm.fund.common.aspect;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;
import jakarta.servlet.http.HttpServletRequest;
import org.aspectj.lang.ProceedingJoinPoint;
import org.aspectj.lang.annotation.Around;
import org.aspectj.lang.annotation.Aspect;
import org.aspectj.lang.annotation.Pointcut;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.slf4j.MDC;
import org.springframework.stereotype.Component;
import org.springframework.web.context.request.RequestContextHolder;
import org.springframework.web.context.request.ServletRequestAttributes;

@Aspect
@Component
public class WebLogAspect {

    private static final Logger logger = LoggerFactory.getLogger(WebLogAspect.class);
    private final ObjectMapper objectMapper = new ObjectMapper();

    @Pointcut("execution(public * com.mm.fund..*.controller..*.*(..))")
    public void webLog() {
    }

    @Around("webLog()")
    public Object doAround(ProceedingJoinPoint proceedingJoinPoint) throws Throwable {
        ServletRequestAttributes attributes = (ServletRequestAttributes) RequestContextHolder.getRequestAttributes();
        if (attributes == null) {
            return proceedingJoinPoint.proceed();
        }
        HttpServletRequest request = attributes.getRequest();
        
        long startTime = System.currentTimeMillis();
        
        // Record request information
        logger.info("URL: {}, HTTP_METHOD: {}, IP: {}, CLASS_METHOD: {}.{}",
                request.getRequestURL().toString(),
                request.getMethod(),
                getClientIpAddress(request),
                proceedingJoinPoint.getSignature().getDeclaringTypeName(),
                proceedingJoinPoint.getSignature().getName());

        try {
            // Record request parameters (sensitive information needs masking)
            String requestArgs = maskSensitiveData(objectMapper.writeValueAsString(proceedingJoinPoint.getArgs()));
            logger.info("REQUEST_ARGS: {}", requestArgs);
            
            // Execute target method
            Object result = proceedingJoinPoint.proceed();
            
            // Record response result and execution time
            long endTime = System.currentTimeMillis();
            logger.info("RESPONSE: {}, SPEND_TIME: {}ms", 
                    maskSensitiveData(objectMapper.writeValueAsString(result)), 
                    (endTime - startTime));
            
            return result;
        } catch (Throwable throwable) {
            // Record exception information
            long endTime = System.currentTimeMillis();
            logger.error("METHOD_EXECUTION_ERROR: {}.{} , ERROR: {}, SPEND_TIME: {}ms", 
                    proceedingJoinPoint.getSignature().getDeclaringTypeName(),
                    proceedingJoinPoint.getSignature().getName(),
                    throwable.getMessage(),
                    (endTime - startTime), 
                    throwable);
            throw throwable;
        }
    }

    /**
     * Get client real IP address (considering proxy)
     */
    private String getClientIpAddress(HttpServletRequest request) {
        String xForwardedFor = request.getHeader("X-Forwarded-For");
        if (xForwardedFor != null && !xForwardedFor.isEmpty() && !"unknown".equalsIgnoreCase(xForwardedFor)) {
            // Handle multiple IP addresses, take the first non-unknown valid IP
            int index = xForwardedFor.indexOf(",");
            if (index != -1) {
                return xForwardedFor.substring(0, index);
            } else {
                return xForwardedFor;
            }
        }

        String xRealIp = request.getHeader("X-Real-IP");
        if (xRealIp != null && !xRealIp.isEmpty() && !"unknown".equalsIgnoreCase(xRealIp)) {
            return xRealIp;
        }

        return request.getRemoteAddr();
    }
    
    /**
     * Sensitive data masking
     */
    private String maskSensitiveData(String data) {
        if (data == null) {
            return null;
        }
        
        // Mask sensitive fields like password, phone number, etc.
        return data.replaceAll("(\"password\"\\s*:\\s*\")[^\"]*(\")", "$1***$2")
                   .replaceAll("(\"mobile\"\\s*:\\s*\")[^,}]*([,}])", "$1***$2")
                   .replaceAll("(\"phone\"\\s*:\\s*\")[^,}]*([,}])", "$1***$2")
                   .replaceAll("(\"idCard\"\\s*:\\s*\")[^,}]*([,}])", "$1***$2")
                   .replaceAll("(\"bankCard\"\\s*:\\s*\")[^,}]*([,}])", "$1***$2");
    }
}
