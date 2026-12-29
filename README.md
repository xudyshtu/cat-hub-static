# 催化表面反应数据查询

[在线查询](https://xudyshtu.github.io/cat-hub-static/)

本项目整理了 [Catalysis-Hub](https://www.catalysis-hub.org/) 公开的催化表面反应数据，涵盖吸附、表面反应及部分反应的活化能，便于查阅不同催化剂表面的计算结果。

## 数据概况

当前数据快照包含：

| 项目 | 数量 |
| --- | ---: |
| 反应记录（含换算记录） | 157,525 |
| 来源记录（含 1 条计量修正） | 157,507 |
| 反向换算的新增记录 | 18 |
| 来源数据集标识（`pubId`） | 130 |
| 表面组成标签 | 5,200 |
| 提供活化能的记录（含换算记录） | 1,782 |

这些统计对应本项目收录的数据快照，Catalysis-Hub 的在线数据可能继续更新。

## 数据内容

每条记录保留来源中的反应方程式、反应能、活化能、表面组成、晶面、吸附位点、覆盖度、反应物与产物的化学计量信息，以及 DFT 计算程序、交换关联泛函、原始记录 ID 和文献标识。

能量单位为 **eV**。`*` 表示表面位点或吸附态，`(g)` 表示气相；具体化学计量和能量参考以来源记录及原始文献为准。未提供的活化能、位点或覆盖度保留为空缺，不视为零值。同一反应在不同吸附位点、覆盖度、计算方法或文献中可能对应不同能量。

## 正向 CO 氧化的换算记录

针对 `CO* + O* → CO2(g)`，另收录 17 条由原始 CO₂ 解离记录换算的正向记录，原始逆向记录仍然保留。加上来源中已有的 2 条正向记录，共可查询到 19 条正向记录。

换算关系为 **ΔE正向 = −ΔE逆向**、**Ea正向 = Ea逆向 − ΔE逆向**，对应相同初末态、能量参考和同一过渡态。空位沿用原始记录的省略写法。这些记录属于反向换算，页面标记为 **Derived**，详情与 CSV 保留原始记录 ID 及换算说明。

新增记录对应 `CatappTrends2008` 的 8 条 (111) 记录和 `JiangTrends2009` 的 9 条 (211) 记录，文献标识沿用各自的来源。

## Pd(111) 上的氢解离与复合脱附

`WangUniversal2011` 中 Pd(111) 的原始记录 `H2(g) → H*` 按指定计量修正为 `H2(g) + 2* → 2H*`，保留来源反应能 −0.790 eV、活化能 0.120 eV，不作倍数缩放；页面标记为 **Corrected**。

对应新增 `2H* → H2(g) + 2*`，反应能为 **+0.790 eV**，活化能为 **0.910 eV**，页面标记为 **Derived**。原始写法、记录 ID 和修正、换算说明均可追溯。

## 数据来源与引用

数据来源：[Catalysis-Hub Surface Reactions](https://www.catalysis-hub.org/energies)。本项目保留原始记录中的数值与来源标识，提供数据查询与展示。

使用这些数据开展研究时，请引用 Catalysis-Hub 平台论文，并根据所使用记录的 `pubId` 查阅、引用相应的原始研究论文。

**Catalysis-Hub 平台论文：**

Winther, K. T., Hoffmann, M. J., Boes, J. R., Mamun, O., Bajdich, M. & Bligaard, T. **Catalysis-Hub.org, an open electronic structure database for surface reactions.** *Scientific Data* **6**, 75 (2019). [DOI: 10.1038/s41597-019-0081-y](https://doi.org/10.1038/s41597-019-0081-y)

**主要收录数据集之一：`MamunHighT2019`（88,563 条记录）：**

Mamun, O., Winther, K. T., Boes, J. R. & Bligaard, T. **High-throughput calculations of catalytic properties of bimetallic alloy surfaces.** *Scientific Data* **6**, 76 (2019). [DOI: 10.1038/s41597-019-0080-z](https://doi.org/10.1038/s41597-019-0080-z)

其余记录的具体来源可通过 [Catalysis-Hub 文献目录](https://www.catalysis-hub.org/publications)及各记录的 `pubId` 查询。上述数据集论文不替代其他来源论文的引用。

Catalysis-Hub 平台说明：除另有注明外，其内容采用 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 许可；各数据集的使用与署名要求请参阅[来源说明](https://www.catalysis-hub.org/about)及原始文献。
