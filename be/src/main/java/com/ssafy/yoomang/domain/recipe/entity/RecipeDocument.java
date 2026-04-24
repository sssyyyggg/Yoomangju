//package com.ssafy.yoomang.domain.recipe.entity;
//
//import lombok.Getter;
//import org.springframework.data.annotation.Id;
//import org.springframework.data.mongodb.core.mapping.Document;
//import org.springframework.data.mongodb.core.mapping.Field;
//import java.util.List;
//
//@Getter
//@Document(collection = "recipes_v3") // 실제 몽고DB 컬렉션 이름
//public class RecipeDocument {
//
//    @Id
//    private String id; // "V3_GHGD_026"
//
//    private String title;
//    private String source;
//
//    @Field("trs_text")
//    private String trsText;
//
//    // JSON 구조를 그대로 담아낼 내부 정적 클래스 또는 별도 DTO로 구성
//    private List<ProcessStep> process;
//    private MetaData meta;
//
//    // (내부 클래스 생략: ProcessStep, MetaData 등 JSON 구조에 맞춰 선언)
//}
