# Transition1x-2p3p4p

過渡態資料集。做法是拿 Transition1x 的反應，把其中一個碳、氮或氧換成同族的下一、二週期元素，再重新計算反應物、過渡態和產物。用途是測試模型遇到沒看過的元素時還準不準。

內容來自 Zenodo [10.5281/zenodo.18338077](https://doi.org/10.5281/zenodo.18338077)（Samir Darouich，2026-01-26，CC BY 4.0），對應論文是 [arXiv:2601.16469](https://arxiv.org/abs/2601.16469)。資料內容沒有修改，只重新壓縮並切成小檔。

## 還原資料

單檔超過 GitHub 的 100 MB 上限，所以 clone 之後要先還原。只需要 Python，不用安裝套件：

```bash
python restore.py
```

這會把主資料集還原到 `data/`，約 1.2 GB。其他組用同一支腳本：

| 指令 | 內容 | 還原後大小 |
|---|---|---|
| `python restore.py` | **2p3p4p**：同族元素替換（主資料集） | 1.2 GB |
| `python restore.py tmc` | 過渡金屬錯合物版本，10 種金屬 | 1.7 GB |
| `python restore.py t1x` | 作者使用的原版 Transition1x | 0.7 GB |
| `python restore.py all` | 以上全部 | 3.5 GB |

每個檔案都會和 `MANIFEST.tsv` 的 MD5 比對，不符就停止。

## 主資料集有什麼

主檔是 `data/AEFM/datasets/t1x_with_swap/t1x_with_swap.xyz`：6,974 個反應，每個各有 3 個版本，共 20,922 組。每組依序是反應物、過渡態、產物。

| `swap` | 意思 | 組數 | 換掉的原子 |
|---|---|---|---|
| `no_swap` | 原本的元素（第 2 週期） | 6,974 | 無 |
| `swap_1` | 換成第 3 週期 | 6,974 | C→Si 2,967、O→S 2,432、N→P 1,575 |
| `swap_2` | 換成第 4 週期 | 6,974 | C→Ge 2,967、O→Se 2,432、N→As 1,575 |

- **含矽的反應有 2,967 個。** 每個反應只換一個原子，所以分子裡都只有 1 個矽。
- 每個結構有 5 到 23 個原子。
- 能量單位是 eV，力是 eV/Å，座標是 Å。三個版本都用 GFN2-xTB 計算，不是 DFT。

作者另外提供一份比較大的檔案 `data/ReactOT/data/transition1x_swap/transition1x_swap/irc_db_filtered.xyz`，有 27,403 組。它包含主檔的全部內容，也收了沒有湊齊三個版本的反應，其中含矽的有 3,615 個，另有 H→F 898 個和 C–C→B–N 167 個。

## 讀取範例

需要 `ase`（`pip install ase`）。列出含矽反應的能障：

```python
from ase.io import iread

path = "data/AEFM/datasets/t1x_with_swap/t1x_with_swap.xyz"
frames = iread(path)
n = 0
for r, ts, p in zip(frames, frames, frames):
    if r.info["swap"] == "swap_1" and r.info["swapped_type"] == "C":
        n += 1
        if n <= 3:
            barrier = ts.get_potential_energy() - r.get_potential_energy()
            print(r.info["rxn"], r.symbols, f"{barrier:.3f} eV")
print("含矽反應：", n)
```

輸出：

```text
3 COCSiOH8 0.089 eV
4 COCSiOH8 3.197 eV
8 CSiC4H10 3.296 eV
含矽反應： 2967
```

常用欄位：`rxn` 是 Transition1x 的反應編號，三個版本共用；`swap` 是版本；`swapped_type` 和 `swapped_index` 是被換掉的元素和原子位置。

## 使用時要注意

- **分割訓練集時，同一個 `rxn` 的三個版本要放在同一邊。** 作者的分割已經這樣做：訓練 16,536、驗證 2,058、測試 2,328 組，在 `t1x_with_swap/splits/t1x_with_swap_oa_reactdiff_split.npz`。裡面的編號是 `t1x_with_swap.xyz` 的第幾組（從 0 起算），不是 `rxn`。
- **不要拿分割編號直接對 `.db` 的順序。** `.db` 的排列和 `.xyz` 不同，直接對會讓同一個反應混進訓練和測試。用 `.db` 時，請改用它 metadata 裡的 `reaction_ids_unique` 對應。
- **`ReactOT/` 裡的 `valid_rpsb_all.pkl` 其實是測試集**（2,328 組），對應的 `train_rpsb_all.pkl` 是訓練加驗證（18,594 組）。
- **有 8 組的過渡態能量沒有高於兩端**，要用能障訓練的話，請先濾掉。
- **`.pkl` 是 pickle 格式**，開啟時可以執行程式碼。收錄前用白名單檢查過全部 `.pkl`，裡面只有基本型別和 numpy 資料。

## 資料夾對照

還原後的路徑和 Zenodo 壓縮檔相同，分成三個模型各自的格式：

| 資料夾 | 內容 |
|---|---|
| `AEFM/datasets/` | `.xyz`、ASE 資料庫 `.db` 和分割檔，最容易讀 |
| `AEFM/ts_guess/` | 測試集的線性內插初始猜測 |
| `OAReactDiff/data/` | OA-ReactDiff 的 `.pkl`；`crest*` 是預訓練用的穩定構象 |
| `ReactOT/data/` | React-OT 的 `.pkl`，以及完整的 `irc_db_filtered.xyz` |

## 沒有收錄的檔案

- **模型權重：** `checkpoint_AEFM.zip`（18.8 GB）、`checkpoint_ReactOT.zip`（9.2 GB）、`checkpoint_OAReactDiff.zip`（4.0 GB）。裡面沒有資料集，需要時請到 [Zenodo](https://doi.org/10.5281/zenodo.18338077) 下載。
- macOS 自動產生的 `.DS_Store` 和 `__MACOSX`。

## 授權與引用

資料採用 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)，使用時請註明原作者：

> S. Darouich, *Beyond the Training Domain: Robust Generative Transition State Models for Unseen Chemistry*, Zenodo (2026). https://doi.org/10.5281/zenodo.18338077

`t1x` 組源自 [Transition1x](https://doi.org/10.6084/m9.figshare.19614657)，使用時也請引用原始資料集。
