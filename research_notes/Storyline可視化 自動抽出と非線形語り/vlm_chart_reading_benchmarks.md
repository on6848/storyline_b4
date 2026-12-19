# VLM（マルチモーダルLLM）のチャート・可視化読解ベンチマークと失敗モード：Storyline読解ベンチマーク設計に向けて

検証方針：arXiv・CVF・ACL Anthology・NeurIPS/ICML proceedings・IEEE VIS プログラムページのいずれかで題名と著者を確認できた文献だけを載せた。数値の後ろに付けた「(snippet)」は、検索結果の要約でしか確認できておらず、本文は読んでいないという意味。調査日は 2026-12-02。

## Q1. 低レベル視覚知覚の失敗（線の交差・経路追跡・近接図形）

### Takeaway
VLM は、線の交差を数える・単色の経路をたどる・近接する図形を見分ける、といった人間にとって自明な課題で大きく失敗する。2026年の研究では、経路追跡が「最初の交差」で急に崩れること、近くにある競合線へ乗り移ること、そしてこの失敗が視覚エンコーダの段階から起きていることが示された。Storyline の「キャラクターの線をたどる」タスクは、まさにこの弱点に当たる。

### Cited Findings
- **Rahmanzadehgervi, Bolton, Taesiri, Nguyen. "Vision language models are blind." ACCV 2024**（arXiv:2407.06581、プロジェクトページ vlmsareblind.github.io）
  - 7つの課題からなる BlindTest を提案している。画像はすべて合成で、設計要因を制御して生成した。人間の正答率は実測しておらず、「期待値100%」とだけ記している。— [arXiv HTML v4](https://arxiv.org/html/2407.06581v4) / [CVF Open Access](https://openaccess.thecvf.com/content/ACCV2024/papers/Rahmanzadehgervi_Vision_language_models_are_blind_ACCV_2024_paper.pdf)
  - 線の交差を数える課題：2本の2区間折れ線（交点は0・1・2個）を1,800枚用意し、キャンバスサイズ（384/768/1152px）、線幅、2本の間隔を変えた。平均正答率は56.84%で、最良の Claude 3.5 Sonnet でも75.36%、GPT-4o は41.61%だった。線同士が近いほど正答率が下がる。— [arXiv](https://arxiv.org/html/2407.06581v4)
  - 単色経路の追跡（簡略化した地下鉄路線図）：駅A〜D、駅ごとに1〜3本の経路を持つ180枚。平均42.06%、最良の Sonnet-3.5 で55.53%。経路が増えるほど正答率が下がる。Storyline の線追跡に最も近い課題である。— [arXiv](https://arxiv.org/html/2407.06581v4)
  - 格子の行数・列数を数える課題は平均47.35%。空の格子は34.37%、文字入りの格子は60.33%だった。重なった図形を数える課題では、Gemini が五輪ロゴを連想して「5」と答える傾向があり、知識による答えが知覚を上書きしている。— [arXiv](https://arxiv.org/html/2407.06581v4)
- **Petrova, Chen, Soljačić. "TraversalBench: Challenging Paths to Follow for Vision Language Models." arXiv:2604.10999（2026年4月、査読付き会議は未確認）**
  - スタートマーカーとラベル付き頂点を持つ連続折れ線を使い、頂点を通過する順序を答えさせる。変えた要因は自己交差の数、曲がりくねり具合（tortuosity）、頂点数、近くの紛らわしい線。OCR や世界知識に頼れないように作られている。— [arXiv abs](https://arxiv.org/abs/2604.10999)
  - 「自己交差が難しさの主因」である。最初の交差までは性能が安定しているが、交差でどちらへ続くかを決める時点で急落する。近くの紛らわしい線の効果は弱いが、重なると大きくなる。付属の読み順ベンチマークでは一貫した左→右バイアスが見られた。ページ上に数値と人間比較はない。— [arXiv abs](https://arxiv.org/abs/2604.10999)
- **Hong, Kim, Jeung, Yoon, Jeon, No. "VLMs Trace Without Tracking: Diagnosing Failures in Visual Path Following." arXiv:2605.15672（コメント欄に「Accepted at NeurIPS 2026」）**
  - 交差や重なりのない単純な連続線でさえ追跡は不安定で、近くに競合する経路があると選んだ経路を保てない。内部表現を解析すると、正しい続きを選ぶための情報が視覚エンコーディングの段階ですでに弱まっている。モデルの大規模化の効果は限られ、推論を増やすと利得はまちまちでコストが大きく、明示的に「たどれ」と指示しても安定しない。— [arXiv abs](https://arxiv.org/abs/2605.15672)
  - 現実の画像として、絡まったケーブル（HANDLOOM データセット）と現実的な路線図でも、近くの競合経路へ乗り移る誤りが出る (snippet)。— [arXiv](https://arxiv.org/abs/2605.15672)
- **Dahou, Huynh ほか. "Vision-Language Models Can't See the Obvious." ICCV 2025**（arXiv:2507.04741、SalBench）
  - 人間には自明な顕著性（odd-one-out、仲間外れ探し）を検出させる3課題で、GPT-4o の正答率は47.6%だった。色・形の「目立ち」を前注意的に捉えることも苦手だと分かる。— [CVF](https://openaccess.thecvf.com/content/ICCV2025/html/Huynh_Vision-Language_Models_Cant_See_the_Obvious_ICCV_2025_paper.html) / [arXiv](https://arxiv.org/abs/2507.04741v1)

### Inferences
- Storyline では線が交差し、平行して束になり（＝近接する競合線）、色だけで同じ人物だと示す。BlindTest と TraversalBench が示した3つの弱点（交差、近接競合、単色経路）がすべて重なるので、Claude が storyline を再構成できなかったのはこれらの知見と整合する。
- TraversalBench の「最初の交差」分析（交差の前後で誤りを分けて数える）は、storyline の線追跡タスクにそのまま移植できる。交差の数、交差の角度、線の間隔を独立変数にすればよい。
- 「近接性による誤ったグルーピング」という storyline 特有の失敗は、BlindTest の「線が近いほど交差数を誤る」「2つの円」の結果から予測できる。

### Gaps
- TraversalBench と Trace-Without-Tracking のモデル別の正答率、人間ベースラインの有無は、abs ページからは確認できなかった（本文での確認が必要）。
- 「Tangled Lines」データセット（arXiv:2611.20278、Visual Marking 論文）と KLAL Line Tracing は検索結果の要約でしか見ておらず、未検証。

## Q2. チャートQAベンチマーク（チャート種別、推論、合成か実データか）

### Takeaway
主要なチャートQAベンチマークは、棒・折れ線・円グラフ中心のものから、実在の科学論文の図や複合チャートへと広がってきた。しかし、storyline、Sankey、alluvial、タイムラインを明示的に含むと確認できたものはなかった。構成方法は大きく2系統ある。テンプレートで合成するもの（PlotQA、ChartX、ChartBench）と、実データの図を集めて人が質問を作るもの（ChartQA、CharXiv、EvoChart）である。

### Cited Findings
- **Masry, Long, Tan, Joty, Hoque. "ChartQA: A Benchmark for Question Answering about Charts with Visual and Logical Reasoning." Findings of ACL 2022**, pp.2263–2279。実在のチャートに対して、視覚的推論と論理的推論を要する質問を付けた。関連研究の節では、FigureQA と DVQA を合成データ、LEAF-QA を実データとして整理している。— [ACL Anthology](https://aclanthology.org/2022.findings-acl.177/) / [arXiv](https://arxiv.org/abs/2203.10244v1)
- **Methani, Ganguly, Khapra, Kumar. "PlotQA: Reasoning over Scientific Plots." WACV 2020**, pp.1516–1525。ChartQA 側の評価によれば、PlotQA の質問はテンプレートで作られ、チャートはソフトウェアで描画されている（ACL Anthology で書誌を確認、本文は未読）。— [ChartQA arXiv（PlotQA の記述）](https://arxiv.org/abs/2203.10244v1)
- **Wang, Xia ほか（Danqi Chen ら）. "CharXiv: Charting Gaps in Realistic Chart Understanding in Multimodal LLMs." NeurIPS 2024 Datasets & Benchmarks**（arXiv:2406.18521）
  - arXiv 論文から集めた2,323枚の実チャートに、記述的質問と推論的質問を付けた。人が質問を作り、人間の正答率も測っている。— [NeurIPS proceedings](https://proceedings.neurips.cc/paper_files/paper/2024/hash/cdf6f8e9fd9aeaf79b6024caec24f15b-Abstract-Datasets_and_Benchmarks_Track.html)
  - 推論的質問の正答率は GPT-4o が47.1%、最良のオープンモデル InternVL Chat V1.5 が29.2%、人間が80.5%。同じチャートで質問を少し変えると SPHINX V2 は63.2%から28.6%に落ち、既存ベンチマークへの過適合が示された。版によって数値が異なり、ワークショップ版では Claude 3.5 Sonnet が60.2%。— [arXiv](https://arxiv.org/abs/2406.18521) / [NeurIPS](https://proceedings.neurips.cc/paper_files/paper/2024/hash/cdf6f8e9fd9aeaf79b6024caec24f15b-Abstract-Datasets_and_Benchmarks_Track.html)
- **ChartX / ChartVLM**（arXiv:2402.12185）：18種のチャート、7タスク、22分野。挙げられているのは棒・折れ線・円・リング・レーダー・箱ひげ・ツリーマップ・ヒートマップなどで、Sankey とタイムラインは含まれていない（検索結果の要約に基づく）。— [arXiv](https://arxiv.org/html/2402.12185v3)
- **ChartBench**（arXiv:2312.15915）：9大分類・42小分類、約66.6k〜68k枚、約60万QA。数値の注釈がないチャートを含め、データ値を読み取れるかを試す。評価が yes/no の二択判定だという批判がある (snippet)。— [arXiv](https://web3.arxiv.org/pdf/2312.15915)
- **EvoChart**（arXiv:2409.01577、AAAI）：140サイトから集めた実チャート650枚と、専門家が作った質問1,250問。GPT-4o の正答率は49.8%。— [arXiv](https://arxiv.org/html/2409.01577v2)
- **ChartMimic**（arXiv:2406.09961）：チャートから描画コードを生成させる課題。18の通常型と4の高度な型、191の下位分類。版によって件数が異なる。「画像から再現する」課題であり、storyline の再構成タスクと発想が近い。— [arXiv](https://arxiv.org/html/2406.09961v2)
- フローチャート系では **FlowLearn**（arXiv:2407.05183）と **FlowVQA**（arXiv:2406.19237）が、ノードと矢印の構造読解を評価している。どちらも Sankey は含まない。— [FlowLearn](https://arxiv.org/html/2407.05183v2) / [FlowVQA](https://arxiv.org/pdf/2406.19237)

### Inferences
- 実チャートを使う系統（CharXiv）は「現実の難しさ」を測れるが、設計要因の効果を分離できない。storyline 研究の目的は設計原則を導くことなので、合成で要因を統制する系統（BlindTest、TraversalBench）を主軸にし、実在の storyline 図（論文の図、xkcd の Movie Narrative Charts など）は外的妥当性の確認用に小さく添える構成が妥当である。
- ChartMimic の chart-to-code 評価は、「セッション表（誰がいつ誰と一緒か）を再構成させ、正解表と比べる」タスクの採点設計に転用できる。

### Gaps
- MMC、ChartQAPro、ChartBench の全チャート種別一覧は一次資料で確認できていない。特に Sankey が含まれるかどうかは、各 GitHub リポジトリの確認が必要。
- PlotQA の本文（CVF 版）は直接確認していない。

## Q3. 可視化コミュニティ（VIS）による MLLM の可視化リテラシー研究

### Takeaway
VLAT 系のテストでは、2024年前半の時点で「人間並み、または一部で人間以上」と「一般の人に及ばない」という評価が並んでいた。2025〜2026年には、色の識別、セグメント型・色を多用するチャート、誤解を招くチャートの検出が一貫した弱点として残っている。人間との比較は、多くの場合、既存の VLAT の人間データを流用している。

### Cited Findings
- **Bendeck & Stasko. "An Empirical Evaluation of the GPT-4 Multimodal Language Model on Visualization Literacy Tasks." IEEE VIS 2024 / TVCG 31(1):1105–1115, 2025**（DOI 10.1109/TVCG.2024.3456155）
  - 4つの課題セット（VLAT、チャートQA、欺瞞的な設計、タイトルと内容が食い違う図）で評価した。傾向や極値の把握はできるが、元データなしでの値の読み取りと、チャート中の色の区別が苦手である。刺激とコードは OSF で公開されている。— [IEEE VIS program](https://nc.ieeevis.org/year/2024/program/paper_v-full-1147.html) / [PDF](https://faculty.cc.gatech.edu/~john.stasko/papers/vis24-llm.pdf)
- **Li, Miao, Pascucci, Liu. "Visualization Literacy of Multimodal Large Language Models: A Comparative Study." arXiv:2407.10996（2024）**：GPT-4o、Claude 3 Opus、Gemini 1.5 Pro を VLAT と mini-VLAT で評価し、既存の人間ベースラインと比べた。相関・クラスタ・階層構造の識別では人間を上回る。— [arXiv](https://arxiv.org/abs/2407.10996v1)
- **Hong ほか. "Do LLMs Have Visualization Literacy? An Evaluation on Modified Visualizations to Test Generalization in Data Interpretation." arXiv:2501.16277**：53項目の VLAT のデータを改変して、暗記による「カンニング」を防いだ。GPT-4 と Gemini は一般の人の VLAT 水準に届かず、画像よりも事前知識に頼って答えていた。— [arXiv](https://arxiv.org/abs/2501.16277v1)
- **Duan, Jiang, Varona, Nobre. "Do MLLMs See What We See? Analyzing Visualization Literacy Barriers in AI Systems." arXiv:2601.12585（2026）**：再生成した VLAT（reVLAT、合成データ）で4つのモデルの誤答309件をオープンコーディングし、人間向けの障壁フレームワークに機械特有の障壁2種を加えた分類を作った。単純なチャートは得意だが、色を多用するセグメント型の可視化では比較推論が一貫しない。— [arXiv](https://arxiv.org/abs/2601.12585)
- **Wang, Hoffswell, Thane, Bursztyn, Bearfield. "How Aligned are Human Chart Takeaways and LLM Predictions? A Case Study on Bar Charts with Varying Layouts." IEEE VIS 2024 / TVCG 31(1):536–546, 2025**：4種の棒グラフレイアウト（縦並べ、横並べ、重ね、積み上げ）で3つの実験を行い、人間の takeaway と比べた。人間はレイアウトに応じて比較の仕方を変えるが、LLM は同じレイアウトでもデータによって比較のタイプが変わる。takeaway の事実の正確さと多様性も低い。— [arXiv](https://www.arxiv.org/abs/2408.06837) / [IEEE VIS](https://aa.ieeevis.org/year/2024/program/paper_v-full-1544.html)
- **Nguyen, Maeda, Geshvadi, Haehn. "Evaluating Graphical Perception with Multimodal LLMs." IEEE PacificVis 2025**（arXiv:2504.04221）：Cleveland & McGill (1984) の基本知覚課題と、位置対角度（円グラフ対棒グラフ）の比較を再現し、人間の結果と比べた。誤差の指標は MLAE で、棒グラフからの推定がより正確だった。— [arXiv](https://arxiv.org/abs/2504.04221)
- 関連："Towards Understanding Graphical Perception in Large Multimodal Models"（arXiv:2503.10857）は、グラフィカル知覚理論に基づく自動課題生成フレームワーク。"Understanding Graphical Perception in Data Visualization through Zero-shot Prompting of Vision-Language Models"（arXiv:2411.00257）は7つの知覚課題で人間と比較している（いずれも本文未読）。— [2503.10857](https://export.arxiv.org/abs/2503.10857) / [2411.00257](https://arxiv.org/html/2411.00257v1)
- 未検証（snippet のみ）：Charts-of-Thought（arXiv:2508.04842）は Claude 3.7 Sonnet の VLAT スコア50.17を報告している（人間平均28.82）。CALVI を使った研究（arXiv:2503.16632）では、誤解を招くチャートの識別が最大30.0%。Seto ほか "LLMs have Visualization Literacy: Now What?"（arXiv:2606.15136）は、最新の LLM が人間を超える VLAT 水準に達したと主張している。— [2508.04842](https://arxiv.org/html/2508.04842v1) / [2503.16632](https://export.arxiv.org/pdf/2503.16632) / [2606.15136](https://arxiv.org/abs/2606.15136)

### Inferences
- 「色と人物の対応」は、Bendeck & Stasko（色の区別）と Duan ら（色を多用するセグメント型）の双方で弱点として出ている。storyline では「色数（＝キャラクター数）」と「色の類似度（ΔE）」を独立変数にするのがよい。
- Hong ら（2501.16277）の「改変データで暗記を防ぐ」手法は、合成 storyline（架空の人物名や無意味な名前を使い、既知の物語は使わない）でそのまま担保できる。既知の物語（例：Star Wars）を使うと事前知識で答えられてしまう、という対照条件として使える。
- Wang ら（2408.06837）は、同じデータを複数のレイアウトで見せて人間と LLM の反応分布を比べており、この比較設計は「人間にも AI にも効く設計原則」という問いに最も近い先行例である。

### Gaps
- VIS コミュニティが storyline、Sankey、タイムラインを MLLM で評価した研究は見つからなかった。
- Charts-of-Thought、CALVI 研究、Seto らの数値は本文で確認していない。

## Q4. 設計要因の体系的操作、人間比較、ノードリンク図・タイムライン・Sankey、storyline への転用可能性

### Takeaway
グラフ画像の構造読解（VisionGraph、VGCure）は、ノードリンク図でも辺の列挙や関係情報の読み取りが弱いことを示している。一方、storyline、Sankey、alluvial、タイムライン、ガントチャートを含む VLM ベンチマークは、今回の調査範囲では確認できなかった（＝空白領域）。したがって、合成 storyline に正解のセッション表を持たせ、設計要因を統制し、人間と比較するベンチマークには新規性がある。

### Cited Findings
- **Li ほか. "VisionGraph: Leveraging Large Multimodal Models for Graph Theory Problems in Visual Context." ICML 2024（PMLR v235）**、arXiv:2405.04950：既存のテキスト版グラフベンチマークを NetworkX で画像化し、ノードと辺の記述を取り除いた。8種のグラフ問題を3段階の難易度で用意し、グラフごとに「ノード数を数える」「辺を列挙する」といった理解の質問と、グラフ理論の課題を付けた。約6,000サンプル。GPT-4V は DPR（論文が提案するプロンプト法）を使っても最短経路などで低い性能だった。— [PMLR](https://proceedings.mlr.press/v235/li24ab.html) / [arXiv](https://arxiv.org/abs/2405.04950v1)
- **Zhu ほか. "Benchmarking and Improving Large Vision-Language Models for Fundamental Visual Graph Understanding and Reasoning."（VGCure）arXiv:2412.13540**：22の課題で評価し、現行の LVLM は視覚グラフの基礎理解、特に関係情報が弱いと報告した。改善のためのファインチューニング手法 MCDGraph を提案している。— [arXiv](https://arxiv.org/html/2412.13540v2)
- 統制した要因と人間比較：BlindTest は合成画像で要因を統制したが、人間は「期待値100%」とするのみ。TraversalBench は合成画像で自己交差、曲がりくねり具合、紛らわしい線を操作した。Wang ら（2408.06837）はレイアウトを操作し、人間の実験データと比べた。Nguyen ら（2504.04221）は Cleveland & McGill の人間データと比べた。CharXiv は実チャートで人間の正答率80.5%を測った。— [BlindTest](https://arxiv.org/html/2407.06581v4) / [TraversalBench](https://arxiv.org/abs/2604.10999) / [Wang+](https://www.arxiv.org/abs/2408.06837) / [Nguyen+](https://arxiv.org/abs/2504.04221) / [CharXiv](https://arxiv.org/abs/2406.18521)
- storyline と LLM を扱う隣接研究としては Story Ribbons（arXiv:2508.06772）がある。LLM を使って storyline 可視化を作る側の研究で、VLM の読解評価ではない（snippet 確認のみ）。— [arXiv](https://arxiv.org/abs/2508.06772?context=cs)

### Inferences（Storyline 読解ベンチマークへ転用できる方法論）
- **生成**：VisionGraph のように「構造化された正解からレンダリング」する。セッション表（時刻 × グループ）を真値として生成し、storyline のレイアウトアルゴリズム（例：StoryFlow 系、交差最小化あり/なし）で描画する。
- **独立変数（BlindTest / TraversalBench 型の要因統制）**：交差数（TraversalBench の主因）、線間隔（BlindTest で近いほど悪化）、色数と色の類似度（Bendeck & Stasko、Duan ら）、ラベルの配置（線端のみ、各セッション、なし）、背景帯（場所のエンコード）、曲率と線幅、キャラクター数、時間ステップ数、解像度（BlindTest のキャンバスサイズ）。
- **タスク（低次から高次へ）**：①時刻 t に誰と誰が一緒にいるか（グルーピング）、②キャラクター X の線を追う（TraversalBench 型、最初の交差の前後で誤りを分けて分析）、③セッション表を完全に再構成する（ChartMimic 型の生成課題として、表の F1 や編集距離で採点）、④いつ、どの場所で会ったか（背景帯の読み取り）。
- **事前知識の統制**：架空の名前を使う（Hong らの改変 VLAT の発想）。既知の物語は対照条件にとどめる。
- **人間比較**：同じ刺激をクラウドソーシングの参加者で測る（CharXiv や Wang らの方式）。人間を「100%と仮定」するだけで済ませる BlindTest 方式は避ける。誤答を質的にコーディングして障壁を分類する（Duan らの方式）と、人間と AI に共通する障壁と AI 特有の障壁を分けられ、設計原則の導出に直結する。
- **介入条件**：推論や明示的な追跡指示の効果は限定的（Trace-Without-Tracking）なので、プロンプト条件よりも「設計による救済」（ラベルの反復、色の分離、交差の削減）の効果を測る方が研究の主張として強い。

### Gaps
- storyline、Sankey、alluvial、ガントチャートを含む VLM ベンチマークは確認できなかった。ChartBench（42小分類）、ChartQAPro、MMC の種別一覧を GitHub で精査する必要がある。
- タイムライン専用の VLM 読解ベンチマークは、今回の検索では見つからなかった。
- ノードリンク図について、レイアウト要因（辺の交差数など）を統制して VLM を評価した研究は、VisionGraph と VGCure の要約からは確認できなかった。
