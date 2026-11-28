package app.wakhan.music;
public final class EdgeInsetsTest {
    private static void check(int expected,int sdk,int nav,int ime,boolean visible) {
        int actual=WakhanEdgeInsets.bottomMargin(sdk,nav,ime,visible);
        if(actual!=expected)throw new AssertionError("sdk="+sdk+" actual="+actual+" expected="+expected);
    }
    public static void main(String[] args) {
        for(int sdk:new int[]{24,26,28,29}) {
            check(24,sdk,24,0,false);check(0,sdk,24,320,true);
            check(0,sdk,0,280,true);check(24,sdk,24,0,false);
        }
        for(int sdk:new int[]{30,33,35,36}) {
            check(24,sdk,24,0,false);check(320,sdk,24,320,true);
            check(280,sdk,0,280,true);check(24,sdk,24,0,false);
        }
        check(0,36,-10,-20,false);
        System.out.println("PASS 33 native keyboard/navigation geometry cases (Android API 24–36)");
    }
}
