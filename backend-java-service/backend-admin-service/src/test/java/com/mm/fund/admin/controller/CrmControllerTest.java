package com.mm.fund.admin.controller;

import com.mm.fund.admin.client.UserFeignClient;
import com.mm.fund.common.entity.User;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

@ExtendWith(MockitoExtension.class)
class CrmControllerTest {

    @Mock
    private UserFeignClient userFeignClient;

    @InjectMocks
    private CrmController crmController;

    @Test
    void testGetUser() {
        User user = new User();
        user.setUsername("customer");
        when(userFeignClient.getUserByUsername("customer")).thenReturn(user);

        User result = crmController.getUser("customer");

        assertNotNull(result);
        assertEquals("customer", result.getUsername());
        verify(userFeignClient).getUserByUsername("customer");
    }
}
