#!/bin/bash
set -e
cd /root/work/app
AS=/root/work/sdk/android-14/lib/apksigner.jar
K=/root/work/release.jks

if [ ! -f $K ]; then
  echo "== 生成签名密钥 =="
  keytool -genkeypair -keystore $K -alias gfstory -keyalg RSA -keysize 2048 \
    -validity 10000 -storepass gfstory123 -keypass gfstory123 \
    -dname "CN=GFStory Offline, O=Local, C=CN" 2>&1 | tail -2
fi

cp build/base.apk build/unsigned.apk
(cd build && zip -q -j unsigned.apk dex/classes.dex)

echo "== 未签名内容 =="
unzip -l build/unsigned.apk | tail -8

echo "== 签名 =="
java -jar $AS sign --ks $K --ks-pass pass:gfstory123 --key-pass pass:gfstory123 \
  --v1-signing-enabled true --v2-signing-enabled true \
  --out build/app-signed.apk build/unsigned.apk 2>&1 | head -10

echo "== 验证 =="
java -jar $AS verify --print-certs build/app-signed.apk 2>&1 | head -6
ls -lh build/app-signed.apk