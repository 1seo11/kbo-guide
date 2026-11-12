package com.daelim.kbo.member;
public enum TeamCode {
    KIA("KIA 타이거즈"), SAMSUNG("삼성 라이온즈"), LG("LG 트윈스"), DOOSAN("두산 베어스"),
    KT("KT 위즈"), SSG("SSG 랜더스"), LOTTE("롯데 자이언츠"), HANWHA("한화 이글스"),
    NC("NC 다이노스"), KIWOOM("키움 히어로즈");
    private final String displayName;
    TeamCode(String displayName){this.displayName=displayName;}
    public String getDisplayName(){return displayName;}
}
