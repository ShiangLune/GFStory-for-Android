#!/bin/bash
set -e
cd /root/work/app

BIN=/apex/com.android.webapp/bin/aapt2
AJAR=/root/work/sdk/android-34-ext12/android.jar
D8JAR=/root/work/sdk/android-14/lib/d8.jar
B=build

rm -rf $B
mkdir -p $B/gen $B/classes $B/dex

echo "== 1. aapt2 compile =="
$BIN compile --dir res -o $B/res.zip 2>&1 | grep -v linker || true

echo "== 2. aapt2 link =="
$BIN link -o $B/base.apk -I $AJAR --manifest AndroidManifest.xml \
  --java $B/gen --min-sdk-version 24 --target-sdk-version 34 \
  $B/res.zip 2>&1 | grep -v linker || true

echo "== 3. javac =="
javac -nowarn -source 8 -target 8 -encoding UTF-8 -cp $AJAR -d $B/classes \
  $(find src -name '*.java') $(find $B/gen -name 'R.java') 2>&1 | grep -v 'bootstrap\|警告\|warning' || true

echo "== 4. d8 =="
java -cp $D8JAR com.android.tools.r8.D8 --release --min-api 24 --lib $AJAR \
  --output $B/dex $(find $B/classes -name '*.class') 2>&1 | head -10 || true

echo "== 产物 =="
ls -lh $B/base.apk $B/dex/classes.dex 2>&1