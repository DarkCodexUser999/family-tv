package app.firetvremote.launcher;

import java.io.File;
import java.io.FileOutputStream;
import java.io.RandomAccessFile;
import java.nio.file.Files;
import java.util.*;

public final class HomeSnapshotTest {
    static int checks;
    static void check(boolean ok, String name) { if (!ok) throw new AssertionError(name); checks++; }

    static CatalogEntry entry(String pkg, String label, boolean ownTask) {
        return new CatalogEntry(label, LaunchRoute.build(pkg, "Main", "launcher",
                ownTask ? Collections.singleton(pkg) : Collections.<String>emptySet()));
    }

    public static void main(String[] args) throws Exception {
        File dir = Files.createTempDirectory("snapshot").toFile();
        File file = new File(dir, "home.bin");
        List<List<CatalogEntry>> rows = new ArrayList<>();
        rows.add(Arrays.asList(entry("tv.netflix", "Netflix", false), entry("in.hotstar", "जियो", true)));
        rows.add(Arrays.asList(entry("tv.youtube", "You\tTube\n", false)));
        HomeSnapshot saved = new HomeSnapshot(7, 3, 2, rows);

        check(HomeSnapshot.read(file) == null, "missing file");
        check(saved.write(file), "write");
        HomeSnapshot loaded = HomeSnapshot.read(file);
        check(loaded != null && saved.sameAs(loaded), "round trip");
        check(loaded.build == 7 && loaded.rowsRevision == 3 && loaded.hiddenRevision == 2, "stamps");
        check(loaded.rows.get(0).get(1).route.ownTask && !loaded.rows.get(0).get(0).route.ownTask, "launch flags");
        check(dir.list().length == 1, "no temporary file left");
        check(!saved.sameAs(new HomeSnapshot(7, 3, 2, rows.subList(0, 1))), "removed row detected");
        check(!saved.sameAs(new HomeSnapshot(8, 3, 2, rows)), "launcher update detected");
        check(!saved.sameAs(null), "nothing cached");

        try (RandomAccessFile raw = new RandomAccessFile(file, "rw")) { raw.setLength(raw.length() - 3); }
        check(HomeSnapshot.read(file) == null, "truncated file rejected");
        saved.write(file);
        try (FileOutputStream out = new FileOutputStream(file, true)) { out.write(1); }
        check(HomeSnapshot.read(file) == null, "trailing bytes rejected");
        try (FileOutputStream out = new FileOutputStream(file)) { out.write(new byte[]{1, 2, 3, 4, 5}); }
        check(HomeSnapshot.read(file) == null, "unknown format rejected");
        check(!saved.write(new File(dir, "missing/home.bin")), "unwritable location reported");

        String tv = "5-none" + TileFiles.suffix(365, 205);
        String phone = "5-none" + TileFiles.suffix(96, 54);
        check(!TileFiles.obsolete(phone, tv, 365, 205), "TV render keeps phone thumbnail");
        check(!TileFiles.obsolete(tv, phone, 96, 54), "phone render keeps TV tile");
        check(TileFiles.obsolete("4-none" + TileFiles.suffix(365, 205), tv, 365, 205), "old app version removed");
        check(!TileFiles.obsolete(tv, tv, 365, 205), "current tile kept");
        file.delete();
        dir.delete();
        System.out.println("PASS: " + checks + " startup snapshot and tile cache checks");
    }
}
