package app.firetvremote.launcher;

import java.util.ArrayList;
import java.util.List;

/**
 * Row edits made with the TV remote. A saved row holds six apps; anything beyond that is
 * unassigned again and CatalogRows shows it after the configured apps.
 */
final class TileEdits {
    static final int ROW_SIZE = 6;
    private TileEdits() {}

    static boolean canShift(List<List<String>> rows, int row, int column, int delta) {
        int target = column + delta;
        return column < ROW_SIZE && target >= 0 && target < Math.min(ROW_SIZE, rows.get(row).size());
    }

    static List<List<String>> shift(List<List<String>> rows, int row, int column, int delta) {
        List<List<String>> next = copy(rows);
        if (canShift(rows, row, column, delta))
            java.util.Collections.swap(next.get(row), column, column + delta);
        return limit(next);
    }

    static List<List<String>> moveTo(List<List<String>> rows, int row, int column, int targetRow, int targetColumn) {
        List<List<String>> next = copy(rows);
        String pkg = next.get(row).remove(column);
        List<String> target = next.get(targetRow);
        target.add(Math.max(0, Math.min(targetColumn, Math.min(target.size(), ROW_SIZE - 1))), pkg);
        return limit(next);
    }

    private static List<List<String>> copy(List<List<String>> rows) {
        List<List<String>> next = new ArrayList<>();
        for (List<String> row : rows) next.add(new ArrayList<>(row));
        return next;
    }

    private static List<List<String>> limit(List<List<String>> rows) {
        for (List<String> row : rows) while (row.size() > ROW_SIZE) row.remove(ROW_SIZE);
        return rows;
    }
}
