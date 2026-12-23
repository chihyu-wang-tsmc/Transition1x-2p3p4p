#!/usr/bin/env python3
"""把 archives/ 裡的分割壓縮檔還原成 Zenodo 18338077 的原始資料檔，並逐檔核對 MD5。

只用 Python 標準函式庫，Windows、macOS、Linux 都能跑：
    python restore.py                    # 只還原主資料集 2p3p4p 到 data/
    python restore.py all                # 三組全部還原
    python restore.py 2p3p4p tmc t1x     # 自選要還原的組
    python restore.py all --out 資料夾    # 還原到別的資料夾
"""
import argparse
import csv
import glob
import hashlib
import io
import lzma
import os
import shutil
import sys
import tarfile

HERE = os.path.dirname(os.path.abspath(__file__))
GROUPS = ("2p3p4p", "tmc", "t1x")


class Parts(io.RawIOBase):
    """把 xxx.part00、xxx.part01… 當成一個連續的檔案讀。"""

    def __init__(self, paths):
        self.paths = list(paths)
        self.cur = None

    def readable(self):
        return True

    def readinto(self, buf):
        while True:
            if self.cur is None:
                if not self.paths:
                    return 0
                path = self.paths.pop(0)
                print("讀取", os.path.basename(path), flush=True)
                self.cur = open(path, "rb")
            n = self.cur.readinto(buf)
            if n:
                return n
            self.cur.close()
            self.cur = None


def restore(group, rows, out):
    paths = sorted(glob.glob(os.path.join(HERE, "archives", group + ".tar.xz.part*")))
    if not paths:
        sys.exit("找不到 archives/%s.tar.xz.part*" % group)
    want = {r["path"]: r for r in rows}
    done = {}  # md5 -> 已還原的檔案
    with lzma.open(io.BufferedReader(Parts(paths), 1 << 20)) as xz, tarfile.open(fileobj=xz, mode="r|") as tar:
        for m in tar:
            if not m.isfile() or m.name not in want:
                sys.exit("壓縮檔裡有清單以外的項目：" + m.name)
            r = want[m.name]
            dst = os.path.join(out, *m.name.split("/"))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            digest = hashlib.md5()
            src = tar.extractfile(m)
            with open(dst + ".tmp", "wb") as f:
                for chunk in iter(lambda: src.read(1 << 20), b""):
                    digest.update(chunk)
                    f.write(chunk)
            if digest.hexdigest() != r["md5"]:
                os.remove(dst + ".tmp")
                sys.exit("MD5 不符：" + m.name)
            os.replace(dst + ".tmp", dst)
            done[r["md5"]] = dst
    # 內容完全相同的檔案只存一份，其餘在這裡複製出來
    for r in rows:
        dst = os.path.join(out, *r["path"].split("/"))
        if r["md5"] not in done:
            sys.exit("壓縮檔裡缺少：" + r["path"])
        if dst != done[r["md5"]]:
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copyfile(done[r["md5"]], dst)
    print("完成 %s：%d 個檔案，%.0f MB，MD5 全部相符" % (group, len(rows), sum(int(r["size"]) for r in rows) / 1e6))


def main():
    ap = argparse.ArgumentParser(description="還原 Transition1x-2p3p4p 資料檔")
    ap.add_argument("groups", nargs="*", default=["2p3p4p"], help="2p3p4p（預設）、tmc、t1x 或 all")
    ap.add_argument("--out", default=os.path.join(HERE, "data"), help="輸出資料夾，預設是 data/")
    a = ap.parse_args()
    bad = [g for g in a.groups if g not in GROUPS + ("all",)]
    if bad:
        ap.error("沒有這一組：" + "、".join(bad))
    groups = GROUPS if "all" in a.groups else [g for g in GROUPS if g in a.groups]
    with open(os.path.join(HERE, "MANIFEST.tsv"), encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    pick = {g: [r for r in rows if r["group"] == g] for g in groups}
    os.makedirs(a.out, exist_ok=True)
    need = sum(int(r["size"]) for g in groups for r in pick[g])
    if shutil.disk_usage(a.out).free < need * 1.02:
        sys.exit("硬碟空間不足，需要約 %.1f GB" % (need / 1e9))
    for g in groups:
        try:
            restore(g, pick[g], a.out)
        except (EOFError, lzma.LZMAError, tarfile.TarError) as e:
            sys.exit("%s 的分割檔缺少或損壞，請重新 clone（%s）" % (g, e))


if __name__ == "__main__":
    main()
