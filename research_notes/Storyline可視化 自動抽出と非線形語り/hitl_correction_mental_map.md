# Human-in-the-loop correction of auto-extracted narrative data, uncertainty display, and layout stability (mental map)

対象テーマ: テキスト → 自動抽出 storyline データ（人物・場所・時間・セッション）→ 人が誤りを修正 → 修正前後で storyline レイアウトの配置一貫性を保ち、修正を容易にする。
検証ステータス: [V] = 出典ページ（arXiv abs / DOI / 出版社 / 大学リポジトリ / 学会プログラム）で書誌を確認済み。[P] = 検索結果のスニペットのみで確認（本文未読）。[U] = 未検証（要確認）。

## Q1. Visual analytics / HCI tools for correcting NLP extraction (entities, relations, events, character networks, storylines)

### Takeaway
小説・ニュースから抽出した結果を人が修正するツールはある（NER の曖昧性を解消するルール、イベントグラフのエディタ、エンティティ関係のキュレーション、LLM storyline パイプラインなど）。しかし、確認できた範囲では、自動抽出した storyline データ（人物×場所×時間のセッション）を修正する作業そのものを扱い、修正をまたいでレイアウトの安定性を設計目標にしたものは一つもない。ここが対象テーマの差分になる。

### Cited Findings
- [V] **Florian Stoffel, Wolfgang Jentner, Michael Behrisch, Johannes Fuchs, Daniel Keim. "Interactive Ambiguity Resolution of Named Entities in Fictional Literature." Computer Graphics Forum 36(3):189–200, 2017 (EuroVis 2017). DOI 10.1111/cgf.13179.** 小説の NER 出力について、文書内容とエンティティ文脈にもとづく後処理ルールをユーザが作って曖昧性を解消する。モデルの再学習が現実的でない場面を想定している。— [Eurographics DL](https://diglib.eg.org/handle/10.1111/cgf13179)
  - 差分: 修正対象はエンティティのラベル（誰か）まで。セッションや時間構造は扱わず、storyline レイアウトもない。修正をルールとして一括適用する点は、対象テーマの「誤りの伝播修正」の参考になる。
- [V] **Catherine Yeh, Tara Menon, Robin Singh Arya, Helen He, Moira Weigel, Fernanda Viégas, Martin Wattenberg. "Story Ribbons: Reimagining Storyline Visualizations with Large Language Models." IEEE VIS 2025（arXiv:2508.06772）.** 小説・脚本から LLM パイプラインで人物・場所・テーマ・シーンを抽出し、storyline 可視化として探索させる。36 作品でパイプラインを評価し、ユーザスタディも行った。abstract は「AI 系システムの限界と、それに対処するインタラクション・モチーフ」に触れている。検索スニペットによれば、LLM が抽出した情報の説明表示もある。— [arXiv](https://arxiv.org/abs/2508.06772)
  - 差分: 最も近い先行研究。ただし主目的は探索・分析であり、抽出誤りの「修正ワークフロー」や修正前後のレイアウト安定性は abstract に出てこない（本文は未確認）。→ 対象テーマの主比較対象にすべき。
- [V] **Li Ye, Lei Wang, Shaolun Ruan, Yuwei Meng, Yigang Wang, Wei Chen, Zhiguang Zhou. "StoryExplorer: A Visualization Framework for Storyline Generation of Textual Narratives." arXiv:2411.05435, 2024（cs.HC, 掲載先は記載なし）.** stroke annotation と GPT ベースの visual hints を組み合わせ、ユーザがテキストから story fragment を抽出して storyline を構築する。2 名の専門家とのフォーマティブ研究と、16 名へのインタビューを行った。— [arXiv](https://arxiv.org/abs/2411.05435)
  - 差分: 人が主導して作る（authoring）型で、自動抽出結果の誤り訂正ではない。レイアウト安定性の記述もない。
- [V] **Khanh Duy Nguyen, Zixuan Zhang, Reece Suchocki, Sha Li, Martha Palmer, Susan Brown, Jiawei Han, Heng Ji. "RESIN-EDITOR: A Schema-guided Hierarchical Event Graph Visualizer and Editor." arXiv:2312.03093, 2023.** 多文書ニュースから抽出したイベントグラフを、階層表示・出典トレース・直接編集で修正できる。著者らは、既存の IE 可視化ツールを超える機能だと主張している。— [arXiv](https://arxiv.org/abs/2312.03093)（学会採択先 [U]: ACL 系 demo の可能性があるが未確認）
  - 差分: 対象はイベントグラフ（ノードリンク）で、人物の時系列 storyline ではない。編集時のレイアウト安定性は abstract で扱っていない。
- [V] **Uroš Šmajdek, Ciril Bohak. "EntityWeaver: Visual Exploration and Curation of Named-Entity Relationships in Document Collections." arXiv:2609.37329, Technical Report, 2026-09.** 文書・言及・エンティティを結ぶグラフに、mention→entity リンクの不確実性を表示する。不確実性の見せ方は transfer function で調整でき、連動する原文ビューで文脈を確認して修正できる。— [arXiv](https://arxiv.org/abs/2609.37329)
  - 差分: 「不確実性表示 + 原文照合 + 修正」は対象テーマと同じ構成。ただしエンティティ同定の修正に限られ、時間軸の storyline も、修正時のレイアウト保存もない。
- [V] **Brian Felipe Keith-Norambuena, Fausto German, Eric Krokos, Sarah Joseph, Chris North. "Semantic Interaction for Narrative Map Sensemaking: An Insight-based Evaluation." Text2Story Workshop @ ECIR 2026（arXiv:2603.29651）.** 自動抽出した narrative map に semantic interaction を加え、33 名で比較した（timeline / 基本 map / SI 付き map）。SI 条件だけが timeline より有意に多くの insight を得た。質的分析で「corrective」と「additive」の 2 種類の SI を特定した。— [arXiv](https://arxiv.org/abs/2603.29651)
  - 差分: 抽出 narrative の「修正」を明示的に扱った数少ない実証研究。ただし narrative map（イベント連結図）であり、人物×時間の storyline ではない。レイアウト安定性は扱っていない。
- [V] Labatut & Bost の survey "Extraction and Analysis of Fictional Character Networks: A Survey"（arXiv:1907.02704; ACM Computing Surveys 掲載は [P]）は、character network を物語から抽出したグラフ（頂点＝人物、辺＝相互作用）と定義している。— [arXiv](https://arxiv.org/abs/1907.02704v4)
- [P] CHAPLIN（characters and places の相互作用ネットワーク抽出）は完全自動ではなく、基本となる人物・場所の認識に人の介入を求める。— [arXiv 1402.4259](https://arxiv.org/pdf/1402.4259)
- [P] John et al. "Visual Analytics for Narrative Text"（2016, SciTePress）は小説から固有表現を自動抽出し、人物・場所の共起関係を可視化する。— [SciTePress PDF](https://www.scitepress.org/Papers/2016/56698/56698.pdf)（著者名・会議名は未確認）
- [P] 中国古典小説について、LLM で台詞の話者を抽出し、フロントエンドで手動の曖昧性解消・誤り修正と章ごとのネットワーク表示を行う DH2025 発表がある。— [project page](https://yutong-yang.github.io/dh2025_pre_html/index.html)（書誌は未確認）
- [P] 関連（LLM×KG の検証 UI）: LinkQ の追跡研究（arXiv:2505.21512）では、KG の専門家でさえ「役立つ」可視化のために、LLM が誤っていても出力を過信した。— [arXiv](https://arxiv.org/abs/2505.21512)

### Inferences
- 既存の HITL 抽出ツールは、(i) エンティティ同定の修正（Stoffel 2017、EntityWeaver）、(ii) イベント・関係グラフの編集（RESIN-Editor、Narrative Map SI）、(iii) LLM storyline の探索（Story Ribbons）、(iv) 人主導の storyline 構築（StoryExplorer）に分かれる。「自動抽出した storyline のセッション構造（誰が・どこで・いつ一緒にいたか）を修正し、修正のたびに再レイアウトするときのレイアウト一貫性」を扱うものは、確認範囲では見つからなかった。
- LinkQ の過信の知見から、修正 UI は「直す箇所を見つけさせる」設計（不確実性の提示、原文照合）が必要と言える。

### Gaps
- Story Ribbons の本文中の「interaction motifs」に修正機能が含まれるかは未確認（本文未読）。対象テーマとの最重要比較なので本文で確認が必要。
- RESIN-Editor の正式採択先は未確認。
- ACL/NAACL demo track の対話的アノテーション一般（例: INCEpTION）は今回の検索で確認できず、記載していない。

## Q2. Visualizing uncertainty / confidence of automatically extracted text data to guide correction

### Takeaway
信頼度を単語やリンクに直接埋め込み（下線の不透明度、グラフ構造の確率など）、修正箇所の発見を助ける設計はある。ただし、信頼度表示が修正効率を上げるという証拠は弱く、反証もある。抽出した narrative・timeline データに特化した不確実性可視化は確認できなかった。

### Cited Findings
- [V] **Pantea Haghighatkhah, Mennatallah El-Assady, Jean-Daniel Fekete, Narges Mahyar, Carita Paradis, Vasiliki Simaki, Bettina Speckmann. "Characterizing Uncertainty in the Visual Text Analysis Pipeline." arXiv:2209.13498, 2022.** 可視テキスト分析のパイプラインを labeling・modeling・analysis の 3 段階に分け、6 種類の不確実性の源と伝播を整理した。最終出力だけでなく途中段階の不確実性も伝えるべきだと主張している。— [arXiv](https://arxiv.org/abs/2209.13498)
  - 差分: 理論的な枠組みで、システムや修正 UI ではない。抽出 → storyline → 修正のパイプラインのどこで不確実性が生じるかを説明する根拠に使える。
- [V] **Sunwoo Ha, Chaehun Lim, R. Jordan Crouser, Alvitta Ottley. "Confides: A Visual Analytics Solution for Automated Speech Recognition Analysis and Exploration." IEEE VIS 2024 short paper（arXiv:2405.00223）.** ASR の書き起こしで単語ごとの信頼度を下線の不透明度で示し、概観ビューでも信頼度を見せる。AI 書き起こしの後編集を楽にすることが目的。— [IEEE VIS 2024 program](https://aa.ieeevis.org/year/2024/program/paper_v-short-1100.html); [arXiv](https://arxiv.org/abs/2405.00223)
  - 差分: 音声→テキストの単語単位の修正で、構造化された storyline ではない。信頼度エンコーディング（不透明度・下線・色）の設計の参考になる。
- [P] 反証: "Evaluating ASR Confidence Scores for Automated Error Detection in User-Assisted Correction Interfaces"（arXiv:2503.15124, 2025）によれば、信頼度スコアによる誤り検出の性能は中程度にとどまった。信頼度にもとづく誤り提示は修正効率を上げず、参加者にとって有用でもなかった。— [arXiv](https://arxiv.org/html/2503.15124v1)
- [V] EntityWeaver（Q1 参照）は NLP の entity linking の不確実性を確率的グラフ構造に組み込み、transfer function で表示を調整できる。— [arXiv](https://arxiv.org/abs/2609.37329)

### Inferences
- 対象テーマで不確実性を表示するなら、「信頼度表示で修正が速くなる」と前提せず、評価で検証すべき（arXiv:2503.15124 の否定的な結果がある）。
- storyline では不確実性の単位が「人物同定」「場所」「時間順序」「セッションへの所属」と多層になる。Haghighatkhah et al. の段階別の枠組みが整理に使える。

### Gaps
- 抽出した timeline・storyline（時間順序や共起）の不確実性を可視化した VIS 論文は、今回の検索では見つからなかった。

## Q3. Evidence that layout stability (mental map preservation) helps users — dynamic graphs/timelines and editing

### Takeaway
古典的な実証研究の結果は一致しない。Purchase et al. 2006 は一部のタスクで効果ありとした。Archambault et al. 2011（TVCG）は誤答率・応答時間にほとんど影響なしとした。GD 2012 は向き付け（orientation）タスクで有意に速く誤りも少ないとした。2013 年のレビューは「決定的な証拠はまだない」と結論している。インタラクティブな「編集・修正」タスクでの安定性の効果を直接測った実験は確認できず、対象テーマが埋められる空白になっている。

### Cited Findings
- [P] **K. Misue, P. Eades, W. Lai, K. Sugiyama. "Layout Adjustment and the Mental Map." Journal of Visual Languages and Computing 6(2):183–210, 1995.** mental map の概念を提唱し、直交順序（orthogonal ordering）・近接性・トポロジーの保存として形式化した。レイアウト調整のアルゴリズムも提案している。— [typeset record](https://typeset.io/papers/layout-adjustment-and-the-mental-map-36y8o59qtx)（DOI はページ上で未確認）
  - 差分: 定義を与えた論文で、ユーザ実験はない。storyline では「ライン同士の上下順序」の保存が orthogonal ordering に当たる、と対応づけられる。
- [V] **Helen C. Purchase, Eve Hoggan, Carsten Görg. "How Important Is the 'Mental Map'? – An Empirical Investigation of a Dynamic Graph Layout Algorithm." Graph Drawing (GD 2006), LNCS 4372, pp. 184–195, 2007.** 動的グラフのレイアウトで mental map を保存する効果を初めて実証分析した。GraphAnimation の階層レイアウトで、パラメータ delta が局所的な品質と動的な安定性をトレードオフする。一部のタスク群で仮説を支持した。— [Glasgow eprints](https://eprints.gla.ac.uk/35828); [Springer Professional](https://www.springerprofessional.de/en/how-important-is-the-mental-map-an-empirical-investigation-of-a-/2765764)
- [V] **Daniel Archambault, Helen C. Purchase, Bruno Pinaud. "Animation, Small Multiples, and the Effect of Mental Map Preservation in Dynamic Graphs." IEEE TVCG 17(4):539–552, 2011.** small multiples は 5 つのタスクすべてでアニメーションより速かった。ただし同じ時刻スライスで追加されたノード・エッジの同定では誤りが多かった。mental map の保存は、どちらの条件でも誤答率・応答時間にほとんど影響しなかった。— [PubMed](https://pubmed.ncbi.nlm.nih.gov/20498503/); [HAL](https://hal.archives-ouvertes.fr/inria-00472423)
- [P] **Daniel Archambault, Helen C. Purchase. "Mental Map Preservation Helps User Orientation in Dynamic Graphs." Graph Drawing (GD 2012), LNCS 7704, 2013. DOI 10.1007/978-3-642-36763-2_42.** 検証したタスク（orientation＝特定要素を見失わずに追う）では、mental map を保存すると有意に速く、誤りも少なかった。対象数が増えてもこの結果は保たれた。— [Springer](https://rd.springer.com/chapter/10.1007/978-3-642-36763-2_42)（ページ取得はログインリダイレクトで失敗。タイトルと要旨は検索スニペットによる）
  - 対象テーマとの関係: 「修正した箇所とその周辺を見失わない」ことは orientation タスクに近い。安定性が効く根拠として最も直接的に使える。
- [P] 同著者らによる記憶性（memorability）の研究では、時間・誤答率に有意差はなかった。一方、質的データでは、保存すると記憶タスクが楽だと参加者が知覚していた。— [Monash record "The mental map and memorability in dynamic graphs"](https://research.monash.edu/en/publications/the-mental-map-and-memorability-in-dynamic-graphs/)（書誌の詳細は未確認）
- [V] **Daniel Archambault, Helen C. Purchase. "The 'Map' in the Mental Map: Experimental Results in Dynamic Graph Drawing." International Journal of Human-Computer Studies 71(11):1044–1055, 2013.** 一連の実験をまとめ、動的グラフ系列の理解で mental map が有効だという決定的な証拠を示した実験はまだない、と結論した。設計者・研究者への推奨も示している。— [Swansea Cronfa](https://cronfa.swansea.ac.uk/Record/cronfa23041); [Monash](https://research.monash.edu/en/publications/the-map-in-the-mental-map-experimental-results-in-dynamic-graph-d/)
- [P] 編集文脈: North の DynaDAG（インクリメンタル階層レイアウト）に関連する記述では、インタラクティブなプロセスモデルのビューアの利用者が「安定したインクリメンタルレイアウトと手動編集が不可欠」と述べたと報告されている。研究間で結果が割れていることや、安定性をユーザが調整できるようにする提案もある。— [arXiv 2406.11393 (Diagram Control and Model Order for Sugiyama Layouts)](https://arxiv.org/html/2406.11393v1)（一次文献の本文は未確認）

### Storyline 固有の安定性関連（参考）
- [V] **Shixia Liu, Yingcai Wu, Enxun Wei, Mengchen Liu, Yang Liu. "StoryFlow: Tracking the Evolution of Stories." IEEE TVCG 19(12):2436–2445, 2013. DOI 10.1109/TVCG.2013.196.** 離散最適化と連続最適化を組み合わせたハイブリッド手法で storyline を配置し、交差・wiggle・空白を最小化する。bundling や straightening などのリアルタイム操作に対応する。— [IEEE VIS 2013 program](https://ieeevis.org/year/2013/paper/infovis/storyflow-tracking-evolution-stories); [project page](https://shixialiu.com/publications/storyflow/index.html)
  - 差分: データは正しい前提のレイアウト最適化で、データ修正に伴う再レイアウトの安定性は検索範囲では確認できなかった。
- [V] **Tan Tang, Sadia Rubab, Jiewen Lai, Weiwei Cui, Lingyun Yu, Yingcai Wu. "iStoryline: Effective Convergence to Hand-drawn Storylines." IEEE TVCG 25(1):769–778, 2019（InfoVis 2018）. DOI 10.1109/TVCG.2018.2864899.** 5 種類の高レベル操作で、自動生成した storyline レイアウトをユーザが修正できるオーサリングツール。ユーザの操作を最適化の制約に組み込む。— [DBLP](https://dblp1.uni-trier.de/rec/journals/tvcg/TangRLCYW19.html); [XJTLU](https://scholar.xjtlu.edu.cn/en/publications/istoryline-effective-convergence-to-hand-drawn-storylines)（著者名は DBLP キー TangRLCYW19 と記憶による。要確認）
  - 差分: 修正するのは「レイアウト（見た目）」であって「データ（抽出誤り）」ではない。PlotThread（arXiv:2009.00249）は、iStoryline の操作が局所領域に偏り、全体の調整に手間がかかると指摘している。— [arXiv](https://arxiv.org/pdf/2009.00249)

### Inferences
- 安定性の効果はタスクに依存する。理解・比較タスクでは効果が小さく（2011, 2013）、要素を追う orientation タスクでは効果がある（2012）。対象テーマの「修正 → 結果確認」は、修正した人物ラインとその周辺を追う orientation 型なので、GD 2012 の知見が最もよく当てはまる、と論じられる。
- ただし既存の実験はいずれも「観察者が提示された変化を理解する」設定で、「ユーザ自身が編集した直後に結果を確認する」設定ではない。編集・修正タスクで安定性の効果を測ることは、対象テーマの実証的な新規性になりうる。
- storyline の安定性は、Misue の orthogonal ordering（ライン同士の上下順序）と位置の近接性で定義できる。

### Gaps
- インタラクティブな編集・修正タスクで、レイアウトの安定性が作業効率・誤りに与える効果を測った統制実験は確認できなかった。
- 「データ修正後の storyline 再レイアウトの安定性」を直接扱った論文（動的・インクリメンタルな storyline レイアウト）は今回確認できなかった。別途 "incremental storyline layout"、"streaming storyline" などの検索が必要。
- GD 2012 論文の本文（タスク定義・効果量）は未取得。
