set -e
for arm in "$@";do
 d=16; pf=0; export FLAGS=""; src=base/core
 case $arm in
 compact|both) src=work/$arm; export FLAGS=-DBS_PROJECTION_TAGS;;
 split) src=work/split;;
 d8) d=8;; d32) d=32;; pf2) pf=2;; pf1) pf=1;; esac
 bash out/test/build.sh "$src" work/$arm-obj $d $pf >work/$arm.log 2>&1 || { tail work/$arm.log; exit 1; }
 echo $arm
done
