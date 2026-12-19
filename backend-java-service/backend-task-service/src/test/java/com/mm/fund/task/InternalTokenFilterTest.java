package com.mm.fund.task;

import org.junit.jupiter.api.Test;
import org.springframework.mock.web.MockFilterChain;
import org.springframework.mock.web.MockHttpServletRequest;
import org.springframework.mock.web.MockHttpServletResponse;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;

class InternalTokenFilterTest {

    private MockHttpServletResponse run(InternalTokenFilter filter, String path, String token, MockFilterChain chain)
            throws Exception {
        MockHttpServletRequest request = new MockHttpServletRequest("POST", path);
        request.setRequestURI(path);
        if (token != null) {
            request.addHeader("X-Internal-Token", token);
        }
        MockHttpServletResponse response = new MockHttpServletResponse();
        filter.doFilter(request, response, chain);
        return response;
    }

    @Test
    void schedulingWithoutTheServiceTokenIsRejected() throws Exception {
        MockFilterChain chain = new MockFilterChain();
        MockHttpServletResponse response = run(new InternalTokenFilter("s3cret"), "/api/tasks/schedule", null, chain);
        assertEquals(401, response.getStatus());
        assertNull(chain.getRequest());   // never reached the controller
    }

    @Test
    void wrongTokenIsRejected() throws Exception {
        MockFilterChain chain = new MockFilterChain();
        assertEquals(401, run(new InternalTokenFilter("s3cret"), "/api/tasks/pause/g/n", "guess", chain).getStatus());
    }

    @Test
    void noConfiguredTokenRejectsEverything() throws Exception {
        MockFilterChain chain = new MockFilterChain();
        assertEquals(401, run(new InternalTokenFilter(""), "/api/tasks/schedule", "", chain).getStatus());
    }

    @Test
    void serviceTokenIsAccepted() throws Exception {
        MockFilterChain chain = new MockFilterChain();
        assertEquals(200, run(new InternalTokenFilter("s3cret"), "/api/tasks/schedule", "s3cret", chain).getStatus());
        assertNotNull(chain.getRequest());
    }

    @Test
    void healthCheckDoesNotNeedTheToken() throws Exception {
        MockFilterChain chain = new MockFilterChain();
        assertEquals(200, run(new InternalTokenFilter("s3cret"), "/actuator/health", null, chain).getStatus());
    }
}
