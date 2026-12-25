#!/bin/bash
# Runs the tests on the booted phone and brings back what they said and saw.
mkdir -p out; adb root; sleep 3; adb wait-for-device
adb install -r -g app.apk || exit 1; adb install -r -g test.apk || exit 1
# The test phone's own home screen can hang while it starts: its message would lie over the app.
adb shell settings put global hide_error_dialogs 1; adb shell am broadcast -a android.intent.action.CLOSE_SYSTEM_DIALOGS > /dev/null 2>&1; adb shell input keyevent 3; sleep 5
adb logcat -c
pick=""; [ -n "$TESTS" ] && pick="-e class $TESTS"
[ -n "$LOCALES" ] && pick="$pick -e languages $LOCALES"
if [ "$TESTS" = "none" ]; then echo "OK (none asked)" > out/raw.txt; else timeout 1300 adb shell am instrument -w -r $pick im.snapapp.longscreenshot.test/androidx.test.runner.AndroidJUnitRunner > out/raw.txt; fi
adb logcat -d > out/logcat.txt
grep LONGTEST out/logcat.txt | sed 's/.*LONGTEST: //' > out/said.txt; cat out/said.txt
adb pull /sdcard/Download/demo.mp4 out/ > /dev/null 2>&1
adb pull /sdcard/Android/data/im.snapapp.longscreenshot/files/shots out/ > /dev/null 2>&1
grep -E "^(OK|Tests run|INSTRUMENTATION_STATUS: (test|stack)=|INSTRUMENTATION_STATUS_CODE: -|FAILURES|Process crashed)|Error|Exception" out/raw.txt | head -60
grep -E "FATAL EXCEPTION" -A 25 out/logcat.txt | head -80
grep -q "^OK (" out/raw.txt; good=$?
if [ -f release.apk ] && [ "$RELEASE" = "true" ]; then pip install -q pillow; python3 smoke.py; [ $? -eq 0 ] || good=1; fi
if [ -f release.apk ] && [ "$RELEASE" = "real" ]; then pip install -q pillow numpy; python3 real.py; [ $? -eq 0 ] || good=1; fi
exit $good
