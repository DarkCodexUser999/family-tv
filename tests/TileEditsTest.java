package app.firetvremote.launcher;

import java.util.*;

public final class TileEditsTest {
    static int checks;
    static void check(boolean ok, String name) { if (!ok) throw new AssertionError(name); checks++; }
    static List<List<String>> rows(String... text) {
        List<List<String>> rows = new ArrayList<>();
        for (String row : text) rows.add(new ArrayList<>(row.isEmpty()
                ? Collections.<String>emptyList() : Arrays.asList(row.split(" "))));
        return rows;
    }

    public static void main(String[] args) {
        List<List<String>> start = rows("a b c", "d e");
        check(TileEdits.shift(start, 0, 1, -1).equals(rows("b a c", "d e")), "left");
        check(TileEdits.shift(start, 0, 1, 1).equals(rows("a c b", "d e")), "right");
        check(!TileEdits.canShift(start, 0, 0, -1) && !TileEdits.canShift(start, 0, 2, 1), "edges");
        check(start.equals(rows("a b c", "d e")), "input untouched");
        check(TileEdits.moveTo(start, 1, 1, 0, 0).equals(rows("e a b c", "d")), "to front");
        check(TileEdits.moveTo(start, 0, 2, 1, 2).equals(rows("a b", "d e c")), "row below, clamped");
        check(TileEdits.moveTo(rows("a", "b"), 0, 0, 1, 0).equals(rows("", "a b")), "row emptied");
        List<List<String>> full = rows("a b c d e f", "g h");
        check(TileEdits.moveTo(full, 1, 0, 0, 0).equals(rows("g a b c d e", "h")), "full row overflows last app");
        List<List<String>> overflow = rows("a b c d e f g h");
        check(!TileEdits.canShift(overflow, 0, 5, 1) && !TileEdits.canShift(overflow, 0, 6, -1), "six saved places");
        check(TileEdits.moveTo(overflow, 0, 7, 0, 0).equals(rows("h a b c d e")), "overflow app to front");
        System.out.println("PASS: " + checks + " TV remote row edit checks");
    }
}
