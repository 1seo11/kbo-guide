package com.daelim.kbo.player;
public final class KoreanSearch {
    private static final String INITIALS="ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ";
    private KoreanSearch() {}
    public static String initials(String value) {
        var result=new StringBuilder();
        for(char c:value.toCharArray()) result.append(c>='가'&&c<='힣'?INITIALS.charAt((c-'가')/588):c);
        return result.toString();
    }
}
