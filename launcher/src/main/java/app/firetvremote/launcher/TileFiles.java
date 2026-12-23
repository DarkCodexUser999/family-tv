package app.firetvremote.launcher;

/** Names for the rendered tile cache: one directory per app, one current file per tile size. */
final class TileFiles {
    private TileFiles() {}

    static String suffix(int width, int height) { return "-" + width + "x" + height + ".png"; }

    /** TV tiles and phone thumbnails share a directory and must not evict each other. */
    static boolean obsolete(String name, String current, int width, int height) {
        return !name.equals(current) && name.endsWith(suffix(width, height));
    }
}
