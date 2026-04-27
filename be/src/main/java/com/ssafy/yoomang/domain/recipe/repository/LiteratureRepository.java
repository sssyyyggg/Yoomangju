package com.ssafy.yoomang.domain.recipe.repository;

import com.ssafy.yoomang.domain.recipe.entity.Literature;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

@Repository
public interface LiteratureRepository extends JpaRepository<Literature, Long> {
}