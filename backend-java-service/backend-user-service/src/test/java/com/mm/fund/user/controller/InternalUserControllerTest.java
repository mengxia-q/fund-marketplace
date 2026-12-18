package com.mm.fund.user.controller;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.mm.fund.common.entity.User;
import com.mm.fund.user.service.UserService;
import org.junit.jupiter.api.Test;
import org.springframework.web.server.ResponseStatusException;

import java.util.List;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

class InternalUserControllerTest {

    private final UserService userService = mock(UserService.class);

    @Test
    void customerListRequiresTheInternalToken() {
        InternalUserController controller = new InternalUserController(userService, "secret");
        assertThrows(ResponseStatusException.class, () -> controller.getAllUsers(null));
        assertThrows(ResponseStatusException.class, () -> controller.getAllUsers("wrong"));
        verifyNoInteractions(userService);
    }

    @Test
    void customerListWithTheInternalToken() {
        when(userService.findAll()).thenReturn(List.of(new User()));
        InternalUserController controller = new InternalUserController(userService, "secret");
        assertEquals(1, controller.getAllUsers("secret").size());
    }

    @Test
    void noTokenConfiguredMeansNoAccess() {
        InternalUserController controller = new InternalUserController(userService, "");
        assertThrows(ResponseStatusException.class, () -> controller.getAllUsers(""));
    }

    @Test
    void passwordHashIsNeverSerializedButIsAcceptedOnInput() throws Exception {
        ObjectMapper mapper = new ObjectMapper().findAndRegisterModules();
        User user = new User();
        user.setUsername("user1");
        user.setPassword("$2a$10$hash");
        String json = mapper.writeValueAsString(user);
        assertFalse(json.contains("password"), json);
        assertFalse(json.contains("$2a$"), json);

        User parsed = mapper.readValue("{\"username\":\"u\",\"password\":\"pw123456\"}", User.class);
        assertEquals("pw123456", parsed.getPassword());
    }
}
