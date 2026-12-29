#!/usr/bin/env bash
# Run on the Linux PC after a failed 6.6 boot, with the phone either in
# Android (4.19 kernel, root) or in TWRP (with /data decrypted).
set -u
OUT="NETD_CRASH_$(date +%Y%m%d_%H%M%S)"

echo "Waiting for the phone (Android or recovery)..."
until state=$(adb get-state 2>/dev/null) && { [ "$state" = device ] || [ "$state" = recovery ]; }; do
    sleep 2
done
echo "Connected: $state"
mkdir -p "$OUT"

# Run one command on the phone as root. The command must not contain single quotes.
root() {
    if [ "$state" = recovery ]; then
        adb exec-out "$1"
    else
        adb exec-out "su -c '$1'"
    fi
}

root "id" | grep -q "uid=0" || { echo "No root on the phone (allow the su prompt for Shell, then rerun)."; exit 1; }

root "ls -l /data/tombstones /data/aee_exp" > "$OUT/listing.txt" 2>&1
root "tar -cf - -C /data tombstones 2>/dev/null" > "$OUT/tombstones.tar"
root "tar -cf - -C /data aee_exp 2>/dev/null" > "$OUT/aee_exp.tar"
root "tar -cf - -C /sys/fs pstore 2>/dev/null" > "$OUT/pstore.tar"
# Definition of the failing service (only readable while Android is running)
root "grep -rn -A10 netd1shot /system/etc/init /system_ext/etc/init /apex/com.android.tethering/etc 2>/dev/null" > "$OUT/netd1shot.rc.txt"
# logcat captured by boot66-logcat.sh during the 6.6 boot, if installed
root "cd /data/local/tmp && tar -cf - boot66_logcat* 2>/dev/null" > "$OUT/boot66_logcat.tar"
root "uname -a; getprop ro.build.fingerprint" > "$OUT/device.txt" 2>&1

mkdir -p "$OUT/tombstones_extracted"
tar -xf "$OUT/tombstones.tar" -C "$OUT/tombstones_extracted" 2>/dev/null
echo "----- netd tombstones -----"
found=$(grep -r -a -l -E "Cmdline: /system/bin/netd|>>> /system/bin/netd <<<" "$OUT/tombstones_extracted" 2>/dev/null)
if [ -n "$found" ]; then
    echo "$found"
    grep -r -a -h -A3 "Abort message" $found 2>/dev/null | head -40
else
    echo "None found. In TWRP this usually means /data is not decrypted: boot Android (4.19) and rerun."
fi

tar -czf "$OUT.tar.gz" "$OUT"
echo
echo "Send this file: $(pwd)/$OUT.tar.gz"
