package com.mm.fund.admin.mapper;

import com.mm.fund.common.entity.Permission;
import org.apache.ibatis.annotations.Mapper;

import java.util.List;

@Mapper
public interface PermissionMapper {

    List<Permission> findAll();
}
