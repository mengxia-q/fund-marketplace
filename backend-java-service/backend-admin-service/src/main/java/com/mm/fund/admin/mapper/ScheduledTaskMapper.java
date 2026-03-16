package com.mm.fund.admin.mapper;

import com.mm.fund.common.entity.ScheduledTask;
import org.apache.ibatis.annotations.Mapper;

import java.util.List;

@Mapper
public interface ScheduledTaskMapper {
    ScheduledTask findById(Long id);
    List<ScheduledTask> findAll();
    void insert(ScheduledTask task);
    void update(ScheduledTask task);
    void delete(Long id);
}
