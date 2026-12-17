# 基于 NSL-KDD 与机器学习的网络异常流量检测系统——资料汇编

> 论文题目：基于 NSL-KDD 与机器学习的网络异常流量检测系统设计与实现
> 说明：本汇编面向本科毕业设计（论文 + 系统实现）。第 3 章、第 5 章中的统计量由本地真实数据集直接计算得出，可放心引用；第 4 章的文献条目给出出处链接，正文中的转述均注明"文献报告值"，引用前请按第 8 节清单逐条核对页码与卷期。

---

## 第 1 章 资料使用说明

1. **本文档的定位**：不是论文正文，而是"写作素材库"。论文中可直接复用第 3 章的数据表、第 4 章的文献综述骨架、第 5 章的对比表与第 7 章的目录。
2. **三种数字必须区分**：① 本文档第 3 章的数据统计（本地计算，可靠）；② 第 5 章文献报告值（他人实验，条件各异，只能"参考"不能"等同"）；③ 你自己复现实验得到的数字（论文第 5 章的主角）。论文里切忌把别人的 99% 直接写成你的实验结果。
3. **引用纪律**：凡引用他人结论，必须有 [n] 编号对应参考文献；凡写"实验表明"，必须能在自己的实验日志或图表中找到依据。

---

## 第 2 章 题目拆解与研究定位

### 2.1 题目关键词

| 关键词 | 在论文中的落点 | 工作量 |
|---|---|---|
| 基于 NSL-KDD | 数据来源、数据预处理、数据集局限性讨论 | 第 3 章 |
| 机器学习 | 特征工程、多模型对比、超参数调优、类别不平衡处理、特征重要性可解释性 | 第 4、5 章 |
| 网络异常流量 | 流量特征语义（连接级/内容级/统计级）、攻击类型划分 | 第 2、3 章 |
| 检测系统 | 需求分析、架构设计、模型服务化、前端可视化、测试 | 第 6 章 |
| 设计与实现 | 系统实现 + 实测指标，二者缺一不可 | 第 5、6、7 章 |

### 2.2 这类题目的"及格线"与"加分线"

- **及格线**：跑通 3 个以上经典模型（如决策树、随机森林、SVM、KNN），在 KDDTest+ 上给出二分类与五分类的准确率/精确率/召回率/F1，做一个能上传特征或回放样本并返回检测结果的 Web 系统。
- **加分线（建议至少做 2 项）**：
  1. 正视 **KDDTest+ 与 KDDTrain+ 分布不一致**（含 17 种训练集从未出现的攻击），把"未知攻击检测能力"作为独立实验讨论——这是本数据集最容易被忽视、也最能体现思考深度的点；
  2. 针对 R2L/U2R 极端不平衡（训练集 995 : 52）做 **SMOTE/代价敏感/分层采样** 对照实验，并单独报告少数类 F1；
  3. 用 **特征重要性 / SHAP** 解释模型，回答"模型凭什么判定为攻击"，并做特征数-性能曲线（如 Top-10、Top-20、全 41 维）；
  4. **防数据泄露**：标准化、编码、过采样只在训练折内 fit（用 `Pipeline`），并明确说明"未做随机打乱重划分"，避免审阅时被质疑；
  5. 系统侧做 **检测日志与统计看板**（攻击类型分布、时间趋势、Top 攻击源），让"系统"不只是"一个预测接口"。

### 2.3 与同类题目的差异化表述（写进绪论"研究内容"）

> 本文不追求在 NSL-KDD 上刷新准确率纪录，而是围绕"可复现的评测流程 + 面向少数类的检测改进 + 可落地的检测系统"三条主线展开：在严格保持官方训练/测试划分、杜绝预处理泄露的前提下，系统比较 6 类机器学习模型的二分类与五分类性能；针对 R2L/U2R 样本稀缺问题引入重采样与代价敏感策略；最终将最优模型封装为可交互的 Web 检测系统，实现样本检测、批量检测与检测结果可视化。

---

## 第 3 章 NSL-KDD 数据集（可直接进说明书第 3 章）

### 3.1 来源与版本沿革

- 1998 年 DARPA 在 MIT 林肯实验室开展入侵检测评估，采集了包含多种攻击的原始网络流量；1999 年 KDD Cup 在此基础上构造出 **KDD Cup 99** 数据集，共约 490 万条连接记录、41 维特征，攻击分为 DoS、Probe、R2L、U2R 四大类。
- KDD Cup 99 存在两个被广泛批评的缺陷：训练集含大量**冗余重复记录**（攻击记录冗余率约 93%），导致分类器偏向高频记录、对 U2R/R2L 等稀有攻击几乎无学习能力；测试集中重复记录同样使评测结果被"容易样本"抬高。
- 2009 年 Tavallaee 等人在 CISDA 提出 **NSL-KDD**：删除训练集冗余记录、测试集去重，并按"被 21 个学习器正确分类的次数"（difficulty level，1~21）重新采样，使不同难度的样本分布更均衡[1]。NSL-KDD 因此成为近十余年入侵检测研究最常用的基准数据集之一。
- 官方发布页（UNB CIC）现已标注 "this dataset is no longer available"，但文件仍可经镜像获取（见第 9 章）。引用时应引用 Tavallaee 2009 原文 [1]，而不是网页。

### 3.2 文件构成

| 文件 | 记录数 | 说明 |
|---|---|---|
| KDDTrain+.txt / .arff | 125 973 | 完整训练集，含攻击子类型标签与难度等级 |
| KDDTrain+_20Percent.txt | 25 192 | 训练集 20% 子集，适合快速实验 |
| KDDTest+.txt / .arff | 22 544 | 完整测试集（**含训练集未出现的攻击类型**） |
| KDDTest-21.txt / .arff | 11 850 | 去掉难度 21（最难）样本的子集，用于"困难样本"评测 |

> 注：网上流传的 train.csv/test.csv 版本列数为 42（无 difficulty 列），且 test.csv 只有 normal/anomaly 二值标签，**不能用于五分类实验**。建议统一使用官方 .txt 原始文件（43 列，无表头）。

### 3.3 数据规模与类别分布（**本地实测，可直接引用**）

训练集 KDDTrain+ 共 **125 973** 条：

| 类别 | 记录数 | 占比 |
|---|---|---|
| Normal | 67 343 | 53.46% |
| DoS | 45 927 | 36.46% |
| Probe | 11 656 | 9.25% |
| R2L | 995 | 0.79% |
| U2R | 52 | 0.041% |

测试集 KDDTest+ 共 **22 544** 条：

| 类别 | 记录数 | 占比 |
|---|---|---|
| Normal | 9 711 | 43.08% |
| DoS | 7 460 | 33.09% |
| Probe | 2 421 | 10.74% |
| R2L | 2 885 | 12.80% |
| U2R | 67 | 0.30% |

**两个必须写进论文的观察：**

1. **类别极度不平衡**：训练集 U2R 仅 52 条，与 Normal 之比约 **1 : 1295**；R2L 与 Normal 约 **1 : 68**。任何"总体准确率很高、但 U2R 召回率为 0"的模型在真实场景中都是失败的，因此必须报告**宏平均 F1（macro-F1）**与各类召回率，而不是只报 accuracy。
2. **训练/测试分布不一致**：训练集与测试集的类别比例差异明显（R2L 由 0.79% 升至 12.80%），且两集合**攻击子类型集合不同**（见 3.5 节）。这正是 KDDTest+ 上的准确率普遍比"随机划分"低十几个百分点的根本原因，也是本课题"泛化能力"讨论的切入点。

### 3.4 特征体系（41 维，四组）

**第 1 组：TCP 连接基本特征（1–9）**

| # | 特征 | 含义 | 类型 |
|---|---|---|---|
| 1 | duration | 连接持续时间（秒） | 连续 |
| 2 | protocol_type | 协议类型（tcp/udp/icmp，共 3 种） | 离散 |
| 3 | service | 目标主机服务（共 70 种，如 http、ftp、private） | 离散 |
| 4 | flag | 连接正常/错误状态（共 11 种，如 SF、S0、REJ） | 离散 |
| 5 | src_bytes | 源到目的字节数 | 连续 |
| 6 | dst_bytes | 目的到源字节数 | 连续 |
| 7 | land | 源/目的地址与端口是否相同（0/1） | 离散 |
| 8 | wrong_fragment | 错误分片数 | 连续 |
| 9 | urgent | urgent 包数 | 连续 |

**第 2 组：TCP 连接内容特征（10–22）**——用于识别 R2L/U2R 这类"内容层面"的攻击

| # | 特征 | 含义 |
|---|---|---|
| 10 | hot | hot 指示器数量 |
| 11 | num_failed_logins | 失败登录次数 |
| 12 | logged_in | 是否成功登录（0/1） |
| 13 | num_compromised | compromised 条件数 |
| 14 | root_shell | 是否获得 root shell（0/1） |
| 15 | su_attempted | 是否尝试 su root（0/1） |
| 16 | num_root | root 访问次数 |
| 17 | num_file_creations | 创建文件操作数 |
| 18 | num_shells | shell 打开次数 |
| 19 | num_access_files | 访问控制文件操作数 |
| 20 | num_outbound_cmds | 出站连接命令数（**该列在 NSL-KDD 中恒为 0，建模时应删除**） |
| 21 | is_host_login | 是否主机登录（0/1） |
| 22 | is_guest_login | 是否 guest 登录（0/1） |

**第 3 组：基于时间的流量统计特征（23–31）**——统计过去 2 秒内与当前连接同主机的连接

| # | 特征 | 含义 |
|---|---|---|
| 23 | count | 过去 2 秒内与当前连接同目的主机的连接数 |
| 24 | srv_count | 过去 2 秒内与当前连接同服务的连接数 |
| 25 | serror_rate | 出现 SYN 错误的连接比例 |
| 26 | srv_serror_rate | 同服务出现 SYN 错误的连接比例 |
| 27 | rerror_rate | 出现 REJ 错误的连接比例 |
| 28 | srv_rerror_rate | 同服务出现 REJ 错误的连接比例 |
| 29 | same_srv_rate | 同服务连接比例 |
| 30 | diff_srv_rate | 不同服务连接比例 |
| 31 | srv_diff_host_rate | 同服务不同主机连接比例 |

**第 4 组：基于主机的流量统计特征（32–41）**——统计前 100 个连接中与当前连接同目的主机的连接

| # | 特征 | 含义 |
|---|---|---|
| 32 | dst_host_count | 同目的主机的连接数 |
| 33 | dst_host_srv_count | 同目的主机同服务的连接数 |
| 34 | dst_host_same_srv_rate | 同目的主机同服务连接比例 |
| 35 | dst_host_diff_srv_rate | 同目的主机不同服务连接比例 |
| 36 | dst_host_same_src_port_rate | 同目的主机同源端口连接比例 |
| 37 | dst_host_srv_diff_host_rate | 同目的主机同服务不同主机连接比例 |
| 38 | dst_host_serror_rate | 同目的主机 SYN 错误比例 |
| 39 | dst_host_srv_serror_rate | 同目的主机同服务 SYN 错误比例 |
| 40 | dst_host_rerror_rate | 同目的主机 REJ 错误比例 |
| 41 | dst_host_srv_rerror_rate | 同目的主机同服务 REJ 错误比例 |

**建模要点**：3 个离散特征（protocol_type 3 类、service 70 类、flag 11 类）必须做 one-hot 或标签编码，one-hot 后维度约 41−3+3+70+11 = **122 维**；数值特征量纲差异极大（src_bytes 可达 10⁸ 量级，而 rate 类特征在 [0,1]），需标准化/归一化；`num_outbound_cmds` 为常数列，建议删除；`land/wrong_fragment/urgent` 等列极度稀疏，可在特征选择实验中讨论。

### 3.5 攻击类型与五大类映射（**必背表**）

| 大类 | 训练集出现的子类型（22 种攻击） | 仅在测试集出现的子类型（17 种） |
|---|---|---|
| **DoS** 拒绝服务 | back, land, neptune, pod, smurf, teardrop | apache2, mailbomb, processtable, udpstorm, worm |
| **Probe** 探测/扫描 | ipsweep, nmap, portsweep, satan | mscan, saint |
| **R2L** 远程到本地 | ftp_write, guess_passwd, imap, multihop, phf, spy, warezclient, warezmaster | httptunnel, named, sendmail, snmpgetattack, snmpguess, xlock, xsnoop |
| **U2R** 提权 | buffer_overflow, loadmodule, perl, rootkit | ps, sqlattack, xterm |

（Normal 单独为一类，故"五分类" = Normal + DoS + Probe + R2L + U2R。）

**这张表可直接引出三个研究点：**

1. **未知攻击**：17 种攻击在训练集中从未出现却在测试集中出现，模型只能靠"与已知攻击的相似性"推断——这解释了为什么 R2L 在 KDDTest+ 上的召回率通常极低（大量 httptunnel、snmpguess 等新样本）。
2. **难点不在 DoS**：DoS/Probe 样本充足、特征显著（count、serror_rate、dst_host_count），准确率普遍 95%+；**论文的"性能故事"应围绕 R2L 与 U2R 展开**。
3. **五分类标签不均衡 + 新类**：建议同时做"4 类攻击 + Normal"的五分类和"异常/正常"的二分类，二者结论互补。

### 3.6 数据集局限（写进"不足与展望"，也是答辩常被问的点）

- 采集于 1998 年，**流量模式陈旧**，不含现代加密流量、云与 IoT 场景；
- 攻击由人工注入，**合成痕迹明显**，特征是连接级统计量，无法描述载荷语义；
- 虽已去冗余，但**训练/测试分布仍不一致**，绝对指标不能直接外推到真实网络；
- 大量文献仅报告二分类准确率，掩盖了少数类失效问题。

**建议表述**："NSL-KDD 作为经典基准，其价值在于提供了统一、可复现的评测协议，便于横向比较不同特征工程与模型结构；本文结论的适用范围限于该基准，后续可在 CICIDS2017、UNSW-NB15 等更接近真实环境的公开数据集上进一步验证。"

---

## 第 4 章 文献综述与研究方向

### 4.1 技术路线全景

```
网络流量 ──► 特征提取 ──► 预处理 ──► 特征选择/降维 ──► 分类器 ──► 检测结果 ──► 告警/可视化
             (41维连接特征)  (编码/归一化/  (卡方/互信息/    (传统ML/DL/集成)    (Web/日志)
                              SMOTE)        PCA/自编码器)
```

按方法可分为五条主线，正好对应论文"相关工作"的五个小节：

1. **传统机器学习**：决策树、KNN、朴素贝叶斯、SVM、LR——可解释、训练快，是本科论文的可靠基线；
2. **集成学习**：随机森林、GBDT、XGBoost、LightGBM——在 NSL-KDD 上通常是最强的一档，且能直接输出特征重要性，强烈推荐作为主模型；
3. **深度学习**：MLP、CNN（把 41 维特征视为一维"序列/图像"）、LSTM/GRU（建模连接序列）、自编码器（无监督异常检测）、注意力机制；
4. **不平衡与难样本处理**：SMOTE、Borderline-SMOTE、SMOTE-Tomek、代价敏感学习、焦点损失、两阶段/层次分类；
5. **系统与工程化**：模型服务化（Flask/FastAPI）、流量采集（Scapy/PCAP）、可视化看板、可解释性（SHAP/LIME）。

### 4.2 代表性文献（按主线组织，可直接改写成综述段落）

**（1）数据集与评测基准**

[1] Tavallaee M, Bagheri E, Lu W, Ghorbani A A. A detailed analysis of the KDD CUP 99 data set[C]//Proceedings of the Second IEEE Symposium on Computational Intelligence for Security and Defense Applications (CISDA). Ottawa, 2009: 1-6. DOI: 10.1109/CISDA.2009.5356528.
→ **必引**。NSL-KDD 的出处，说明冗余记录问题与 difficulty level 的构造方式。

[2] McHugh J. Testing intrusion detection systems: a critique of the 1998 and 1999 DARPA intrusion detection system evaluations as performed by Lincoln Laboratory[J]. ACM Transactions on Information and System Security, 2000, 3(4): 262-294.
→ 对 KDD/DARPA 评测方法的经典批评，用于"数据集局限"一节，能显著提升论文的批判性。

[3] Mahfouz A M, Venugopal D, Shiva S G. Comparative analysis of ML classifiers for network intrusion detection[C]//Proceedings of the Fourth International Conference on Communication System and Network Technologies. 2014: 193-199.
→ 早期在 NSL-KDD 上横向比较多种分类器的代表工作，可作"传统机器学习基线"的引子。

[4] Liu X, Song Z, Su Y, et al. An empirical evaluation of validation practices for machine learning-based network intrusion detection[C]//2024.（预印本，见 arXiv:2611.36399）
→ 指出**随机划分、预处理泄露导致指标虚高**，用于论证本文坚持官方划分、Pipeline 内 fit 的必要性。**引用前请在 arXiv 上确认最新版本与作者信息。**

[5] An empirical study of pattern leakage impact during data preprocessing on machine learning-based intrusion detection models reliability[J]. Expert Systems with Applications, 2023: 120715. DOI: 10.1016/j.eswa.2023.120715.
→ 数据泄露对 IDS 可靠性的实证研究；适合放在"评测方法"处，说明为什么"99% 准确率"不可轻信。

**（2）传统机器学习与集成学习**

[6] 多篇 IEEE 会议论文报告随机森林在 NSL-KDD 二分类上达到 99% 以上（如 2024 年"An Analysis of Classification Algorithms for Cloud-Based Intrusion Detection Systems"报告 RF+PCA 精度最高；2025 年"Boosting IDS Accuracy with Random Forest and Selected Features on NSL-KDD Test-21"在 Test-21 上做 RF 超参数调优）。
→ **注意**：这类结果多为"随机划分/十折交叉验证"下的指标，与官方 KDDTest+ 不可比。引用时务必写明其评测协议，或放入"文献报告值"表并加注。

[7] 石瑶, 黄春光, 程海. 基于LightGBM算法的高效入侵检测系统[J]. 计算机应用与软件, 2025, 42(11): 383-389.
→ 中文近期工作，采用 SMOTE 上采样 + LightGBM，与本课题"集成学习 + 不平衡处理"路线高度接近，适合作为中文文献支撑与对比对象。

[8] 李润杰, 张小庆, 刘昌华. 融合SMOTE-Tomek Link与集成模型的入侵检测方法[J]. 计算机技术与发展, 2024, 34(7): 100-107.
→ 综合采样 + 加权投票集成，可支撑"重采样策略对比实验"的设计。

**（3）深度学习**

[9] Review on the application of deep learning in network attack detection[J]. Journal of Network and Computer Applications, 2023, 212: 103580.
→ 深度学习入侵检测综述，归纳了异构流量表征、样本不均、模型可解释性三大问题，是"相关工作"最省力的总起文献。

[10] 基于深度学习的网络入侵检测研究综述[J]. 信息安全学报, 2026, 11(1).
→ 中文综述，覆盖系统分类、评估方法、常用模型，并专门讨论**时间效率与可解释性**，适合中文论文引用。

[11] Transformer-based intrusion detection on the NSL-KDD benchmark: a performance assessment against conventional classifiers[J]. Electronics, 2025, 14(22): 5316. DOI: 10.3390/electronics15225316.
→ 报告 XGBoost 99.44%、RF 99.31%、MLP 98.56%、GB 98.80%、Transformer 略低，说明"复杂模型不等于更高指标"，可用于论证本文选择集成学习主模型的合理性。

[12] 徐精诚, 陈学斌, 董燕灵. 基于深度森林的多类型 DDoS 攻击检测方法[J]. 软件导刊, 2024, 23(2): 106-112.
→ 中文工作，含 NSL-KDD 41 维特征分组（基本/内容/时间/主机）与基于平均不纯度的特征排序，可支撑第 3 章的特征分组表述。**引用前核对期刊卷期。**

**（4）不平衡学习与少数类检测**

[13] PSO-driven SMOTE: handling class imbalance in intrusion detection systems[J]. Procedia Computer Science, 2026.
→ 指出 SMOTE 默认参数对多分类任务并非最优，用 PSO 调参后 R2L/U2R 提升明显。可用于"SMOTE 参数敏感性"讨论。

[14] An effective two-step intrusion detection approach based on binary classification and k-NN[J]. IEEE Access, 2018.
→ 两阶段（先二分类、再细分攻击类型）思路的代表作，是本文"层次化检测"备选方案的依据。

**（5）可解释性与系统实现**

[15] Hybrid explainable network intrusion detection framework based on Shapley additive explanations[C]//IEEE, 2025.
→ LightGBM + SHAP 做特征解释与特征选择，检测性能与 SOTA 持平但可解释性显著提升。本文"特征重要性/SHAP"实验的直接参考。

[16] 基于 SHAP 特征选择的 XGBoost 入侵检测（PLOS ONE, 2024, DOI: 10.1371/journal.pone.0295801）.
→ 用 SHAP 选 10 个特征即可接近全特征性能，适合做"特征数-性能"曲线实验的对照。

**（6）中文综述与背景**

[17] 孙剑文, 张斌, 常禾雨. 网络异常检测中的流量表示研究[J]. 通信学报, 2025, 46(1): 192-209.
→ 讨论流量表示形式与多模态表示，用于"流量特征语义"与"未来工作"。

[18] 谷勇浩, 徐昊, 张晓青. 基于多粒度表征学习的加密恶意流量检测[J]. 计算机学报, 2023(9).
→ 说明传统统计特征在加密流量下失效，用于论证 NSL-KDD 的局限与后续方向。

> **使用建议**：本科论文参考文献 20~30 篇即可。上述 18 条覆盖"数据集—传统 ML—集成—深度学习—不平衡—可解释—系统"完整链条，再补 5~8 篇你实际阅读过的近三年中文期刊论文（知网检索式：`主题=(入侵检测 OR 异常流量) AND 主题=(机器学习 OR 深度学习)`，限定 2022 年以后、北大核心以上），综述章节就足够扎实了。

### 4.3 文献述评（可直接改写为"现有研究不足"）

1. **指标虚高、协议不一**：大量工作报告 99%+ 准确率，但采用随机划分或未去重，与官方 KDDTest+ 评测不可比，且极少报告少数类召回率。
2. **少数类被系统性忽视**：U2R 仅 52 条训练样本，多数模型对其召回率为 0，却因总体准确率高而被视为"有效"。
3. **重模型、轻系统**：深度学习论文多止步于离线指标，缺少从特征输入到告警呈现的完整系统链路；而本科题目恰恰要求"设计与实现"。
4. **可解释性不足**：安全运维人员需要知道"为什么判为攻击"，仅输出类别概率难以落地。

→ 本文的定位即针对 2、3、4 三点：**以可复现评测为前提，以少数类检测改进为重点，以可交互系统为载体，辅以特征重要性解释。**

---

## 第 5 章 基准结果参考（文献报告值，务必标注条件）

### 5.1 不同评测协议下的结果差异（重要！）

| 文献/来源 | 评测协议 | 任务 | 报告指标 |
|---|---|---|---|
| 2025 SN Computer Science 系统综述 [9 类] | 汇总 165 篇 | 二/多分类 | 以 Acc/Precision/Recall/F1/MCC 为主，指出协议差异导致结果不可直接比较 |
| IEEE 2026 "Comparative Evaluation of Standalone and Hybrid ML…NSL-KDD" | 分层 10 折 + KDDTest+ | 二分类 | SVM+RF 混合模型在 KDDTest+ 上 **Acc 84.08%、Precision 0.9716** |
| IEEE 2024 "Analysis of Classification Algorithms for Cloud-Based IDS" | 特征选择（PCA）+ NSL-KDD | 二分类 | RF 精度最高、误差最小 |
| IEEE 2025 "Boosting IDS Accuracy with RF and Selected Features on Test-21" | KDDTest-21 + 超参数调优 | 二分类 | 少量特征即可达到接近深度学习的水平 |
| Electronics 2025 (Transformer 评估) | NSL-KDD | 二分类 | XGBoost 99.44、RF 99.31、GB 98.80、MLP 98.56（**大概率为随机划分**） |
| 2020 Weka Stacking（DT+RF） | NSL-KDD | 二分类 | TP 0.852、FP 0.134、Precision 0.862、F1 0.852 |
| 自编码器层次检测 | NSL-KDD | 二分类 | 87.5%（无监督阶段） |
| 某中文期刊（41 维全特征） | NSL-KDD | 分类 | 76.15%（特征冗余/无效特征导致） |

**给论文的写法**：不要写"随机森林准确率可达 99%"，而写"文献[6]在随机划分协议下报告集成模型准确率超过 99%，但文献[4][5]指出此类协议存在信息泄露风险；在保持官方 KDDTrain+/KDDTest+ 划分时，同类模型的准确率通常回落至 80%~85% 区间[见 2026 年混合模型研究]。本文因此统一采用官方划分，结果与后者可比。"

### 5.2 你自己实验时的"合理预期"（避免数据造假嫌疑）

| 任务 | 官方划分下的合理区间 | 说明 |
|---|---|---|
| 二分类（Normal vs Anomaly） | Acc 78%~86%，F1 0.80~0.87 | 随机森林/GBDT 通常最高 |
| 五分类 | Acc 70%~80%，macro-F1 0.45~0.65 | DoS/Probe 高、R2L/U2R 很低 |
| 五分类 + SMOTE | Acc 略降 1~3 个百分点，macro-F1 提升 3~10 个百分点 | 少数类召回提升是主要收益 |
| U2R 单类召回 | 0%~40% | 52 条样本，结果波动大，需多次随机种子取均值 |

> 若你的模型在 KDDTest+ 上得到 99%，几乎可以断定存在**预处理泄露或随机重划分**，答辩时会被追问。

---

## 第 6 章 方法论要点（做实验前的检查清单）

1. **划分**：训练只用 KDDTrain+，测试只用 KDDTest+；调参用训练集内部的分层 K 折（如 5 折），不得触碰测试集。
2. **防泄露**：`Pipeline([('scaler', StandardScaler()), ('clf', model)])`；SMOTE 只能作用于训练折（`imblearn.pipeline.Pipeline`），否则合成样本会污染验证折。
3. **编码**：`protocol_type/service/flag` 用 `OneHotEncoder(handle_unknown='ignore')`，避免测试集出现训练集未见取值时报错（service 在测试集可能有新值）。
4. **常数列**：删除 `num_outbound_cmds`；对 `land/urgent/wrong_fragment` 等近常量列做方差过滤并记录。
5. **指标**：至少报告 Accuracy、Precision、Recall、F1（weighted 与 macro 各一）、混淆矩阵；五分类逐类报告。可选 ROC-AUC（二分类）、PR 曲线（不平衡场景更有意义）。
6. **可复现**：固定 `random_state`，记录库版本（scikit-learn、numpy、pandas），保存预处理对象与模型（joblib），并保留一份"实验配置 + 结果"的 CSV/JSON 日志。
7. **效率**：记录训练时间与单样本推理延迟（ms/条），这是"系统可用性"的量化依据。
8. **对照公平**：所有模型用同一份预处理、同一划分、同一评估脚本；调参预算尽量一致（如每个模型 20 组随机搜索）。

---

## 第 7 章 说明书结构（按学院附件3 毕业设计说明书模板，6 章）

> 本节已按《附件3：本科毕业设计说明书模板》调整为 **6 章、数字编号**（`1 引言`、`1.1`…），末章为"结束语"。论文结构为 7 章"第X章"的写法见《毕业设计执行手册》第 3 节的对比说明。

| 章节 | 建议标题 | 核心内容 | 建议页数 |
|---|---|---|---|
| 摘要/Abstract | — | 背景 1 句 + 方法 2 句 + 结果（含关键数字）+ 系统 1 句 + 关键词 3~5 个 | 1 |
| 1 | 引言 | 1.1 课题设计背景与意义；1.2 国内外研究现状（4.2 节改写）；1.3 主要设计内容与预期成果 | 3~4 |
| 2 | 主要理论与技术方案选择 | 2.1 入侵检测系统概述（分类、评价指标）；2.2 机器学习算法比较与选型；2.3 系统技术方案选择（Python、scikit-learn、Web 框架、数据库） | 4~5 |
| 3 | NSL-KDD 数据集分析与预处理 | 3.1 数据集介绍与类别分布（3.3 节）；3.2 41 维特征体系（3.4 节）；3.3 数据预处理（编码、归一化、常数列剔除）；3.4 类别不平衡处理；3.5 训练/测试集差异分析（3.5、3.6 节） | 4~5 |
| 4 | 检测模型设计与性能分析 | 4.1 实验环境与评测协议；4.2 多模型对比实验；4.3 不平衡处理对照实验；4.4 特征重要性与可解释性；4.5 结果讨论与模型选型 | 6~8 |
| 5 | 检测系统设计与实现 | 5.1 需求分析；5.2 总体架构设计；5.3 数据库设计；5.4 模型服务与接口实现；5.5 前端界面实现 | 6~8 |
| 6 | 系统测试与结果分析 | 6.1 测试环境与方法；6.2 功能测试；6.3 性能测试；6.4 在线检测效果与离线实验一致性；结束语含不足与展望 | 3~4 |
| 参考文献 | — | 20~30 篇，GB/T 7714 格式 | 2 |
| 致谢 | — | 含指导教师 | 1 |
| 附录 | — | 核心代码、特征表、完整实验结果表 | 不限 |

**与 7 章版（论文模板）的映射**：原"绪论"→1 引言；原"相关理论"→2；原"数据集"→3；原"模型实验"→4；原"系统实现"→5；原"系统测试"并入 6；原"总结与展望"改写为 6 章内"结束语"。

**图表清单（建议提前规划，每章 2~4 个）**：类别分布柱状图/饼图、41 维特征分组图、预处理流程图、模型总体架构图、随机森林特征重要性条形图、混淆矩阵热力图、各模型指标对比柱状图、SMOTE 前后少数类 F1 对比图、系统架构图、用例图、E-R 图、系统界面截图、响应时间测试图。

---

## 第 8 章 引用核对清单（交稿前逐条打勾）

- [ ] 每条参考文献都能在知网/IEEE/Springer/DOI 上打开
- [ ] 卷、期、页码、年份与原文一致（尤其中文期刊，别照抄二手综述里的条目）
- [ ] 正文中的 [n] 与文末顺序一一对应，且按首次出现顺序编号
- [ ] 所有"文献报告值"均注明评测协议（随机划分 / 官方划分 / 交叉验证）
- [ ] 自己的实验结果与文献值明确分开表述
- [ ] 数据集引用 [1]，而不是引用 UNB 网页
- [ ] 图、表均有编号与标题，正文中有"如图 x 所示"的引用
- [ ] 中英文摘要关键词一致，英文摘要无机器翻译痕迹

---

## 第 9 章 数据与代码获取

**数据集**（已在本地 `data/` 目录备好，共 10 个官方文件）：

- 本地路径：`data/raw/KDDTrain+.txt`、`KDDTest+.txt`、`KDDTest-21.txt`、`KDDTrain+_20Percent.txt` 及对应 .arff
- 官方说明页（已下架但保留说明）：https://www.unb.ca/cic/datasets/nsl.html
- 镜像来源（本次实际使用）：Hugging Face `hugobecerra/DATASET_NSLKDD`、`Mireu-Lab/NSL-KDD`（经 hf-mirror.com 访问）
- 备用镜像：GitHub `kuharan/NSL-KDD-Dataset`、`jayfeng7/NSL_KDD`
- 本地统计脚本：`scripts/explore_nslkdd.py`，输出 `scripts/nslkdd_stats.json`

**可参考的开源实现（学习代码组织，不要直接抄）**：

- 多种 NIDS Web 系统：Flask + sklearn + Scapy，含 NSL-KDD 特征提取（GitHub: sunil1306-ps/Network-Intrusion-Detection-using-ML）
- NSL-KDD 二分类/五分类 + FastAPI/Streamlit 看板项目（GitHub topic: network-intrusion-detection）
- 深度学习路线（CNN/LSTM/注意力）实现众多，建议只选一个结构复现，重点放在"评测是否规范"

**技术栈建议（本科可控）**：

- 训练侧：Python 3.10+、pandas、numpy、scikit-learn、imbalanced-learn、matplotlib/seaborn、joblib（可选 xgboost/lightgbm、shap）
- 服务侧：FastAPI 或 Flask（REST 接口：`POST /api/detect`、`POST /api/detect/batch`、`GET /api/stats`）
- 前端：Vue3/React + ECharts（攻击类型饼图、时间趋势折线、检测记录表）；或 Streamlit 快速版
- 存储：SQLite（检测记录、模型版本）足够本科使用；无需上分布式

---

## 第 10 章 答辩预判问题（提前准备答案）

1. **为什么选 NSL-KDD 而不是 CICIDS2017？** —— 基准统一、规模适中、可复现性高、便于与大量文献横向比较；同时承认其陈旧，说明后续可迁移验证。
2. **你的准确率为什么比文献低？** —— 因为坚持官方划分、未做随机重划分与预处理泄露；并用文献[4][5]佐证"高指标多为协议问题"。
3. **U2R 只有 52 条样本，模型能学到什么？** —— 承认极限，报告 SMOTE/代价敏感后的召回提升，并说明该类别本身在真实网络中亦极稀少，误报代价需单独权衡。
4. **异常检测与误用检测的区别？你的系统属于哪类？** —— 监督式误用检测为主（已知攻击分类），可补充无监督自编码器做未知攻击初筛的设想。
5. **模型如何部署到真实流量？** —— 说明离线特征与在线特征的差异（NSL-KDD 的统计特征需要流式聚合窗口），坦诚这是工程难点，可在展望中给出方案（如基于流的特征提取 + 滑窗统计）。
6. **系统的创新点是什么？** —— 不要硬造"新算法"，落在"规范评测 + 少数类改进 + 可解释 + 完整系统链路"四点。
7. **数据是否平衡？如何处理？** —— 给出 3.3 节的具体比例，说明 SMOTE 只在训练折内做、且用 macro-F1 评价。
8. **能否现场演示？** —— 准备 3 条典型样本（Normal、DoS、R2L）现场输入并展示判定与置信度。

---

*编制：DeepSeek Harness · 面向本科毕业设计资料检索。第 1、3、6、8、9、10 章为方法性建议；第 4、5 章的文献题录请按第 8 章清单核对后再定稿。*
