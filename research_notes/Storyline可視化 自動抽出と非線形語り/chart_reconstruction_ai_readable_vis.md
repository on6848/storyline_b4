# チャート再構成ベンチマーク（chart-to-table / chart-to-code）と「AIにも読める可視化」設計 — Storyline再現研究への示唆

検証方針: 書誌情報（著者・題名・venue・年）は Semantic Scholar API（batch取得）または arXiv abs/HTML ページで確認したもののみ「検証済」とした。検索スニペットのみで本文/abs未確認のものは **[未検証: 検索結果のみ]** と明記。調査日 2026-12-02。

---

## Q1. Chart-to-code / チャート再現ベンチマークは何を測り、どう「データ誤り」と「描画/レイアウト誤り」を分けているか

### Takeaway
ChartMimic は実行トレースから Text / Layout / Type / Color の要素別F1を取り、画像類似（GPT-4o採点）と分離して報告する点で、「読み取り」と「描画」の誤り分離に最も近い設計。ただし既存のchart-to-codeベンチは「データ値そのもの」の誤差を独立指標としてほとんど持たず、データ誤りはText/Type等や画像類似に混ざって評価されている。

### Cited Findings
- **ChartMimic: Evaluating LMM's Cross-Modal Reasoning Capability via Chart-to-Code Generation** — Cheng Yang, Chufan Shi, Yaxin Liu, Bo Shui, Junjie Wang, Mohan Jing, Linran Xu, Xinyu Zhu, Siheng Li, Yuxiang Zhang, Gongye Liu, Xiaomei Nie, Deng Cai, Yujiu Yang. Semantic Scholar上の venue は ICLR（S2表記 year 2024＝arXiv初出年。ICLR 2025採録と理解されるが arXiv abs ページ自体には venue 記載なし）。4,800件の (figure, instruction, code) 三つ組、18通常型＋4高度型、201サブカテゴリ、Direct Mimic / Customized Mimic の2タスク — [Semantic Scholar](https://api.semanticscholar.org/graph/v1/paper/arXiv:2406.09961) / [arXiv](https://arxiv.org/abs/2406.09961)
  - 低レベル指標: 正解コードと生成コードの実行を「code tracer」で監視し、要素ごとにF1。**Text**＝テキスト追加関数に渡されたテキスト要素、**Layout**＝全subplotの配置、**Type**＝呼ばれたplot関数（チャート種）、**Color**＝plot関数が返すインスタンスの色属性。低レベルスコア＝4つのF1平均 — [arXiv HTML](https://arxiv.org/html/2406.09961)
  - 高レベル指標: GPT-4oに正解図と生成図を見せ0–100で類似度採点（CLIP Scoreはチャート種の区別が苦手なため不採用）。総合＝高低の平均。実行失敗時は両方0 — [arXiv HTML](https://arxiv.org/html/2406.09961)
  - 人手評価との相関: 1,200枚で Pearson r＝0.7041（高レベル）、0.7681（低レベル） — [arXiv HTML](https://arxiv.org/html/2406.09961)
  - 結果: GPT-4o 平均82.2、最良オープンモデル InternVL2-Llama3-76B 61.6。GPT-4o Direct Mimic は難易度で 86.5→77.7→74.8 と低下。オープンモデルの多くは実行率75%未満 — [arXiv HTML](https://arxiv.org/html/2406.09961)
  - 失敗分析: コード系はDimension error（データ形状不一致）が最多。テキスト系はMissing/Extraneous（存在しないタイトルの捏造など）、型系は類似チャート型の混同（violin→box）、色系は「近いが不一致」。著者はハルシネーションを主要障害と指摘 — [arXiv HTML](https://arxiv.org/html/2406.09961)
- **Plot2Code: A Comprehensive Benchmark for Evaluating Multi-modal Large Language Models in Code Generation from Scientific Plots** — Chengyue Wu, Yixiao Ge, Qiushan Guo, Jiahao Wang, Zhixuan Liang, Zeyu Lu, Ying Shan, Ping Luo. arXiv 2024（S2上venueはarXiv）。matplotlibギャラリーから132枚・6種。指標は **code pass rate / text-match ratio / GPT-4V overall rating**（画像対比較、人手評価と整合と主張） — [Semantic Scholar](https://api.semanticscholar.org/graph/v1/paper/arXiv:2405.07990)
- **ChartX and ChartVLM: A Versatile Benchmark and Foundation Model for Complicated Chart Reasoning** — Renqiu Xia, Bo Zhang, Hancheng Ye, Xiangchao Yan, Qi Liu, Hongbin Zhou, Zijun Chen, Min Dou, Botian Shi, Junchi Yan, Yu Qiao. IEEE Transactions on Image Processing（S2）。18チャート型・7タスク・22分野 — [Semantic Scholar](https://api.semanticscholar.org/graph/v1/paper/arXiv:2402.12185)
  - 構造抽出（chart→CSV）は **SCRM** で評価：出力を三つ組に変換し、行列入替・転置不変性を前提に、文字列の編集距離閾値Jと数値の相対誤差閾値eで Strict/Slight/High の3許容度（通常チャート：J=0,e=0 / J=2,e=0.05 / J=5,e=0.1）。一方 **再描画（redrawing）はGPT-4による0–5点のGPT-score** で、データ抽出（SCRM）と描画（GPT-score）が別タスク・別指標になっている — [arXiv HTML](https://arxiv.org/html/2402.12185)
  - 結果: SCRM Strict で ChartVLM-L 23.18、GPT-4V 20.91。正解表を与えるとQAは52.32、予測表だと40.19（抽出誤りが下流推論に波及） — [arXiv HTML](https://arxiv.org/html/2402.12185)
- **ChartCoder: Advancing Multimodal Large Language Model for Chart-to-Code Generation** — Xuanle Zhao, Xianzhen Luo, Qi Shi, Chi Chen, Shuo Wang, Wanxiang Che, Zhiyuan Liu, Maosong Sun. ACL 2025（S2）。Code LLMをバックボーンにした初の専用chart-to-code MLLM、Chart2Code-160k データセット、Snippet-of-Thought（段階的生成）。7Bで既存オープンモデルを上回ると報告。「テキスト記述は情報損失、コードはロスレス表現」という立場 — [Semantic Scholar](https://api.semanticscholar.org/graph/v1/paper/arXiv:2501.06598)
- **Design2Code: Benchmarking Multimodal Code Generation for Automated Front-End Engineering** — Chenglei Si, Yanzhe Zhang, Ryan Li, Zhengyuan Yang, Ruibo Liu, Diyi Yang. NAACL 2025（arXiv comments）。実Webページ484件。「モデルは主に視覚要素の想起と正しいレイアウト生成で劣る」 — [arXiv](https://arxiv.org/abs/2403.03163) / [Semantic Scholar](https://api.semanticscholar.org/graph/v1/paper/arXiv:2403.03163)
  - 細分化指標（Block-Match / Text / Position / Color / CLIP）は記憶ベースで、今回のabsページでは確認できず **[未検証: 指標名の詳細]**
- **ChartGalaxy: A Dataset for Infographic Chart Understanding and Generation** — Zhen Li, Duan Li, Yukai Guo, Xinyuan Guo, Bowen Li, Lanxi Xiao, Shenyu Qiao, Jiashu Chen, Zijian Wu, Hui Zhang, Xinhuan Shu, Shixia Liu. arXiv 2025。75チャート型・440変種・68レイアウトテンプレートから合成した百万規模のインフォグラフィック。用途に「インフォグラフィックのコード生成ベンチマーク」を含む（※データ埋め込み系ではない） — [Semantic Scholar](https://api.semanticscholar.org/graph/v1/paper/arXiv:2505.18668)
- **De-rendering, Reasoning, and Repairing Charts with Vision-Language Models** — Valentin Bonas, Martin Sinnona, Viviana Siless, Emmanuel Iarussi. arXiv 2026-02（venue記載なし）。画像→構造の de-rendering → 設計欠陥推論 → 修正提案のループ。Chart2Code の1,000枚で10,452件の推奨、10カテゴリ（軸書式、色アクセシビリティ、凡例一貫性など） — [arXiv](https://arxiv.org/abs/2602.20291)

### Inferences
- ChartMimic の「実行トレースで要素別F1」は、Storylineでも **生成コード/SVGをパースして構造（キャラクタ×時刻×グループ）を取り出し、それを正解構造と比較する** 形に直接移植できる。画像類似（GPT採点・CLIP）は補助に留めるべき。
- ChartX が抽出（SCRM）と再描画（GPT-score）を別タスクにしている設計は、ユーザの (a)読み取り / (b)描画 の二段分解とそのまま対応する。
- ChartMimic のDimension errorやType混同は「描画」側だが、Extraneous textは「読み取り」側の捏造。Storylineでも誤りタクソノミを (a)/(b) に振り分けて報告するとよい。

### Gaps
- Design2Code の各指標の正確な定義は本文未確認。
- ChartMimic の正式 venue 表記（ICLR 2025）は S2 の venue 欄に依拠。arXiv abs には記載なし。
- Plot2Code / ChartCoder の詳細な失敗分析は本文未確認（abs要約のみ）。

---

## Q2. Chart derendering / データ抽出（線グラフの交差、ノードリンク図を含む）

### Takeaway
DePlot が導入した RMS（Relative Mapping Similarity）は「表を (行ヘッダ, 列ヘッダ)→値 の写像の集合」として行列順序・転置に不変に比較する指標で、Storylineの「(キャラクタ, 時刻)→グループ」の比較に最もそのまま使える。線の交差・重なりは VLM の既知の弱点（BlindTest）であり、Storylineの交差の多さはまさにこれに当たる。

### Cited Findings
- **DePlot: One-shot visual language reasoning by plot-to-table translation** — Fangyu Liu, Julian Martin Eisenschlos, Francesco Piccinno, Syrine Krichene, Chenxi Pang, Kenton Lee, Mandar Joshi, Wenhu Chen, Nigel Collier, Yasemin Altun. ACL（Findings）2023（S2 venue: ACL、year表記2022＝arXiv初出） — [Semantic Scholar](https://api.semanticscholar.org/graph/v1/paper/arXiv:2212.10505)
  - **RNSS**（旧指標）は表を数値の集合とみなし位置・テキストを無視、大きな相対誤差にも部分点、precision/recallを分けられない — [arXiv HTML](https://arxiv.org/html/2212.10505)
  - **RMS**: キーは正規化Levenshtein（閾値τで打ち切り）、値は打ち切り相対距離（閾値θ）、ペア類似＝(1−キー距離)×(1−値距離)、最小コストマッチング後に precision/recall/F1。**行列の並べ替えに不変、転置は両方採点して高い方** — [arXiv HTML](https://arxiv.org/html/2212.10505)
  - 人手評価との相関: Pearson 0.46→0.87、Spearman 0.84→0.96（RNSS→RMS） — [arXiv HTML](https://arxiv.org/html/2212.10505)
  - PlotQA plot-to-table（RNSS/RMS-F1）: ChartOCR 81.0/60.1、MatCha 95.4/92.3、DePlot 97.1/94.2。ChartQA人手質問で DePlot+LLM 67.6% vs MatCha 38.2% — [arXiv HTML](https://arxiv.org/html/2212.10505)
- **MatCha: Enhancing Visual Language Pretraining with Math Reasoning and Chart Derendering** — Fangyu Liu, Francesco Piccinno, Syrine Krichene, Chenxi Pang, Kenton Lee, Mandar Joshi, Yasemin Altun, Nigel Collier, Julian Martin Eisenschlos. ACL 2023（S2 venue: ACL）。Pix2Struct起点に「チャートderendering」（チャート→コード/表）と数値推論を事前学習。PlotQA/ChartQAで最大約20%改善 — [Semantic Scholar](https://api.semanticscholar.org/graph/v1/paper/arXiv:2212.09662)
- **Pix2Struct: Screenshot Parsing as Pretraining for Visual Language Understanding** — Kenton Lee, Mandar Joshi, Iulia Turc, Hexiang Hu, Fangyu Liu, Julian Eisenschlos, Urvashi Khandelwal, Peter Shaw, Ming-Wei Chang, Kristina Toutanova. ICML 2023（S2 venue: ICML）。マスクしたWebスクリーンショット→簡略HTMLのパースで事前学習 — [Semantic Scholar](https://api.semanticscholar.org/graph/v1/paper/arXiv:2210.03347)
- **UniChart: A Universal Vision-language Pretrained Model for Chart Comprehension and Reasoning** — Ahmed Masry, Parsa Kavehzadeh, Xuan Long Do, Enamul Hoque, Shafiq Joty. EMNLP 2023。低レベル事前学習タスク（棒・線などの視覚要素とデータの抽出）と高レベル推論タスクを併用 — [Semantic Scholar](https://api.semanticscholar.org/graph/v1/paper/arXiv:2305.14761)
- **LineFormer: Rethinking Line Chart Data Extraction as Instance Segmentation** — Jay Lal, Aditya Mitkari, Mahesh Bhosale, David Doermann. arXiv 2023（ICDAR 2023 採録と記憶するが S2 では arXiv 表記 → **venue未検証**）。多系列線グラフの線抽出をインスタンスセグメンテーションとして解き、凡例等の補助情報に依存しない — [Semantic Scholar](https://api.semanticscholar.org/graph/v1/paper/arXiv:2305.01837)
- **ChartOCR**（Luo et al., WACV 2021）: DePlotの比較表に plot-to-table ベースラインとして登場（RNSS 81.0 / RMS-F1 60.1）。書誌の一次確認は未実施 **[未検証: 書誌]** — [DePlot arXiv HTML](https://arxiv.org/html/2212.10505)
- **Making Multimodal LLMs Reliable Chart Data Extractors: A Benchmark and Training Framework** — Yuchen He, Peizhi Ying, Liqi Cheng, Kuilin Peng, Yuan Tian, Dazhen Deng, Yingcai Wu. CHI 2026（arXiv comments、DOI 10.1145/3772318.3790721）。データラベルなし実チャートのベンチ。**「現行MLLMは表の構造は確実に再構成するが、正確な値の回復に苦しむ」**。人の読み方を模した漸進学習で7Bがstate-of-the-art — [arXiv](https://arxiv.org/abs/2606.29808)
- **Vision language models are blind: Failing to translate detailed visual features into words** — Pooyan Rahmanzadehgervi, Logan Bolton, Mohammad Reza Taesiri, Anh Totti Nguyen. arXiv 2024（v6 2025-03; ACCV 2024と記憶するが abs に venue 記載なし → **venue未検証**）。BlindTest 7課題（2本の線の交差回数の数え上げ、円の重なり等）。4 VLM平均58.07%、最高 Claude 3.5 Sonnet 77.84%。**形状が重なる/近接するほど失敗**、間隔を空けると100%近く。線形プローブではビジョンエンコーダに情報は残っている — [arXiv](https://arxiv.org/abs/2407.06581)
- ノードリンク図からの構造抽出:
  - **TopoAgent: A Structure-Aware Perception-to-Reasoning Framework for Diagram-to-Graph Topology Extraction with Large Vision-Language Models**（arXiv 2608.28701）。TopoBench-180（180枚、正規化グラフ注釈）、ノード列挙→関係推論→整合性チェックの多段パイプラインでエッジ抽出が最も改善 — **[未検証: 検索結果のみ、著者未確認]** [arXiv PDF](https://arxiv.org/pdf/2608.28701)
  - **Knossos and Ariadne: Benchmarking and Learning Complete Diagram Topology Extraction with Vision-Language Models**（arXiv 2610.04721、合成19,200枚） — **[未検証: 検索結果のみ]** [arXiv PDF](https://arxiv.org/pdf/2610.04721)
  - VGCure（arXiv 2412.13540、22課題・10グラフ種）、VisGraphVar（arXiv 2411.14832、スタイル/レイアウトを変えたグラフ画像生成器）、Zhong & Mottin（arXiv 2409.08864）、GraphVerse（arXiv 2608.06769） — **[未検証: 検索結果のみ]** [VGCure](https://arxiv.org/html/2412.13540v2) / [VisGraphVar](https://arxiv.org/html/2411.14832v1) / [2409.08864](https://arxiv.org/abs/2409.08864v1) / [GraphVerse](https://arxiv.org/pdf/2608.06769)

### Inferences
- He et al.（CHI'26）の「構造は取れるが値が取れない」と、Storylineの状況は対照的になる可能性：Storylineでは「値」はグループ所属（離散）であり、難所は **線の追跡（交差後の同一性維持）**。BlindTest の「重なり・近接で失敗」はこれを予測する。
- LineFormer のインスタンス分割的発想（線ごとに分離→追跡）や TopoAgent の多段（ノード列挙→関係推論→整合性チェック）は、VLMにStorylineを読ませるプロンプト設計/エージェント設計（キャラ列挙→時刻ごとのグループ→整合性チェック）の雛形になる。

### Gaps
- Storyline（線が束になって交差するチャート）を対象にしたデータ抽出ベンチマークは見つからなかった。
- BlindTest の「線交差数え」タスク単体の正答率は abs では未確認。

---

## Q3. レイアウトの非一意性に不変な評価指標

### Takeaway
既存の主流指標のうち、DePlot の RMS と ChartX の SCRM は「順序・転置に不変な構造比較」であり、ChartMimic の低レベルF1も画素ではなく実行トレース上の要素集合で比較する。これらはいずれも「画素は違っても構造が同じなら満点」になりうる。Storyline向けの非一意性不変指標そのものは文献で見つからなかった。

### Cited Findings
- RMS は (行,列)→値 写像の集合比較で行列入替に不変、転置は両方採点して最大を採用 — [DePlot arXiv HTML](https://arxiv.org/html/2212.10505)
- SCRM は「行列変換不変性と転置不変性」を前提に三つ組で比較 — [ChartX arXiv HTML](https://arxiv.org/html/2402.12185)
- ChartMimic は CLIP Score がチャート型等の重要要素を区別できないとして画像埋め込み類似を不採用、低レベル（実行トレースF1）の方が人手評価と相関が高い（0.768 vs 0.704） — [ChartMimic arXiv HTML](https://arxiv.org/html/2406.09961)
- Design2Code は「視覚要素の想起」と「レイアウト」を分けて弱点を報告 — [arXiv](https://arxiv.org/abs/2403.03163)

### Inferences（Storyline向け指標案）
- **読み取り精度（layout-invariant）**: 正解データを「各時刻tにおけるキャラクタ集合の分割（グループ）」として表し、
  - (i) RMS型: キー＝(キャラクタ名, 時刻)、値＝グループID（グループIDは任意ラベルなので、時刻ごとに分割の一致度で比較するのが妥当：例 時刻ごとの Adjusted Rand Index や「共起ペア (i,j,t) の集合F1」）。共起ペアF1はグループラベルの付け方にも縦順序にも不変。
  - (ii) キャラクタ登場区間（出現/退場時刻）のF1、名前はLevenshtein閾値でマッチ（RMSのτ流用）。
- **描画品質（layout-dependent だが正解レイアウトに非依存）**: 再現図から抽出した構造が入力と一致するかを確認した上で、交差数・wiggle（線の上下動）・空白（white space）など Storyline 最適化の標準美的指標を **正解図の値との比**で評価。正解図と同じ配置である必要はない。
- **原図忠実度（任意）**: 同一レイアウトを求める場合のみ、キャラクタ線の縦順序の Kendall τ を時刻ごとに計算。これを「読み取り」と混ぜない。
- **ラウンドトリップ評価**: VLM出力（コード/SVG/JSON）→構造抽出→正解構造と比較、を自動化すれば ChartMimic の code tracer と同型。

### Gaps
- Storyline の構造一致指標（共起F1、ARI等）を明示的に用いたベンチマーク論文は見つからなかった（上は推論・提案）。
- Storyline美的指標（交差・wiggle・white space）の出典論文は本調査範囲外で未確認。

---

## Q4. AI/機械にも読める可視化の設計（2023–2026）

### Takeaway
「AIに読ませる」には二系統ある：(1) 画像の外/中に機械可読データを持たせる（Chartem, InvVis、Flourish の隠しメタデータ、Flint）、(2) 画像そのものの設計（チャート型・タイトル・凡例）をMLLMに読みやすくする（VLAT拡張研究、LegendBench）。直接ラベル vs 凡例をMLLMで統制比較した研究は見つからなかったが、LegendBench は凡例→マークの結合が主要ボトルネックだと報告している。

### Cited Findings
- **Chartem: Reviving Chart Images with Data Embedding** — Jiayun Fu, Bin Zhu, Weiwei Cui, Song Ge, Yun Wang, Haidong Zhang, He Huang, Yuanyuan Tang, Dongmei Zhang, Xiaojing Ma. IEEE TVCG（DOI 10.1109/TVCG.2020.3030351、IEEE VIS 2020）。チャート背景領域に人の知覚を妨げない形でチャート仕様（JSON）を埋め込み、画像から回復。ユーザスタディと埋め込み/抽出の性能実験 — [MSR PDF（タイトル頁で著者確認）](https://www.microsoft.com/en-us/research/wp-content/uploads/2020/11/f-info-1149.pdf) / [DOI](https://doi.org/10.1109/tvcg.2020.3030351)
- **InvVis: Large-Scale Data Embedding for Invertible Visualization** — Huayuan Ye, Chenhui Li, Yang Li, Changbo Wang. IEEE VIS 2023（arXiv comments）。チャートデータ・チャート情報・ソースコードを可視化画像に大容量埋め込み、可逆ニューラルネットで隠蔽/復元。画像はほぼ同一に見える — [arXiv](https://arxiv.org/abs/2307.16176)
- **The Plot Thickens: Quantitative Part-by-Part Exploration of MLLM Visualization Literacy** — Matheus Valentim, Vaishali Dhanoa, Gabriela Molina León, Niklas Elmqvist. arXiv 2025-04（venue記載なし）。VLATを12→380枚に拡張（プロット型・色・タイトルを変化）。**色パレットは正答率に有意な影響なし、プロット型とタイトルの種類は有意に影響**。MLLM可読性向上の設計原則を提案、VLAT ex 公開 — [arXiv](https://arxiv.org/abs/2504.02217)
  - 同論文の検索スニペットでは「多次元×時間のタスクで Line chart が Stacked bar より0.65SD良い」とあるが本文未確認 **[未検証]** — [arXiv PDF](https://arxiv.org/pdf/2504.02217)
- **LegendBench: A Diagnostic Benchmark for Legend Understanding with Counterfactual Interventions** — Xinnuo Zhang, Zhike Tang, Jing Xu, Haoyuan Zhao, Weikai Yang. arXiv 2026-09（venue記載なし）。凡例の parsing / grounding / 凡例条件付き推論 / abstention の分類と、凡例のみを統制変更した反実仮想群。**「凡例→マークの確実な結合」と反実仮想一貫性が持続的ボトルネック**。符号化チャネル効果、凡例順序ショートカットも分析 — [arXiv](https://arxiv.org/abs/2609.24172)
  - 検索要約では「parsing 約86%→binding 約69%」の数値が出たが abs には数値なし **[未検証: 数値]**
- **Does visualization help AI understand data?** — Victoria R. Li, Johnathan Sun, Martin Wattenberg. arXiv 2025-07（5頁）。GPT-4.1 と Claude 3.5 で、生データに散布図を添えると記述が精確になり、データが複雑なほど効果大。空白チャート・不一致チャートのベースラインで「画像があるだけ」効果を否定 — [arXiv](https://arxiv.org/abs/2507.18022)
- Flourish「AI-friendly embeds」: 埋め込みコードに機械可読メタデータへの隠しリンクを追加。多くのAIツールが埋め込みチャートを読めず、数値を捏造する例があったと報告（ベンダーブログ） — **[検索要約のみ、本文未取得]** [Flourish blog](https://flourish.studio/blog/ai-friendly-embeds/)
- Microsoft Research「Flint: A visualization language for the AI era」: エージェントが書く人間編集可能なコンパクト仕様→コンパイラで完全仕様に展開、MCPサーバ付属 — **[検索要約のみ、本文未取得]** [MSR blog](https://www.microsoft.com/en-us/research/blog/flint-a-visualization-language-for-the-ai-era/)
- その他（検索で浮上、**未検証**）: "How Aligned are Human Chart Takeaways and LLM Predictions?"（arXiv 2408.06837）、"See or Recall: A Sanity Check for the Role of Vision in Solving Visualization Question Answer Tasks with Multimodal LLMs"（arXiv 2504.09809、視覚でなく記憶で答えている可能性）、"Evaluating Human-LLM Alignment on Visualization Preference"（arXiv 2611.06272）、ChartMuseum（arXiv 2505.13444）、CharXiv（arXiv 2406.18521） — [2408.06837](https://arxiv.org/pdf/2408.06837) / [2504.09809](https://arxiv.org/pdf/2504.09809) / [2611.06272](https://arxiv.org/pdf/2611.06272)

### Inferences
- Storylineの「人にもAIにも優しい」設計原則の候補は、文献から次のように導ける：
  - **直接ラベル（線端・再登場時にキャラ名）**: 凡例→マーク結合がボトルネック（LegendBench）なので、色＋凡例だけの識別は避ける。
  - **交差・近接の最小化と線間隔の確保**: BlindTest の「重なり/近接で失敗、間隔を空ければほぼ100%」。人間向けの交差最小化と目的が一致。
  - **色だけに依存しない**: VLAT拡張では色パレットは有意差なし＝色は効くとも効かないとも言えず、識別子としてはラベル優先。
  - **機械可読データの同梱**: SVGの data属性/メタデータ、Chartem/InvVis型埋め込み、または Flint型仕様の添付。これは「読み取り」問題をほぼ消すため、ベンチでは「画像のみ」条件と「データ同梱」条件を分けるべき。
- 実験デザインとしては LegendBench の **反実仮想（同一データでラベル方式だけ変える）** がそのまま Storyline に使える。

### Gaps
- 直接ラベル vs 凡例を MLLM で統制比較した査読論文は見つからなかった。
- Storyline 特有の設計要素（線の太さ、グループの囲み、時刻軸目盛）がMLLMに与える影響の研究は見つからなかった。

---

## Q5. 逆方向：LLMによるStoryline/ナラティブ可視化の生成

### Takeaway
2024–2025年のLLM×Storylineは「テキストからStorylineデータを抽出する」方向が主で、画像からStorylineを読む・再描画する研究は見つからなかった。

### Cited Findings
- **Story Ribbons: Reimagining Storyline Visualizations with Large Language Models** — Catherine Yeh, Tara Menon, Robin Singh Arya, Helen He, Moira Weigel, Fernanda Viégas, Martin Wattenberg. IEEE VIS 2025（arXiv comments）。小説・脚本からLLMパイプラインでキャラクタ・場所・テーマ情報を抽出し、複数の物語レベルで軌跡を探索できるツール。36作品でパイプライン評価とユーザスタディ、AIシステムの限界も議論 — [arXiv](https://arxiv.org/abs/2508.06772)
- StoryExplorer（arXiv 2411.05435、ストローク注釈＋GPTの視覚ヒントで人間参加型にStoryline構築）、LM4NV サーベイ（arXiv 2401.14010）、GENEVA（arXiv 2311.09213、GPT-4で分岐ナラティブをグラフ化） — **[未検証: 検索結果のみ]** [StoryExplorer](https://arxiv.org/html/2411.05435v1) / [LM4NV](https://arxiv.org/pdf/2401.14010v2.pdf) / [GENEVA](https://arxiv.org/pdf/2311.09213)

### Inferences
- Story Ribbons のパイプライン（テキスト→構造化データ→Storyline）と、本研究の (a)読み取り（画像→構造化データ）は「構造化データ」を共通の中間表現にできる。テキスト抽出で使われた評価（キャラ・場面の正誤）を画像抽出側の正解形式に揃えると比較可能。

### Gaps
- 画像のStorylineをVLMに読ませる/再現させる先行研究は見つからなかった（新規性の根拠になりうるが、網羅検索ではない）。

---

## Q6. Storyline 再現研究への評価方法の提案（総合アセスメント）

### Takeaway
「Claudeが再現に失敗した」を (a)読み取り と (b)描画 に分離するには、ChartX の二タスク分離 ＋ DePlot RMS型の順序不変構造比較 ＋ ChartMimic型の要素別トレース評価 を組み合わせ、画像類似は補助に回すのが文献に最も沿う。

### Cited Findings
- 抽出誤りは下流推論を悪化させる（正解表52.32 vs 予測表40.19） — [ChartX arXiv HTML](https://arxiv.org/html/2402.12185)
- MLLMは構造は取れるが値が不正確（CHI'26） — [arXiv](https://arxiv.org/abs/2606.29808)
- 画像類似（CLIP）は重要要素を区別できず、要素別F1の方が人手と相関 — [ChartMimic arXiv HTML](https://arxiv.org/html/2406.09961)
- VLMは重なり・近接で低レベル知覚が崩れる — [arXiv](https://arxiv.org/abs/2407.06581)

### Inferences（提案プロトコル）
1. **タスク分離**: T1 = 画像→構造化データ（JSON: 各時刻のグループ分割）。T2 = 正解データ→描画（レイアウト）。T3 = 画像→再描画（end-to-end）。T3の失敗をT1/T2の成績で説明できるかを見る。
2. **T1指標（レイアウト不変）**: キャラ名マッチ（Levenshtein閾値）、共起ペア (i,j,t) F1、時刻ごとARI、登場区間F1。RMS同様に precision/recall を分けて「捏造（extraneous）」と「見落とし（missing）」を区別。
3. **T2/T3指標**: (i) 再現図から構造を逆抽出して入力と一致するか（ラウンドトリップ、ChartMimicのcode tracer相当：生成SVG/D3コードの data バインドを解析）、(ii) 交差数・wiggle・white space を正解図比で、(iii) 同一レイアウト要求時のみ縦順序 Kendall τ、(iv) 補助としてVLM採点。
4. **刺激の統制（設計原則の検証）**: 同一データで、直接ラベル有無／凡例のみ／交差最小化レイアウト vs 非最適化／線間隔／キャラ数・時刻数（難易度）を変える反実仮想セット（LegendBench方式）。BlindTestの知見から、線間隔と交差数が T1 誤りを最も左右すると予測。
5. **誤りタクソノミ**: 読み取り＝名前誤読・キャラ同一性取り違え（交差後の追跡ミス）・グループ境界誤り・捏造／描画＝コード実行失敗・データ形状不一致・交差過多・ラベル欠落。ChartMimic の分類（Dimension/Missing/Extraneous/類似型混同）に対応付ける。
6. **データ同梱条件**: SVGメタデータやInvVis型埋め込みを付けた条件を入れ、「AIに優しい」設計の上限効果を測る。

### Gaps
- 提案指標（共起F1・ARI等）の妥当性（人手判断との相関）は未検証。DePlotが行ったような小規模人手評価で検証する必要がある。
- Storyline向けの公開データセット（画像＋正解構造）は今回の調査では確認できず。
