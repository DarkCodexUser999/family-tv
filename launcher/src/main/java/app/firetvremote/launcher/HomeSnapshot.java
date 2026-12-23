package app.firetvremote.launcher;

import java.io.*;
import java.util.*;

/** Last verified home layout, so a cold start can draw before PackageManager has been queried. */
final class HomeSnapshot {
    private static final int MAGIC = 0x46545631, MAX_TILES = 256;
    /** Own install stamp: an update may change packaged rows or launch rules. */
    final long build, rowsRevision, hiddenRevision;
    final List<List<CatalogEntry>> rows;

    HomeSnapshot(long build, long rowsRevision, long hiddenRevision, List<List<CatalogEntry>> rows) {
        this.build = build;
        this.rowsRevision = rowsRevision;
        this.hiddenRevision = hiddenRevision;
        this.rows = rows;
    }

    private byte[] encode() throws IOException {
        ByteArrayOutputStream bytes = new ByteArrayOutputStream();
        DataOutputStream out = new DataOutputStream(bytes);
        out.writeInt(MAGIC);
        out.writeLong(build);
        out.writeLong(rowsRevision);
        out.writeLong(hiddenRevision);
        out.writeInt(rows.size());
        for (List<CatalogEntry> row : rows) {
            out.writeInt(row.size());
            for (CatalogEntry entry : row) {
                out.writeUTF(entry.label);
                out.writeUTF(entry.route.pkg);
                out.writeUTF(entry.route.activity);
                out.writeUTF(entry.route.category);
                out.writeBoolean(entry.route.ownTask);
            }
        }
        out.flush();
        return bytes.toByteArray();
    }

    boolean sameAs(HomeSnapshot other) {
        if (other == null) return false;
        try { return Arrays.equals(encode(), other.encode()); }
        catch (IOException unencodable) { return false; }
    }

    /** Null for a missing or damaged file; the caller then loads the catalog as before. */
    static HomeSnapshot read(File file) {
        try (DataInputStream in = new DataInputStream(new BufferedInputStream(new FileInputStream(file)))) {
            if (in.readInt() != MAGIC) return null;
            long build = in.readLong(), rowsRevision = in.readLong(), hiddenRevision = in.readLong();
            int rowCount = in.readInt(), total = 0;
            if (rowCount < 1 || rowCount > CatalogRows.LIMIT) return null;
            List<List<CatalogEntry>> rows = new ArrayList<>();
            for (int i = 0; i < rowCount; i++) {
                int size = in.readInt();
                if (size < 1 || (total += size) > MAX_TILES || size > MAX_TILES) return null;
                List<CatalogEntry> row = new ArrayList<>();
                for (int j = 0; j < size; j++) {
                    String label = in.readUTF(), pkg = in.readUTF(), activity = in.readUTF(), category = in.readUTF();
                    Set<String> own = in.readBoolean() ? Collections.singleton(pkg) : Collections.<String>emptySet();
                    row.add(new CatalogEntry(label, LaunchRoute.build(pkg, activity, category, own)));
                }
                rows.add(row);
            }
            return in.read() == -1 ? new HomeSnapshot(build, rowsRevision, hiddenRevision, rows) : null;
        } catch (IOException | SecurityException damaged) {
            return null;
        }
    }

    boolean write(File file) {
        File temp = null;
        try {
            temp = File.createTempFile("home-", ".tmp", file.getParentFile());
            try (FileOutputStream out = new FileOutputStream(temp)) { out.write(encode()); }
            return temp.renameTo(file);
        } catch (IOException | SecurityException unavailable) {
            return false;
        } finally {
            if (temp != null) temp.delete();
        }
    }
}
