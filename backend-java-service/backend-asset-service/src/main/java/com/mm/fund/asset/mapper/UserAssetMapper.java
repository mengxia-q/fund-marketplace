package com.mm.fund.asset.mapper;

import com.mm.fund.common.entity.UserAsset;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;

import java.util.List;

@Mapper
public interface UserAssetMapper {

    UserAsset findByUserIdAndFundCode(@Param("userId") Long userId, @Param("fundCode") String fundCode);

    List<UserAsset> findByUserId(Long userId);

    int insert(UserAsset userAsset);

    int update(UserAsset userAsset);

    List<UserAsset> findAll();

    List<UserAsset> findAssetsByPartition(@Param("minId") long minId, @Param("maxId") long maxId);

    Long findMinId();

    Long findMaxId();

    void delete(Long id);
}
