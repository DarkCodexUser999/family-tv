package app.firetvremote.launcher;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;

/** Opens the home screen after a restart, only when chosen in Family TV settings. */
public final class BootReceiver extends BroadcastReceiver {
    static final String PREFS = "startup", OPEN_ON_BOOT = "open-on-boot";

    @Override public void onReceive(Context context, Intent intent) {
        if (!Intent.ACTION_BOOT_COMPLETED.equals(intent.getAction())
                || !context.getSharedPreferences(PREFS, Context.MODE_PRIVATE).getBoolean(OPEN_ON_BOOT, false)) return;
        try {
            context.startActivity(new Intent(context, LauncherActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
        } catch (RuntimeException refused) {
            android.util.Log.w("FamilyTV", "Could not open after restart", refused);
        }
    }
}
