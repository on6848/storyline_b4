# Storyline可視化の三つの空白を先行研究から特定する

三つの切り口はいずれも、確認した範囲では未着手の空白に当たる。ただし、どの切り口にも「近すぎて危ない」先行研究が1〜3本ある。**切り口1（抽出データの修正×mental map）**では、LLMでテキストからStorylineを作る研究（Story Ribbons, StoryExplorer）と、レイアウトの安定性を扱う研究（PlotThread, Tanahashi 2015, Stratiline）がそれぞれ別々に存在する。しかし「抽出誤りをデータとして直したとき、直していない部分の配置を保つ」研究と、編集タスクで安定性の効果を測った統制実験は見つからなかった。**切り口2（語り順と物語内時間の推定×非線形Storyline）**では、Story Curves が2つの順序を手作業で付け、自動推定を future work に残した。2026年のStoryline可視化サーベイも、時間ジャンプの表現を未解決課題に挙げている。ただしNLP側の基盤は弱く、小説のシーン分割は F1 24% にとどまり、フラッシュバック検出を評価した研究もない。そのため、脚本を対象にして半自動で進めるのが現実的である。**切り口3（VLMのStoryline読解ベンチマーク）**は、三つの中で新規性の根拠が最も明快である。Storyline、Sankey、タイムラインを含むVLMベンチマークは見つからなかった。一方で、線の交差・近接・単色経路に対するVLMの弱点は、BlindTest と TraversalBench で定量的に示されている。そのため、合成Storylineで設計要素を統制し、「読み取り誤り」と「描画誤り」を分けて測り、人と比べる実験計画を文献に沿って組める。学部論文の「アンカー」は三つすべてに接続する。切り口1では修正前後の一貫性、切り口2では軸切替時の線順序の保持、切り口3では人とAIの双方に読みやすい配置の条件になる。院テーマ「人とAIどちらにも優しいStoryline可視化設計原則」の中核には切り口3を置き、切り口1か2を応用先として組み合わせる構成が最も筋がよい。

## Storyline可視化のレイアウト研究は「1つの静的入力」を前提にしてきた

三つの切り口に共通する土台として、まずStoryline可視化のレイアウト研究の現状を押さえる。2026年に出た初の包括的サーベイ（Di Bartolomeo, Dobler, Filipov, Nöllenburg, Ehlers, "The Story(line) So Far", CGF 45(3), EuroVis 2026 STAR）は、最適化目的の大半が交差・wiggle・コンパクトさであり、**安定性を目的に持つ論文は Stratiline の1件だけ**と集計している。さらに「交差やwiggleが少ないほど理解しやすい」という前提自体が実証されていないことを open challenge に挙げている ([Survey PDF](https://www.cg.tuwien.ac.at/research/publications/2026/di_bartolomeo-2026-tss/di_bartolomeo-2026-tss-paper.pdf))。この二点は、切り口1（安定性）と切り口3（人とAIでの可読性の実証）の動機として、そのまま使える。

学部論文の基盤である StoryFlow（Liu, Wu, Wei, Liu, Liu, IEEE TVCG 19(12), 2013）は、関係木による順序付け、整列、二次計画によるコンパクト化を組み合わせたハイブリッド手法である。入力には **location tree（場所の階層）** を持ち、追加・削除・ドラッグ・LODバンドルをリアルタイムで実行できる。ただし本文中で「mental map」に触れるのは今後の課題の節だけで、編集前後の配置保持を明示した目的関数や制約はない ([StoryFlow PDF](https://www.shixialiu.com/publications/storyflow/paper.pdf))。学部論文の「前ビューへのアンカー」は、この欠けている部分を埋める拡張として説明できる。

一般の動的グラフ研究では、mental map を Misue, Eades, Lai, Sugiyama（JVLC 6(2), 1995）が直交順序・近接・トポロジーの保存として定式化した ([DOI](https://doi.org/10.1006/jvlc.1995.1010))。Storyline可視化では「線同士の上下順序」が直交順序に当たる。保存の効果を測った実験の結果は割れている。Archambault, Purchase, Pinaud（IEEE TVCG 17(4), 2011）は、保存が誤答率・応答時間にほとんど影響しないと報告した ([PubMed](https://pubmed.ncbi.nlm.nih.gov/20498503/))。Archambault & Purchase（IJHCS 71(11), 2013）は、決定的な証拠はまだないと総括した ([Swansea Cronfa](https://cronfa.swansea.ac.uk/Record/cronfa23041))。一方、GD 2012 の同著者論文 "Mental Map Preservation Helps User Orientation in Dynamic Graphs" は、要素を見失わずに追う **orientation 課題では保存が効く**と題名で主張している ([DOI](https://doi.org/10.1007/978-3-642-36763-2_42))。ただしこの論文は本文を取得できておらず、効果量やタスク定義は未確認である。

## 切り口1：データ修正をきっかけにした安定化は、まだ誰も扱っていない

### 近接研究は「抽出系」と「安定化系」に分かれ、両者が交わっていない

テキストから自動でStoryline可視化を作る研究のうち、最も新しく直接の先行研究は **Story Ribbons**（Yeh, Menon, Arya, He, Weigel, Viégas, Wattenberg, IEEE VIS 2025 / TVCG）である。主に gpt-4o-mini を使ったパイプラインで、場所の変化を境にシーンを区切り、人物・場所・感情・根拠の引用を抽出する。36作品の評価では、人物の捕捉率が SparkNotes 比 **94.3%**、LitCharts 比 **83.3%**、イベントの捕捉率が約90%だった。しかし arXiv HTML 版に、抽出データを編集・修正するUIの記述はなく（操作はフィルタ、ハイライト、LLMへの質問のみ）、データ変化に対するレイアウト安定性も論じていない ([arXiv HTML](https://arxiv.org/html/2508.06772v1); [DOI](https://doi.org/10.1109/tvcg.2025.3634265))。**StoryExplorer**（Ye, Wang, Ruan ほか, IEEE THMS 55(5), 2025）は、ストローク注釈とGPTのヒントで物語の断片を抽出し、StoryFlow で描画する。Modify / Delete による修正と、同じ内容の全出現箇所への修正の伝播を備える。ただし主眼は人が主導して作る authoring であり、修正のたびに起きるレイアウト変化の抑制は主題ではない ([arXiv HTML](https://arxiv.org/html/2411.05435v1); [DOI](https://doi.org/10.1109/thms.2025.3592357))。「自動抽出を不完全な足場とみなし、人が直す」という思想は、TimeLineCurator（Fulda, Brehmer, Munzner, IEEE TVCG 2016 / VAST 2015）と Story Curves の脚本タグ修正UIにもある。ただし前者はイベントのタイムライン、後者は脚本の行タグが対象である ([UBC](https://www.cs.ubc.ca/group/infovis/software/TimeLineCurator/); [Harvard VCG](https://vcg.seas.harvard.edu/publications/20180101-visualizing-nonlinear-narratives-with-story-curves/paper))。

安定化系の研究では、安定化のきっかけ（トリガー）が四種類に分かれる。**Tanahashi, Hsueh, Ma（IEEE TVCG 21(6), 2015）** はストリーミングデータを扱い、既存レイアウトを固定したまま新しいデータだけを最適化する ([DOI](https://doi.org/10.1109/tvcg.2015.2392771))。**PlotThread**（Tang ほか, IEEE TVCG 27(2), 2021）は設計原則 D1 に「エージェントが生成するStorylineをユーザーの作業中のものに似せ、メンタルマップを保つ」を掲げる ([arXiv](https://arxiv.org/pdf/2009.00249))。その前身の **iStoryline**（Tang ほか, IEEE TVCG 25(1), 2019）は、ユーザーの操作を StoryFlow の各段の数学的制約に変換する ([DOI](https://doi.org/10.1109/tvcg.2018.2864899))。**Dobler, Gupta, Kindermann, Montecchiani, Nöllenburg（GD 2026）** は、固定した部分レイアウトに欠けたキャラクタを挿入する問題の計算量を示した ([arXiv](https://arxiv.org/html/2603.08340v1))。まとめると、トリガーは「時間方向の追加」「デザイン操作」「フィルタ・選択」「欠落の補完」であり、**抽出誤りの訂正（人物の統合・分離、セッション所属や場所の付け替え）をトリガーにした研究は存在しない**。

| 論文 | 何をしたか | 本テーマとの差分 |
|---|---|---|
| Yeh et al., Story Ribbons, IEEE VIS 2025 | LLMで小説・脚本から抽出してStoryline化し、精度を評価（36作品） | 修正UIなし、安定性の議論なし、場所の粒度なし |
| Ye et al., StoryExplorer, IEEE THMS 2025 | ストローク＋GPTで断片を抽出、StoryFlowで描画、修正を伝播 | authoring が主眼。修正時の配置保持は主題外 |
| Tang et al., PlotThread, IEEE TVCG 2021 | 強化学習との共同オーサリング。D1でメンタルマップ保持を明言 | 保持の対象はデザイン操作。データ修正ではない |
| Tang et al., iStoryline, IEEE TVCG 2019 | ユーザー操作を最適化の制約に変換 | 触った部分だけを固定し、触っていない部分の旧配置は保たない |
| Tanahashi, Hsueh, Ma, IEEE TVCG 2015 | ストリーミングで既存部分を凍結し、追加分だけ最適化 | 右端への追加のみ。過去部分の修正には凍結が使えない |
| Dobler et al., GD 2026 | 固定レイアウトへのキャラ挿入の計算量 | 挿入だけを扱う。削除・移動・連続座標は扱わない |
| Archambault & Purchase, GD 2012 | orientation 課題でmental map保存が有効 | 観察者が変化を見る設定。自分で編集した直後の確認ではない |

### 不確実性の表示は「効く」と仮定せず、検証の対象にする

修正箇所を見つけやすくする設計では、信頼度を直接埋め込む前例がある。Confides（Ha, Lim, Crouser, Ottley, IEEE VIS 2024 short）は、ASR書き起こしの単語ごとの信頼度を下線の不透明度で示した ([IEEE VIS 2024](https://aa.ieeevis.org/year/2024/program/paper_v-short-1100.html))。Haghighatkhah ほか（arXiv:2209.13498, 2022）は、可視テキスト分析のパイプラインにおける6種類の不確実性の源を段階ごとに整理し、中間段階の不確実性も伝えるべきだと主張した ([arXiv](https://arxiv.org/abs/2209.13498))。ただし反証もある。ASR信頼度による誤り提示は修正効率を上げず、参加者にとって有用でもなかったという報告がある ([arXiv 2503.15124](https://arxiv.org/html/2503.15124v1))。この報告は検索結果のスニペットでしか確認しておらず、本文は未読である。抽出済みの narrative の「修正」を実証的に扱った数少ない研究として、Keith-Norambuena ほか（Text2Story @ ECIR 2026）がある。narrative map への semantic interaction を33名で評価し、「corrective」型の操作を特定した。ただし対象はイベント連結図で、人物×時間のStorylineではない ([arXiv](https://arxiv.org/abs/2603.29651))。

### 新規性の余地と、近すぎて危ない先行研究

**新規性の余地**は三層に分かれる。第一に技術面では、データ修正（人物の統合・分離、セッション所属の変更、場所の付け替え）に対し、凍結ではなく二次計画上のソフトなアンカー項で旧配置に近づける再レイアウトである。Tanahashi 2015 の凍結方式は過去の時刻の修正に使えない。Dobler ほか GD 2026 は、ハード固定での拡張が計算的に難しくなりうることを示しており、ソフトなアンカーを選ぶ論拠になる。第二に評価面では、**編集・修正タスクでレイアウト安定性が作業時間と見落としに与える効果を測った統制実験が、確認した範囲では一つもない**。既存の mental map 実験は、いずれも観察者が提示された変化を理解する設定である。第三に指標面では、修正前後の線順序の Kendall τ 距離、縦位置の変位量、交差・wiggle の悪化量のトレードオフを示す。アンカーの重みをユーザーが調整できるようにする設計は、安定度を調整可能にすべきだという動的グラフ側の提案とも整合する（[arXiv 1608.08936](https://arxiv.org/pdf/1608.08936) の関連研究節。原典は未確認）。比較対象には「修正のたびに StoryFlow を一から再計算する方式（StoryExplorer 相当）」を置くのが自然である。

**近すぎて危ない先行研究**は四つある。最も危険なのは **Stratiline**（Zhang, Chen, Yong, Computers & Graphics 127:104166, 2025）である ([DOI](https://doi.org/10.1016/j.cag.2025.104166))。サーベイによれば、「フィルタ・選択の変化時にレイアウト変化を最小化する安定性目的」を持つ唯一の論文であり、**場所の階層**の探索支援でも引用されている。学部論文（場所階層の粒度×配置保持）とも重なる可能性が高い。**ただし本文は未読で、内容はサーベイの記述に頼っている。**引き金が「フィルタ・選択」で「データ修正」ではないという差分も、本文で確かめるまで確定できない。二つ目は **"Line Anchoring of Line in Storyline Visualization"**（Sondag, Filipov, Miksch, Archambault ほか, OSF 2025-03）である。題名が学部論文の「アンカー」と重なるが、OpenAlex に project として登録されているだけで、アブストラクトも本文も取得できなかった ([OSF](https://osf.io/6ak9p))。**中身・出版状況とも不明で未検証であり、指導教員と必ず確認すべき**項目である。三つ目は PlotThread で、「メンタルマップ保持」を明言しているので、差分（保持の対象がデザイン操作かデータ修正か）を明確に書かないと新規性が埋もれる。四つ目は Story Ribbons で、本文で述べられた interaction motifs を精読し、修正機能が含まれないことを確かめておく必要がある。

## 切り口2：二つの順序の自動推定とStoryline上での切替は空いているが、NLP側が律速になる

### 可視化側：二つの順序を描いた研究は、手作業のデータに頼っている

**Story Curves**（Kim, Bach, Im, Schriber, Gross, Pfister, IEEE TVCG 2018 / InfoVis 2017）は、映画脚本のシーンを、横軸に語りの順、縦軸に物語内の時系列順をとって置き、曲線の蛇行で非線形性を示した。nonlinearity index も定義している。脚本のパースは自動だが、**時系列順はユーザーがドラッグ＆ドロップで並べ替え、10本の映画で1本あたり30〜60分かかった**。著者は「イベント順序付けの自動支援」と mixed-initiative system を future work に挙げている ([Edinburgh PDF](https://www.pure.ed.ac.uk/ws/portalfiles/portal/45220909/2018_StoryCurve_InfoVis.pdf))。表現は散布・曲線図で、キャラクター線の並び（Storylineレイアウト）は持たない。軸の反転はあるが、論文中にアニメーション遷移の記述はない。duration（物語時間の実際の隔たり）は表現できないことが課題として残されている。

DH分野では二つの例がある。**Narrelations**（Schwan, Jacke, Kleymann, Stange, Dörk, DHQ 13(3), 2019）は、後説法（analepsis）と先説法（prolepsis）を円形図で符号化したが、データは19世紀ドイツ語短編8作への人手アノテーションである ([DHQ](https://dhq.digitalhumanities.org/vol/13/3/000414/000414.html))。Columbia の "Wandering Rocks" は、fabula と sjužet の切替をアニメーションで見せた地図ベースのプロジェクトで、査読論文ではない ([xpmethod](https://xpmethod.columbia.edu/lit-mod-viz/2017-01-07-mapping-fabula-and-sjuzet.html))。**Timelines Revisited**（Brehmer, Lee, Bach, Riche, Munzner, IEEE TVCG 23(9), 2017）は、chronological ⇄ sequential のスケール遷移をアニメーションで示した。ただし単一の事象列のスケール変換であり、二つの順序の対応やキャラクター線の保持は扱っていない ([project](https://timelinesrevisited.github.io/))。Storyline可視化の側では、**Yarn 拡張**（Padia, Bandara, Healey, Computers & Graphics 78, 2019）がフラッシュバックや複数タイムラインを扱う。しかし物語はプランニングで生成したもので、表現はノードリンクグラフである ([NCSU](https://healey.csc.ncsu.edu/publications/15753))。前述のサーベイは §5.2 "Temporal Oddities" で、時間ジャンプやタイムトラベルの表現を open challenge と明記している。本文に "flashback" と "nonlinear" は一度も出てこない ([Survey PDF](https://www.cg.tuwien.ac.at/research/publications/2026/di_bartolomeo-2026-tss/di_bartolomeo-2026-tss-paper.pdf))。

### NLP側：シーン単位の物語内時間を推定する道具はまだない

時間関係抽出の資源は充実しているが、ほぼすべてが**ニュースの事象ペア単位**である。TempEval-3（UzZaman ほか, SemEval 2013）([ACL](https://aclanthology.org/S13-2001/))、MATRES（Ning, Wu, Roth, ACL 2018。開始点で注釈して一致率を上げた）([ACL](https://aclanthology.org/P18-1122/))、TDDiscourse（Naik, Breitfeller, Rosé, SIGDIAL 2019）がこの系統に入る。TDDiscourse は文をまたぐ事象ペアを注釈し、**談話レベルでは最先端モデルの性能が落ちる**ことを示した ([ACL](https://aclanthology.org/W19-5929/))。物語寄りの研究には二つある。Kolomiyets, Bethard, Moens（ACL 2012）は児童向けの短い物語を時間依存木にした ([ACL](https://aclanthology.org/P12-1010/))。NarrativeTime（Rogers ほか, LREC-COLING 2024）は、事象をタイムライン上に配置して分岐も表す方式で、102,313件の時間リンクを得た ([ACL](https://aclanthology.org/2024.lrec-main.1054))。

長編の物語では、各段階に壁がある。**シーン分割は、ドイツ語大衆小説で BERT の F1 が24%** にとどまる（Zehe ほか, EACL 2021）([ACL](https://aclanthology.org/2021.eacl-main.276))。物語内の経過時間の回帰では、fine-tune した RoBERTa が Spearman ρ=0.782 なのに対し、プロンプトだけの GPT-4o は 0.485 だった（Bamman, Chang, Lucy, Zhou, CHR 2024）([arXiv](https://arxiv.org/html/2410.12029v1))。フラッシュバックについては、Han, Chen, Tian, Peng（NAACL 2022）が時間プロンプトで「生成」した研究があり、事前学習データが単調な時系列順に偏っていると指摘している ([ACL](https://aclanthology.org/2022.naacl-main.104))。一方、**自動検出を精度つきで評価した研究は見つからなかった**。注釈の側では、Heyns & van Zaanen（WNU 2024）がミステリー小説向けに analepsis / prolepsis の定義を標準化した ([ACL PDF](https://aclanthology.org/anthology-files/pdf/wnu/2024.wnu-1.9.pdf))。評価用の正解に最も近い資源は、Raiyan, Tariquzzaman, Ishmam, Huang（arXiv 2610.21468, 2026-10）である。出版作品83件で、同じイベントリストに時系列順と語り順の両方を注釈している。19モデルすべてが出版作より時系列寄りに語り、読者71人は要求に応じて書かれた非線形版の81%を「追いにくい」と判断した ([arXiv](https://arxiv.org/abs/2610.21468))。ただし**査読中**であり、各作品12〜20個のキーイベント単位で、シーンを網羅してはいない。

| 論文 | 何をしたか | 本テーマとの差分 |
|---|---|---|
| Kim et al., Story Curves, IEEE TVCG 2018 | 語りの順×時系列順の2次元図。時系列順は手作業 | 自動推定なし。Storylineの線の並びなし。遷移アニメなし |
| Brehmer et al., Timelines Revisited, IEEE TVCG 2017 | chronological⇄sequential のアニメーション遷移 | 単一の事象列。二つの順序の対応も線の保持もない |
| Padia et al., Yarn 拡張, C&G 2019 | フラッシュバック・複数タイムラインを表示 | 生成した物語が入力。ノードリンク型 |
| Schwan et al., Narrelations, DHQ 2019 | analepsis/prolepsis を円形図で符号化 | 人手注釈。Storylineではない |
| Raiyan et al., arXiv 2026（査読中） | 83作品に時系列順と語り順を注釈。生成を評価 | 推定精度は未報告。粒度はキーイベント |
| Zehe et al., EACL 2021 | 小説のシーン分割タスクを定義（BERT F1 24%） | 時間順は扱わない。分割が律速段階であることを示す |
| Bamman et al., CHR 2024 | 経過時間の回帰（ρ 0.78 vs LLM 0.49） | 絶対時刻もシーン間の順序も推定しない |

### 新規性の余地と、近すぎて危ない先行研究

**新規性の余地**は次の三点の組み合わせにある。(a) テキストからシーン単位で語り順と物語内の相対順序を推定する。(b) Storyline可視化の x 軸を二つの順序の間で切り替え、そのとき線の縦の並びを保つ（学部論文のアンカーを時間軸方向に転用する）。(c) 一方の順序で描いた図の上に、もう一方の順序をたどる逆向きの弧を重ねてフラッシュバックを示す。Story Curves の著者が future work に残した部分と、サーベイの "Temporal Oddities" に同時に答える構図になる。推定の不確実性（vague な関係、時刻不明のシーン）を半順序や不確実帯として描く設計も、既存の可視化にはない。実現面の判断としては、シーン分割の難しさ（F1 24%）とLLMの時系列順バイアスを考えると、**完全自動ではなく「LLMが下書きし、人が確認・修正する」半自動パイプラインを、柱書き（INT./EXT.）でシーン境界が得られる映画脚本から始める**のが堅実である。この半自動化は切り口1の修正ループと同じ構造なので、二つの切り口は一つのシステムに統合できる。フラッシュバックの頻度は低く、章の切れ目300件のうち analepsis は2%だった（CHAPTERBREAK, Sun ほか 2022 ([arXiv](https://arxiv.org/pdf/2204.10878))。著者全員と掲載先は未確認）。そのため評価用には、非線形作品を意図的に集めたコーパスが必要になる。

**近すぎて危ない先行研究**の筆頭は **Story Curves** である。二つの順序の可視化、脚本の自動パース、修正UIをすでに持ち、自動推定を自ら future work に挙げているので、同じグループが続報を出す可能性がある。差分は「Storylineの線の並び」と「推定の自動化」の二点で明確に立てる必要がある。次に **Timelines Revisited** で、「軸の切替をアニメーションで見せる」だけでは新規性にならない。**Raiyan ほか 2026** はデータ資源として使えるが、同じグループが推定タスクに進むと NLP 側の貢献が重なる。Richard Brath のブログ（2023, 査読なし）は、world-time と narrative sequence の区別やフラッシュバックの描き方をスケッチで提案している ([blog](https://richardbrath.wordpress.com/2023/10/04/storyline-visualizations/))。アイデアとしては公開済みなので、引用して差分を示しておくべきである。

## 切り口3：Storylineは、VLMの三つの既知の弱点が重なる図である

### VLMは線の交差・近接・単色経路で失敗し、Storylineはその全部を含む

低レベル知覚の研究は、Storyline可視化の読みにくさを予測している。**BlindTest**（Rahmanzadehgervi, Bolton, Taesiri, Nguyen, "Vision language models are blind", ACCV 2024）は合成画像で要因を統制した。2本の折れ線の交差を数える課題の平均正答率は **56.84%**（最良の Claude 3.5 Sonnet でも 75.36%、GPT-4o は 41.61%）で、線同士が近いほど悪化した。簡略化した地下鉄路線図で単色の経路をたどる課題は平均 **42.06%** だった ([arXiv v4](https://arxiv.org/html/2407.06581v4); [CVF](https://openaccess.thecvf.com/content/ACCV2024/papers/Rahmanzadehgervi_Vision_language_models_are_blind_ACCV_2024_paper.pdf))。ただし人間の正答率は実測せず「期待値100%」としている。数値は版によって異なり、全7課題の平均として 58.07% と記す版もある。**TraversalBench**（Petrova, Chen, Soljačić, arXiv 2604.10999, 2026）は、自己交差を難しさの主因と特定し、**最初の交差で性能が急落する**ことを示した。読み順課題では一貫した左→右バイアスも見つかっている ([arXiv](https://arxiv.org/abs/2604.10999))。**Hong ほか "VLMs Trace Without Tracking"**（arXiv 2605.15672、コメント欄に NeurIPS 2026 採録とある）は、近くに競合する経路があると乗り移る誤りが起きること、その情報が視覚エンコーダの段階ですでに弱まっていること、推論量を増やしたり明示的に「たどれ」と指示したりしても安定しないことを示した ([arXiv](https://arxiv.org/abs/2605.15672))。Storyline可視化には、交差、平行に束ねられた近接線、色だけによる同一人物の表示がすべて含まれる。VLMが読めない・再現できないのは、これらの知見と整合する。

可視化リテラシーの研究では、色の扱いが繰り返し弱点として現れる。Bendeck & Stasko（IEEE VIS 2024 / TVCG 31(1), 2025）は、GPT-4 が値の読み取りと色の区別を苦手とすることを示した ([PDF](https://faculty.cc.gatech.edu/~john.stasko/papers/vis24-llm.pdf))。Duan, Jiang, Varona, Nobre（arXiv 2601.12585, 2026）は誤答309件をオープンコーディングし、人間向けの障壁の枠組みに**機械特有の障壁2種**を加えた ([arXiv](https://arxiv.org/abs/2601.12585))。逆の結果として、Valentim ほか "The Plot Thickens"（arXiv 2504.02217, 2025）は、VLATを380枚に拡張した結果、**色パレットは正答率に有意な影響がなく、プロットの型とタイトルは有意に影響する**と報告した ([arXiv](https://arxiv.org/abs/2504.02217))。LegendBench（Zhang ほか, arXiv 2609.24172, 2026）は、凡例だけを反実仮想的に変える刺激群を使い、**凡例とマークの結合**が持続的なボトルネックだと示した ([arXiv](https://arxiv.org/abs/2609.24172))。人とAIの比較設計の先例としては Wang, Hoffswell, Thane, Bursztyn, Bearfield（IEEE VIS 2024）がある。4種の棒グラフレイアウトで、人間はレイアウトに応じて比較の仕方を変えるのに、LLMはデータによって変わることを示した ([arXiv](https://www.arxiv.org/abs/2408.06837))。

再構成の評価では、三つの研究の設計を組み合わせられる。ChartX（Xia ほか, IEEE TIP）は、構造抽出（SCRM）と再描画（GPT-score）を別タスク・別指標にしている。正解表を与えると QA が 52.32、予測表だと 40.19 になり、**抽出誤りが下流の推論に波及する**ことを示した ([arXiv HTML](https://arxiv.org/html/2402.12185))。ChartMimic（Yang ほか, ICLR）は、実行トレースから Text / Layout / Type / Color の要素別F1を取る。この低レベル指標の人手評価との相関（r=0.768）は、GPT-4o による画像類似の採点（0.704）より高い ([arXiv HTML](https://arxiv.org/html/2406.09961))。DePlot（Liu ほか, Findings of ACL 2023）の RMS は、表を「(行, 列)→値」の写像の集合として比べるので、行列の並べ替えに不変である。人手評価との Pearson 相関は、旧指標の 0.46 から 0.87 に上がった ([arXiv HTML](https://arxiv.org/html/2212.10505))。

| 論文 | 何をしたか | Storylineベンチとの差分・転用点 |
|---|---|---|
| Rahmanzadehgervi et al., BlindTest, ACCV 2024 | 合成画像で交差数え・経路追跡などを統制 | 人間は実測せず。線間隔・解像度の統制方法を転用する |
| Petrova et al., TraversalBench, arXiv 2026 | 自己交差・曲がりくねり具合・紛らわしい線を統制した経路追跡 | 汎用の折れ線が対象。「最初の交差」前後の誤り分解を転用する |
| Hong et al., Trace Without Tracking, NeurIPS 2026（採録表記） | 追跡失敗の内部原因を解析 | プロンプトでの救済は限定的なので、設計で救済する根拠になる |
| Valentim et al., The Plot Thickens, arXiv 2025 | VLAT拡張で設計要素の効果を検定し、MLLM向け原則を提案 | 汎用チャート。人とAIを同じ刺激で比べていない |
| Zhang et al., LegendBench, arXiv 2026 | 凡例だけを反実仮想的に変えた診断 | ラベル方式の統制の雛形になる |
| Wang et al., IEEE VIS 2024 | 同じデータ・複数レイアウトで人とLLMを比較 | 棒グラフが対象。比較設計の雛形になる |
| Xia et al., ChartX / Yang et al., ChartMimic / Liu et al., DePlot | 抽出と描画の分離、要素別F1、順序不変の比較 | Storylineの「値」は離散のグループ所属なので、指標を作り直す必要がある |

### 新規性の余地と、近すぎて危ない先行研究

**新規性の余地**は四点ある。第一に、Storyline、Sankey、alluvial、タイムラインを含むVLMベンチマークは確認した範囲で存在せず、画像のStorylineをVLMに読ませる・再現させる研究も見つからなかった。第二に、Storyline可視化に固有の「値」は、時刻ごとの人物集合の分割（セッション）である。これは数値読み取りのベンチマークとも経路追跡のベンチマークとも違う「束の意味」を問う。第三に、**同じ刺激で人を実測し、AIと比べる**ことで、サーベイが未実証とした「交差・wiggle が少ないほど理解しやすい」という前提を、人とAIの両方で初めて検証できる。第四に、読み取り誤りと描画誤りを分けることで、「VLMが再現できない」原因が知覚にあるのかコード生成にあるのかを切り分けられる。

**近すぎて危ない先行研究**は、TraversalBench と Trace Without Tracking である。合成Storylineで「線を追えない」ことを示すだけでは、これらの追試にしかならない。グルーピング、セッションの再構成、人との比較、設計への介入まで進む必要がある。Valentim ほかは「MLLMに読みやすい設計原則」をすでに提案しているので、差分は「Storyline固有の要素」と「人とAIの両方」で示す。LegendBench はラベル方式の統制で先行しているので、反実仮想の設計を借りたことを明記する。

## 切り口3の実験計画：合成Storylineで設計要素を統制し、読み取りと描画を分ける

### データ生成は「正解のセッション表から描画する」一方向にする

刺激は VisionGraph（Li ほか, ICML 2024）と同じく、構造化された正解からレンダリングする ([PMLR](https://proceedings.mlr.press/v235/li24ab.html))。まず時刻×グループのセッション表を真値として乱数で生成し、キャラクター数、時刻数、セッションの大きさ、場所の階層を難易度パラメータとして制御する。描画には自前の StoryFlow 系実装（storyflow-d3）を使い、交差最小化の有無とアンカーの有無を切り替えられるようにして、SVG で出力する。これにより、同じデータで設計要素だけを変えた**反実仮想セット**（LegendBench 方式）が作れ、正解構造との照合も自動化できる。事前知識で答えてしまうことを防ぐため、人物名は架空の名前か無意味な綴りにする。データを改変して暗記を防ぐ Hong ほか（arXiv 2501.16277）の考え方に倣うもので、既知の物語（xkcd の Movie Narrative Charts など）は「知識で答える」かどうかを見る対照条件と、外的妥当性の確認に少数だけ使う ([arXiv](https://arxiv.org/abs/2501.16277v1))。

### 統制する設計要素は、先行研究の失敗要因に一対一で対応させる

| 設計要素（独立変数） | 水準の例 | 根拠と予測 |
|---|---|---|
| 交差数 | 最小化あり／なし、交差数を段階的に変える | TraversalBench：最初の交差で急落する |
| 線間隔・束の密度 | 狭い／標準／広い | BlindTest：近いほど悪化し、離すと改善する |
| 色数・色の類似度（ΔE） | キャラ数に応じた色、近い色／遠い色 | Bendeck & Stasko では弱点、Valentim では有意差なし。両者の食い違いを検証する |
| ラベル方式 | 凡例のみ／線端のみ／再登場ごと／なし | LegendBench：凡例とマークの結合がボトルネック |
| 場所の背景帯 | あり／なし、階層の粒度（学部論文の地方／県／市） | 場所の読み取り課題に効く |
| wiggle・曲率・線幅 | 直線化あり／なし | StoryFlow の直線化操作に対応する |
| アンカー（前ビューへの近さ） | あり／なし（系列で提示する場合） | 切り口1・2との接続点 |
| キャラ数・時刻数・解像度 | 小／中／大 | BlindTest はキャンバスサイズを統制した |
| 機械可読データの同梱 | 画像のみ／SVGのdata属性あり | Chartem・InvVis 型の上限効果を測る |

### タスクは低次から高次へ並べ、読み取りと描画を別タスクにする

ChartX の二タスク分離に倣い、読み取り（画像→構造）、描画（正解構造→図）、通しの再現（画像→図）を分ける。**T1a グルーピング**は「時刻 t に X と一緒にいるのは誰か」、**T1b 線の追跡**は「X の線をたどり、通過したセッションを順に答える」で、TraversalBench に倣って最初の交差の前後で誤りを分けて数える。**T1c 場所の読み取り**は「X と Y が会ったのはいつ、どこか」、**T1d セッション表の完全な再構成**は JSON で出力させる。**T2 描画**は、正解のセッション表を与えて D3/SVG のコードを書かせる。**T3 通しの再現**は、画像を与えて同じStoryline可視化を再現するコードを書かせる。T3 の失敗が、T1（読み取り）と T2（描画）の成績でどこまで説明できるかを分析の主軸にする。

### 評価指標は、レイアウトの非一意性に不変な読み取り指標と、描画指標に分ける

Storyline可視化のレイアウトは一意ではない。そのため読み取りの採点は、画素ではなく構造で行う。グループのIDは任意のラベルなので、時刻ごとの分割の一致度で比べる。具体的には、**共起ペア (i, j, t) の集合の precision / recall / F1**（ラベルの付け方にも縦順序にも不変）、時刻ごとの Adjusted Rand Index、各キャラの登場区間の F1 を使う。名前の照合には、DePlot の RMS と同じく正規化 Levenshtein に閾値を設ける。precision と recall を分けて報告すれば、ChartMimic が分類した「捏造（Extraneous）」と「見落とし（Missing）」を区別できる。描画の採点では、まず生成コードの実行成功率を見る。次に、生成された SVG の data バインドを解析して構造を逆抽出し、入力と一致するかを確かめる（ChartMimic の code tracer と同型のラウンドトリップ評価）。そのうえで、交差数・wiggle・空白を正解図の値との比で評価する。同じレイアウトの再現を求める場合に限って、縦順序の Kendall τ を時刻ごとに計算し、読み取りの指標とは混ぜない。VLMによる画像類似の採点は補助にとどめる。誤りのタクソノミは次のように分ける。読み取り側は、名前の誤読、交差後の同一性の取り違え、グループ境界の誤り、捏造。描画側は、実行失敗、データ形状の不一致、交差過多、ラベル欠落である。ただし**これらの指標が人の判断と相関するかは未検証**である。DePlot が行ったような小規模な人手評価で、相関を確かめてから本実験に入る。

### 人との比較は同じ刺激で実測し、障壁を共通のものとAI特有のものに分ける

BlindTest のように人間を「期待値100%」と仮定する方式は避ける。CharXiv（人間 80.5% vs GPT-4o 47.1%）や Wang ほかと同じく、同じ刺激をクラウドソーシングの参加者に提示し、正答率と回答時間を実測する ([NeurIPS](https://proceedings.neurips.cc/paper_files/paper/2024/hash/cdf6f8e9fd9aeaf79b6024caec24f15b-Abstract-Datasets_and_Benchmarks_Track.html))。人の課題は T1 系（読み取り）に限る。誤答は Duan ほかの方式でオープンコーディングし、「人とAIに共通する障壁」と「AI特有の障壁」に分類する。設計原則の判定基準は、**ある設計要素の水準が人とAIの両方の誤りを減らすか**とし、片方だけを改善する要素はトレードオフとして別に報告する。これが院テーマ「人とAIどちらにも優しい」に対する直接の答えになる。

### 段階的な実験は、失敗の再現から設計介入へ進める

| 段階 | 内容 | 判定・出口 |
|---|---|---|
| 0. 予備 | 少数の合成図で、Claude などの再現失敗を T1 と T2 に分解する | 失敗が読み取り側か描画側かの見当をつける |
| 1. 低次知覚 | 最小のStoryline（2〜5人）で、交差数・線間隔・色だけを掃引し T1b を測る | BlindTest / TraversalBench の傾向を再現するか |
| 2. 中次読解 | キャラ数・時刻数を増やし、ラベル方式・背景帯を加えて T1a〜T1d を測る | Storyline固有の失敗（束の誤グルーピング）を特定する |
| 3. 再現の分解 | T2・T3 を実施し、T3 の誤りを T1・T2 で説明する | 「再現できない」原因を定量的に配分する |
| 4. 人との比較 | 段階2の刺激の一部で人を実測し、誤りをコーディングする | 共通の障壁とAI特有の障壁の一覧 |
| 5. 設計介入 | 反実仮想セットで、ラベルの反復・色の分離・交差削減・データ同梱の効果を測る | 人とAIの両方に効く設計原則の候補 |
| 6. 外的妥当性 | 論文図や既知の物語の実図で、原則が成り立つかを確かめる | 合成から実図への一般化の程度 |

プロンプトの工夫（推論の追加、「たどれ」という指示）は、Trace Without Tracking が効果は限定的と示しているので主条件にはせず、段階5の対照条件にとどめる。研究の主張は「設計で救う」に置く方が強い。

## 引用前に確認すべき未検証事項

本レポートの判断のいくつかは、本文を読んでいない文献や書誌が不確かな文献に依存している。**Stratiline** は本文未読で、安定性の定式化と場所階層の扱いはサーベイの記述だけに頼っている。切り口1の差分を確定するには、ScienceDirect で本文を読む必要がある。**"Line Anchoring of Line in Storyline Visualization"（OSF 6ak9p）** は、中身も出版状況も不明である。Archambault & Purchase GD 2012 は、題名と要旨しか確認していない。Story Ribbons の interaction motifs に修正機能が含まれないことは HTML 版の記述にもとづく判断で、最終版との照合はしていない。Story Curves の10本の時系列順データが公開されているかも未確認である（実装は npm パッケージ "storycurve" として公開されている）。TraversalBench と Trace Without Tracking の abs ページには、モデル別の正答率と人間ベースラインがなかった。CHAPTERBREAK の著者・掲載先、arXiv 2503.15124（ASR信頼度の否定的な結果）の本文、iStoryline と PlotThread における安定性の定量評価の有無も、確認が残っている。Raiyan ほか 2026、TraversalBench、LegendBench、Valentim ほかは、いずれも査読前の arXiv 版として扱うべきである。逆に、検索結果のスニペットでしか見ていない資料（Text2Storyline の本文、CREFT、Conan の著者、TopoAgent、Charts-of-Thought、Flourish・Flint のブログなど）は、本レポートの根拠に使っていない。

## Conclusion

三つの切り口を並べると、共通の弱点が見える。Storyline可視化の研究は、人にとっての「読みやすさ」を交差・wiggle の最小化で代用してきたが、その代用自体が実証されていない。さらに、データが変わる場面（修正、時間軸の切替）と、読み手がAIである場面の両方を想定してこなかった。切り口3のベンチマークは、この代用を人とAIの両方で初めて実測する装置になる。そこで得た「両方に効く設計要素」を、切り口1の修正ループ（アンカーで配置を保つ）や切り口2の軸切替（線の順序を保つ）に適用して評価すれば、院テーマ「人とAIどちらにも優しいStoryline可視化設計原則」は、原則の導出と応用の二段で一貫した構成になる。

実行の順序は、切り口3を先に立てるのがよい。刺激の生成器、指標、人の実験の枠組みは切り口1・2の評価にもそのまま使え、学部論文のアンカー実装も統制変数として再利用できるからである。切り口2は NLP 側（シーン分割、フラッシュバック検出）が律速なので、脚本を対象にした半自動化に限定しない限り、修士の期間では可視化側の貢献が薄くなるリスクがある。Stratiline と "Line Anchoring" の二件は、どの切り口を選んでも学部論文の新規性の主張に直接かかわる。最初の一週間で原典を確かめるべきである。
