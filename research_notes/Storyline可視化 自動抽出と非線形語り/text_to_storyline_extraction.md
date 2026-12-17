# テキストからのストーリーラインデータ自動抽出とストーリーライン可視化（先行研究調査）

対象テーマ（差分計算の基準）：テキスト → 登場人物・場所・時間・セッションの自動抽出 → 人が抽出誤りを修正 → 修正の前後でレイアウトの配置一貫性（メンタルマップ）を保ち、修正しやすくする。前提として、卒業研究では StoryFlow ベースで、場所の空間粒度（地方 / 都道府県 / 市）を切り替えても線の並びを一貫させるレイアウトを作った。

確認の基準：各論文は、arXiv、ACL Anthology、CVF、DOI、著者 PDF のいずれかの一次ページで存在を確認した。確認が不十分なものは本文中に注記した。

---

## Q1. 生テキスト（小説・脚本・ニュース・史料）からストーリーライン可視化を自動生成した研究はあるか

### Takeaway
ある。ただし少ない。テキストから自動抽出してストーリーライン型の図を作る研究は、次の4系統に限られる。
- 映像＋脚本：StoryGraphs（2014）
- 脚本パーサ：Story Curves（2017/18）
- LLM 抽出：Story Ribbons（2025）
- LLM 補助と人手アノテーション：StoryExplorer（2024）

この中に、「抽出誤りを人が修正するたびに、レイアウトの安定性（メンタルマップ）を保つ」ことを主題にした研究は見つからなかった。

### Cited Findings
- **Tapaswi, Bäuml, Stiefelhagen. "StoryGraphs: Visualizing Character Interactions as a Timeline." CVPR 2014, pp. 827–834, DOI 10.1109/CVPR.2014.111.**
  - 何をしたか：TV エピソードのストーリーを、登場人物の相互作用チャートとして要約した。xkcd のチャートに着想を得ている。シーンごとに登場人物の共起を計算し、それを時系列に並べる。
  - 抽出の方法：シーン検出は映像を過分割する手法で行う。脚本と映像を照合（アラインメント）し、人物発見・話者ダイアライゼーションと組み合わせる。
  - レイアウト：線の配置を、見た目の美しさと機能性のトレードオフを扱う最適化問題として定式化した。
  - 評価：3作品（The Big Bang Theory、Buffy、Game of Thrones）の計22話で評価した。
  - 出典：[CVF Open Access](https://openaccess.thecvf.com/content_cvpr_2014/html/Tapaswi_StoryGraphs_Visualizing_Character_2014_CVPR_paper.html)、[project page](https://www.cs.toronto.edu/~makarand/projects-storygraphs.html)
  - 差分：入力は映像と脚本で、出力は自動抽出から直接作るチャートである。人が修正するループはない。修正の前後で配置を安定させる考え方もない。
- **Nam Wook Kim, Benjamin Bach, Hyejin Im, Sasha Schriber, Markus Gross, Hanspeter Pfister. "Visualizing Nonlinear Narratives with Story Curves." IEEE TVCG（IEEE VIS 2017 発表）。**
  - 何をしたか：Story Explorer というシステムを作った。映画脚本を自動でパースし、シーン、登場人物、台詞、感情、舞台設定（屋内 / 屋外など）を抽出する。そのうえで、語りの順序と時系列順序のずれを「story curve」として表示する。
  - パーサの仕組み：行の左マージンに k-means を適用し、シーン見出し、人物名、ト書き、台詞を分類する。
  - 人手による修正：書式が崩れた脚本もあるため、パーサの誤タグを人がドロップダウンで修正する「タグ付けインタフェース」を用意した。時系列順序も、10本の映画について人手で復元した。
  - 出典：[Harvard VCG PDF](https://vcg.seas.harvard.edu/publications/20180101-visualizing-nonlinear-narratives-with-story-curves/paper)（PDF 本文で確認）
  - 差分：本テーマの「自動抽出＋人手修正」に最も近い構成を持つ先行例である。ただし、修正は脚本の行タグと時系列順序が対象である。修正による可視化の変化を安定させる、という観点はない。図もストーリーライン（人物線の束）ではなく story curve である。
- **Catherine Yeh, Tara Menon, Robin Singh Arya, Helen He, Moira Weigel, Fernanda Viégas, Martin Wattenberg. "Story Ribbons: Reimagining Storyline Visualizations with Large Language Models." IEEE VIS 2025 採録（arXiv:2508.06772, 2025-08）。**
  - 抽出の手順：
    - 章（幕）分割だけは人手で行う。
    - 場所が変わるところを境界にしてシーンを区切る。
    - LLM がシーンごとに要約、場所、葛藤、重要度、感情を抽出する。人物（またはテーマ）ごとにも、感情と根拠の引用を抽出する。
  - 使用モデル：主に gpt-4o-mini。重複名の統合には claude-3-5-sonnet を使う。
  - 時間：明示的な時間抽出はなく、順序は章とシーンの順で決まる。
  - 抽出精度の評価（36作品）：
    - 人物：SparkNotes の人物の 94.3%、LitCharts の 83.3% を捕捉した。
    - イベント：約90% を捕捉し、時系列は 100% 正しかった。
    - 引用の正確さ：戯曲 0.97、非戯曲 0.85。
  - レイアウト：y 軸は既定で場所（初出順）。独自の SVG リボン（ベジエ曲線）で描き、StoryFlow には言及していない。
  - 修正 UI と安定性：抽出データを編集・修正する UI は記述されていない（フィルタ、ハイライト、LLM への質問のみ）。データ変化に対するレイアウト安定性も論じていない。
  - 出典：[arXiv abs](https://arxiv.org/abs/2508.06772)、[arXiv HTML](https://arxiv.org/html/2508.06772v1)
  - 差分：「LLM で自動抽出 → ストーリーライン」を精度評価込みで実装した最新の直接先行研究である。一方で、人手修正のループ、修正前後の配置一貫性、場所の粒度切替はいずれも扱っていない。本テーマが差別化できる余地はここにある。
- **Li Ye, Lei Wang, Shaolun Ruan, Yuwei Meng, Yigang Wang, Wei Chen, Zhiguang Zhou. "StoryExplorer: A Visualization Framework for Storyline Generation of Textual Narratives." arXiv:2411.05435（2024-11）。arXiv ページ上で採録先は確認できなかった。**
  - 抽出の方法：読者が本文にストロークで下線を引き、N-Dollar recognizer がそれを認識してエンティティ（人物・場所など）として取り込む。暗黙のエンティティは GPT-3.5（Chain-of-Thought）が候補として提示する。
  - 構成：エンティティをまとめて「fragment」（セッションに相当）を作り、StoryFlow（Liu et al. 2013）でストーリーラインを描画する。
  - 誤りの修正：誤抽出は Modify / Delete で直し、漏れは下線で追加する。修正は同じ内容の全出現箇所に伝播する。
  - 評価：抽出精度そのものは報告していない。最終的なストーリーラインの正解との類似度（90% / 85%）、ケーススタディ2件、16人へのインタビューを報告している。
  - 出典：[arXiv HTML](https://arxiv.org/html/2411.05435v1)
  - 差分：StoryFlow を使い、人手修正も可能という点で、本テーマに最も近い。ただし主眼は「人が主導して作る（authoring）」ことにある。修正のたびに起きるレイアウト変化を抑える（メンタルマップの保持）ことは主題ではない。場所の階層粒度も扱っていない。
- **Francisco Gonçalves, Ricardo Campos, Alípio Jorge. "Text2Storyline: Generating Enriched Storylines from Text." ECIR 2023, LNCS 13982, pp. 248–254, DOI 10.1007/978-3-031-28241-6_22.**
  - 何をしたか：StoryExplorer の関連研究節は、「明示的な時間情報の抽出による自動ストーリーライン生成」と説明している。
  - 出典：[CRIS record](https://cris.ci2.ipt.pt/scientific_productions/1964)、[researchr](https://researchr.org/publication/GoncalvesCJ23/references)、記述の出典は [StoryExplorer](https://arxiv.org/html/2411.05435v1)
  - 注意：本文と要旨は未確認である。ここでの「storyline」は、xkcd 型の人物線図ではなく、時系列のイベント列（タイムライン）である可能性が高い（推測）。
- **Johanna Fulda, Matthew Brehmer, Tamara Munzner. "TimeLineCurator: Interactive Authoring of Visual Timelines from Unstructured Text." IEEE TVCG 2016（VAST 2015 発表）。**
  - 何をしたか：非構造テキスト中の時間表現からイベントを自動抽出してタイムラインに並べ、人が編集・統合・書き出しをして仕上げる。
  - 抽出の位置づけ：自動抽出は不完全であることを前提にしており、人がキュレーションするための足場として扱う。
  - 評価：自動抽出の誤りを手動キュレーションと比較した。
  - 出典：[UBC project page](https://www.cs.ubc.ca/group/infovis/software/TimeLineCurator/)、[VAST 2015 PDF](https://www.cs.ubc.ca/group/infovis/software/TimeLineCurator/tlc-vast-2015.pdf)
  - 差分：「自動抽出＋人手修正」の思想は本テーマと同じである。対象は時間イベントのタイムラインで、人物・場所の共起（セッション）やストーリーラインのレイアウト安定性は扱っていない。

### Inferences
- テキストからストーリーラインを作る研究は、2025年の Story Ribbons で精度評価まで含めて一度到達している。ただし誤り修正のワークフローがない。
- StoryExplorer と Story Curves は修正 UI を持つが、修正後の可視化の安定性は論じていない。
- 「修正ループ × メンタルマップ保持 × 場所の粒度階層」という組み合わせは、少なくとも今回確認した範囲では未着手と考えられる。
- 以上から、本テーマは次の主張を立てやすい。
  - LLM 抽出は不完全である（Story Ribbons も人物の捕捉は 83〜94% にとどまる）。
  - したがって人手修正は不可欠である。
  - 修正のたびにレイアウトが大きく変わると、確認作業の負担が増える。

### Gaps
- Tanahashi & Ma (2012) や StoryFlow (Liu et al. 2013) が使ったデータセットの作り方は、今回一次ソースで確認していない。xkcd のチャートや映画を手作業でデータ化したと記憶しているが、未検証である。
- Text2Storyline の本文は未確認である。
- Story Ribbons が TVCG に掲載されたか（巻・号）は未確認である。

---

## Q2. 文学作品からの人物・社会ネットワーク抽出の主要な NLP 研究

### Takeaway
古典的な流れは次のとおりである。いずれもネットワーク（グラフ）が出力で、時間軸上の「セッション」やストーリーライン可視化までは出力しない点が、本テーマとの共通の差分である。
1. 対話に基づく社会ネットワーク：Elson et al. 2010
2. 脚本のパース：Agarwal et al. 2014
3. 動的な関係のモデル化：Iyyer et al. 2016、Bost et al. 2016/2018
4. 長文用のパイプライン・データ基盤：BookNLP / LitBank
5. 体系的なまとめ：Labatut & Bost のサーベイ

### Cited Findings
- **David Elson, Nicholas Dames, Kathleen McKeown. "Extracting Social Networks from Literary Fiction." ACL 2010, pp. 138–147（P10-1015）。**
  - 手法：19世紀英国小説を対象に、人物名のチャンキング、引用発話の話者推定、会話検出を行い、対話に基づいて社会ネットワークを構築した。
  - 分析：ネットワークの特徴量と、舞台設定などのメタデータとの相関を調べた。その結果、文学研究者の通説2つが当てはまらないことを示した。
  - 出典：[ACL Anthology](https://aclanthology.org/P10-1015/)、[Columbia Academic Commons](https://academiccommons.columbia.edu/doi/10.7916/D8M90J1S)
  - 差分：出力は作品全体で1つの静的なネットワークである。時間・場所・セッションの構造は持たない。
- **Apoorv Agarwal, Sriramkumar Balasubramanian, Jiehan Zheng, Sarthak Dash. "Parsing Screenplays for Extracting Social Networks from Movies." 3rd Workshop on Computational Linguistics for Literature (CLfL) 2014, pp. 50–58, DOI 10.3115/v1/W14-0907.**
  - 手法：脚本パースをタスクとして定式化し、合成した学習データで SVM を学習した。先行研究（Weng et al.、Gil et al.）は主に正規表現ベースで、厳密な評価をしていなかった点を改善した。
  - 出典：[ACL Anthology](https://aclanthology.org/W14-0907)
  - 差分：シーン単位の人物抽出は、ストーリーラインのセッションの材料になる。ただし可視化はしていない。
- **Mohit Iyyer, Anupam Guha, Snigdha Chaturvedi, Jordan Boyd-Graber, Hal Daumé III. "Feuding Families and Former Friends: Unsupervised Learning for Dynamic Fictional Relationships." NAACL 2016, pp. 1534–1544（N16-1180）。Best paper。**
  - 手法：辞書学習を組み込んだ教師なしニューラルネット（RMN）で、人物関係の時間変化をモデル化した。
  - 出典：[ACL Anthology](https://aclanthology.org/N16-1180/)
  - 差分：関係の「種類」が時間とともにどう変わるかを扱う。共起セッションやレイアウトは扱わない。
- **Xavier Bost ほか. "Narrative Smoothing: Dynamic Conversational Network for the Analysis of TV Series Plots." DyNo workshop @ ASONAM 2016（arXiv:1602.07811）。拡張版 "Extraction and Analysis of Dynamic Conversational Networks from TV Series"（arXiv:1805.06782, 2018）。**
  - 手法：Breaking Bad、Game of Thrones、House of Cards の計96話を対象に、動的な会話ネットワークを抽出した。
  - 出典：[arXiv 1602.07811](https://arxiv.org/abs/1602.07811v3)、[arXiv 1805.06782](https://www.arxiv.org/abs/1805.06782)
  - 差分：時間変化するネットワークを扱う点は近い。出力はネットワーク分析で、ストーリーライン図ではない。
- **Vincent Labatut, Xavier Bost. "Extraction and Analysis of Fictional Character Networks: A Survey." ACM Computing Surveys, 2019, DOI 10.1145/3344548（arXiv:1907.02704）。**
  - 内容：抽出パイプラインを3段階（人物の同定 → 相互作用の検出 → グラフの構築）に整理し、応用（要約、分類、役割推定、推薦）を概観した。
  - 出典：[arXiv](https://arxiv.org/abs/1907.02704v5)、[DOI](https://www.doi.org/10.1145/3344548)
  - 位置づけ：関連研究節の基準文献として使える。
- **BookNLP / LitBank（David Bamman ら）。**
  - LitBank：英語フィクション100作品（1719〜1922年）、210,532 トークン。エンティティを6種類（PER / FAC / LOC / GPE / ORG / VEH）付与している。
  - 共参照の拡張（Bamman, Lewke, Mansoor, LREC 2020）：29,103 のメンションに共参照を付与した。
  - BookNLP：書籍規模の長文を処理できる NLP パイプラインである。共参照層は LitBank と PreCo で学習している。
  - 出典：[arXiv 1912.01140](https://arxiv.org/pdf/1912.01140v2.pdf)、[BookNLP GitHub](https://www.github.com/booknlp/booknlp)
  - 本テーマへの利用：人物（PER）と場所（LOC / GPE / FAC）を同時に抽出できるので、LLM 抽出の比較用ベースラインになる。
  - 注意：LitBank の元論文（NAACL 2019）は直接確認していない。数値は二次ソースによる。

### Inferences
- 本テーマが必要とするのは「時間区間 × 場所 × 人物集合」（セッション）である。古典的な NLP のネットワーク抽出は、このうち時間と場所の次元を落としている。
- 場所の抽出には、LitBank の LOC / GPE / FAC 区分が使える。場所の粒度階層（region / prefecture / city）への正規化を扱った文学 NLP 研究は、今回見つからなかった。

### Gaps
- 日本語小説を対象にした人物ネットワーク抽出研究は、今回調べていない。
- Weng et al.（RoleNet）と Gil et al. は Agarwal らの論文内で言及されているだけで、原典を確認していない。

---

## Q3. LLM ベースの物語構造・人物・関係抽出（2023–2026）

### Takeaway
2024〜2025 年に、LLM による文学の社会ネットワーク抽出が大規模化した（A City of Millions、CREFT、Conan ベンチマーク）。一方で「複雑な関係では LLM はまだ不十分」という報告もある。可視化側では、Story Ribbons、StoryExplorer、Portrayal、Visual Story-Writing が LLM または NLP 抽出を UI に組み込んでいる。

### Cited Findings
- **Sil Hamilton, Rebecca M. M. Hicke, David Mimno, Matthew Wilkens. "A City of Millions: Mapping Literary Social Networks At Scale." arXiv:2502.19590（2025-02、v2 2025-03）。**
  - 手法：従来は手作業だったアノテーション作業を LLM のプロンプトと構造化出力に置き換えた。
  - 規模：約3万テキスト（1800〜1999年、58言語）から 70,509 個の社会ネットワークを抽出した。人物は 2,510,021 人、関係は 2,805,482 組で、親密度と関係種別を付与している。
  - 出典：[arXiv](https://arxiv.org/abs/2502.19590)
  - 差分：規模は大きいが、出力は静的なネットワークで、可視化の修正ループもない。
- **"Large Language Models Fall Short: Understanding Complex Relationships in Detective Narratives." Findings of ACL 2024, pp. 7618–7638。**
  - 内容：推理小説の複雑な人物関係グラフを扱うベンチマーク Conan を提案した。
  - 出典：[ACL Anthology PDF](https://aclanthology.org/2024.findings-acl.454.pdf)
  - 注意：著者名は今回確認していない。
  - 本テーマへの利用：LLM 抽出が完全ではない根拠として引用できる。
- **CREFT: Sequential Multi-Agent LLM for Character Relation Extraction（arXiv:2505.24553）。** 検索結果のタイトルと arXiv 番号のみ確認した。著者と採録先は未確認である。出典：[arXiv PDF](https://arxiv.org/pdf/2505.24553)
- **The Role of Natural Language Processing Tasks in Automatic Literary Character Network Construction（arXiv:2412.11560）。**
  - 内容：Renard パイプラインを拡張し、各 NLP タスクの誤差がネットワークにどう影響するかを分析した。LLM の few-shot 設定も調べている。
  - 出典：[arXiv PDF](https://arxiv.org/pdf/2412.11560)
  - 注意：著者は今回確認していない。
  - 本テーマへの利用：抽出誤差がどのように伝播するかを示す議論として有用である。
- **Md Naimul Hoque, Bhavya Ghai, Kari Kraus, Niklas Elmqvist. "Portrayal: Leveraging NLP and Visualization for Analyzing Fictional Characters." ACM DIS 2023, DOI 10.1145/3563657.3596000（arXiv:2308.04056）。**
  - 手法：共参照解析と感情分析で人物の性格づけの指標を抽出し、インタラクティブに可視化した。
  - 評価：作家と研究者12人による1週間の利用研究を行った。
  - 出典：[arXiv](https://arxiv.org/pdf/2308.04056)
  - 差分：人物の特徴を分析する道具で、ストーリーラインや修正ループは扱っていない。
- **"Visual Story-Writing: Writing by Manipulating Visual Representations of Stories"（arXiv:2410.07486, 2024。著者 PDF は damienmasson.com）。**
  - 内容：物語テキストからエンティティ、場所、行動をプロンプトで抽出して可視化し、その可視化を操作することで執筆を進める。
  - 報告：LLM に単純に抽出を頼むと、遅いうえに抽出が不完全になると述べている。
  - 出典：[arXiv PDF](https://arxiv.org/pdf/2410.07486)、[author PDF](https://damienmasson.com/pdfs/visualstorywriting.pdf)
  - 注意：採録先（UIST / CHI など）は未確認である。
- Story Ribbons と StoryExplorer は Q1 を参照。
- **House & Johnston (2023). "Clover Connections: Visualising character dynamics in novels for non-experts."** Story Ribbons の参考文献 [21] にあるのを確認しただけで、一次ページは確認していない。

### Inferences
- LLM による抽出の再現率は高くなった。しかし、関係の誤り、名前の重複、暗黙の登場は残る（Story Ribbons も重複名の統合に別の LLM を使っている）。
- そのため「人手修正を前提とした可視化」には実用上の必然性があり、研究の動機づけとして使える。

### Gaps
- EuroVis、PacificVis、CHI 2025〜2026 で、LLM 抽出とストーリーラインを組み合わせた他の論文があるかは、検索回数の制約で網羅できていない。

---

## Q4. 自動抽出とストーリーラインのレイアウトを組み合わせ、抽出精度も評価した研究

### Takeaway
今回確認できた範囲で、この3条件をすべて満たすのは **Story Ribbons (VIS 2025)** だけである。StoryGraphs (CVPR 2014) は映像側の評価が中心で、StoryExplorer は最終的なストーリーラインの類似度で評価している。いずれも「修正 → 再レイアウトの安定性」は評価していない。

### Cited Findings
- **Story Ribbons**：LLM による抽出とリボン型ストーリーラインを組み合わせ、人物・イベント・引用の精度を、学習ガイド（SparkNotes / LitCharts）との比較で評価した。人物の捕捉率は 94.3% / 83.3%、イベントは 90.4% / 90.1%。 — [arXiv HTML](https://arxiv.org/html/2508.06772v1)
- **StoryExplorer**：StoryFlow レイアウトと GPT 補助の抽出を組み合わせた。正解ストーリーラインとの類似度（90% / 85%）を報告している。抽出精度そのものは報告していない。 — [arXiv HTML](https://arxiv.org/html/2411.05435v1)
- **StoryGraphs**：共起に基づくチャートを自動生成し、3シリーズ22話で評価した。 — [CVF](https://openaccess.thecvf.com/content_cvpr_2014/html/Tapaswi_StoryGraphs_Visualizing_Character_2014_CVPR_paper.html)
- **Story Curves**：脚本の自動パースと、誤タグを直す修正 UI を持つ。抽出精度の定量評価は、今回読んだ範囲では見つからなかった。 — [Harvard VCG PDF](https://vcg.seas.harvard.edu/publications/20180101-visualizing-nonlinear-narratives-with-story-curves/paper)

### Inferences
- 本テーマの新規性として主張できる点は次の3つである。
  - (a) 抽出誤りの修正をワークフローの中心に置く。
  - (b) 修正前後のレイアウト差分（線の順序の変化、交差数の変化）を最小化する。卒業研究の粒度切替での一貫性手法を流用できる。
  - (c) 修正作業の効率（時間、見落とし）をユーザ実験で評価する。
- 比較対象（ベースライン）の候補は次の2つである。
  - 修正のたびに StoryFlow を一から再計算する方式（StoryExplorer 相当）
  - LLM 抽出結果をそのまま表示する方式（Story Ribbons 相当）

### Gaps
- iStoryline（Tang et al.）や PlotThread のような「ユーザ編集とレイアウト再最適化」の研究は、自動抽出を扱っていないため、本ノートの対象外とした。ただし、修正時のレイアウト安定性の議論では直接の関連研究になるので、別途確認を推奨する。
- 動的・段階的なストーリーラインのレイアウト安定性（例：StoryFlow のインタラクティブ更新）は、本ノートの対象外である。
