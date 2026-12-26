#!/system/bin/sh
echo BEFORE:
magisk --sqlite "SELECT * FROM policies;"
magisk --sqlite "INSERT OR REPLACE INTO policies (uid,policy,until,logging,notification) VALUES (2000,2,0,1,1);"
echo AFTER:
magisk --sqlite "SELECT * FROM policies;"
