# 非線形の語り（フラッシュバック）と複数時間軸のストーリーライン可視化

調査日 2026-12-02。各項目は一次ソース（論文PDF、出版社/プロジェクトページ）で確認した。確認できなかった点は Gaps に回した。

## Q1. Story Curves (Kim et al., TVCG 2018) は何をしたか

### Takeaway
Story Curves は映画脚本のシーンを「x＝語りの順（narrative order）」「y＝物語内の時系列順（story order）」の2次元に置き、曲線の蛇行で非線形性を見せる手法。脚本のパースとメタデータ抽出は自動だが、**時系列順はユーザーが手作業で並べ替えている**（1本あたり30〜60分）。時系列の自動推定は future work とされている。ストーリーライン（キャラクター線の並び）上で軸を切り替える手法ではない。

### Cited Findings
- 書誌: Nam Wook Kim, Benjamin Bach, Hyejin Im, Sasha Schriber, Markus Gross, Hanspeter Pfister, "Visualizing Nonlinear Narratives with Story Curves", IEEE Transactions on Visualization and Computer Graphics (InfoVis 2017 発表、TVCG 2018 掲載), DOI 10.1109/TVCG.2017.2744118 — [Edinburgh Research Explorer PDF](https://www.pure.ed.ac.uk/ws/portalfiles/portal/45220909/2018_StoryCurve_InfoVis.pdf); [PubMed](https://pubmed.ncbi.nlm.nih.gov/28866524/); [Harvard VCG](https://vcg.seas.harvard.edu/publications/20180101-visualizing-nonlinear-narratives-with-story-curves)
- エンコード: シーンを点として、横軸に語りの順（左→右）、縦軸に物語の時系列順（上→下）で置く。キャラクターは色つき曲線（線の太さ＝そのシーンのキャラクター数）、場所は曲線を囲むバンド、時間帯（昼/夜など）は灰色の背景帯で表す。語りの順が時系列からどれだけずれているかを「nonlinearity index」として計算する — [PDF](https://www.pure.ed.ac.uk/ws/portalfiles/portal/45220909/2018_StoryCurve_InfoVis.pdf)
- 対話のセンチメント（negative/neutral/positive）、キャラクターの性別などで色を切り替えられる — [PDF](https://www.pure.ed.ac.uk/ws/portalfiles/portal/45220909/2018_StoryCurve_InfoVis.pdf)
- データ: 非線形映画10本（Memento, Pulp Fiction, Eternal Sunshine of the Spotless Mind, The Usual Suspects, Reservoir Dogs, Annie Hall, 500 Days of Summer, 12 Monkeys, Fight Club, Prestige）の脚本を公開データベースから取得した — [PDF](https://www.pure.ed.ac.uk/ws/portalfiles/portal/45220909/2018_StoryCurve_InfoVis.pdf)
- 自動化される部分: Story Explorer は脚本を自動パースしてシーンとキャラクターを抽出し、シーン見出しから場所・時間帯・INT/EXT を取り出す。対話の感情は映画レビューで学習した Naive Bayes で推定する。パースの誤りは手動の tagging interface で直す — [PDF](https://www.pure.ed.ac.uk/ws/portalfiles/portal/45220909/2018_StoryCurve_InfoVis.pdf)
- 時系列順は手作業: "The original script does [not] contain the story order"（原文は "does contain" と誤植に見えるが、文脈上は「含まない」の意）。ユーザーがスクリプト画面でシーンをドラッグ＆ドロップして並べ替える。"it took us 30 to 60 minutes on average to complete the rearrangement for each of the 10 selected movies" — [PDF](https://www.pure.ed.ac.uk/ws/portalfiles/portal/45220909/2018_StoryCurve_InfoVis.pdf)
- 軸の反転: "flipping axes to read the script in story order" の操作がある（Memento を story order で読む Fig.4 "reverted axes"）。論文中に animated transition の記述はない（全文を "animat" で検索してヒットなし） — [PDF](https://www.pure.ed.ac.uk/ws/portalfiles/portal/45220909/2018_StoryCurve_InfoVis.pdf)
- 理論的基盤は Genette の順序（analepsis/prolepsis）。duration と frequency は未対応で、「物語時間の実際の隔たり（数十年前のフラッシュバックなど）は表せない」「story time に対数スケールを使う案」が今後の課題として挙げられている — [PDF](https://www.pure.ed.ac.uk/ws/portalfiles/portal/45220909/2018_StoryCurve_InfoVis.pdf)
- Future work: "we plan to automatically assist the ordering of events in Story Explorer ... an ideal solution would be a mixed initiative system"。小説・戯曲・詩などへの一般化も可能だとしている — [PDF](https://www.pure.ed.ac.uk/ws/portalfiles/portal/45220909/2018_StoryCurve_InfoVis.pdf)
- 先行例として、Sharma & Rajamanickam の『500 Days of Summer』インフォグラフィック（水平タイムライン上で時間の跳躍を弧で表す。データは手作業）と、NYT の Carter et al.（予告編のシーン順と本編順の比較）が挙げられている — [PDF](https://www.pure.ed.ac.uk/ws/portalfiles/portal/45220909/2018_StoryCurve_InfoVis.pdf)
- 実装が npm パッケージ "storycurve" として公開されている。「同じ要素集合の2つの順序を比較するデータ」全般に使える — [npm](https://npmjs.org/package/storycurve)

### Inferences
- 対象テーマとの差分:
  1. **順序の推定**: Story Curves は時系列順を人手で付けている。テキストから語りの順と物語時間の両方を自動推定する点は新しい（著者自身が future work に挙げている）。
  2. **表現**: Story Curves は「語りの順 × 時系列順」の散布/曲線図で、キャラクターの並び（ストーリーライン型レイアウト）は持たない。キャラクターの共起は曲線の色分けで示すだけ。対象テーマは、ストーリーラインの x 軸を2つの順序の間で切り替え、線の並び（縦の順序）を保つ。
  3. **遷移**: Story Curves の軸反転について、アニメーションや layout consistency の記述はない。
  4. **フラッシュバックの表し方**: Story Curves は曲線が上に跳ねることでフラッシュバックを示す。対象テーマは、片方の順序で描いた上にもう片方の順序をたどる弧（後ろ向きの弧＝フラッシュバック）を重ねる。この弧の考え方は Sharma & Rajamanickam のインフォグラフィック（手作業、静的）に近い。
  5. **時間の量**: Story Curves は順序だけを扱う。物語内の時刻（いつ起きたか）を推定すれば、Story Curves が課題として残した duration 表現にも踏み込める。

### Gaps
- storycurves.github.io は 404 で、プロジェクトページは確認できなかった。
- 論文中の該当文 "The original script does contain the story order" は原文のまま。誤植かどうかは確認できなかった。

## Q2. ほかの非線形の語り／物語の時間順序の可視化（DH を含む）

### Takeaway
DH 分野には Genette の順序（後説法・先説法）を人手アノテーションで可視化した例（Narrelations）や、fabula/sjužet のアニメーション切替（Wandering Rocks）がある。いずれも手作業のデータで、ストーリーライン型でもない。Timelines Revisited は「時系列スケール ⇄ 順序スケール」の animated transition を設計空間として示しているが、物語の語りの順と物語時間の対応は扱っていない。

### Cited Findings
- **Narrelations**: Hannah Schwan, Janina Jacke, Rabea Kleymann, Jan-Erik Stange, Marian Dörk, "Narrelations — Visualizing Narrative Levels and their Correlations with Temporal Phenomena", Digital Humanities Quarterly 13(3), 2019 — [DHQ](https://dhq.digitalhumanities.org/vol/13/3/000414/000414.html); [UCLab](https://uclab.fh-potsdam.de/publications/narrelations-visualizing-narrative-levels-and)
  - 円形の可視化。円周（時計回り）が語りの水準ごとの線で、内側に時間現象を描く。順序は内側の円周上に灰色の矩形で示し、外向きは先説法（prolepsis）、内向きは後説法（analepsis）を表す。矩形の長さはテキスト区間の長さに比例する — [DHQ](https://dhq.digitalhumanities.org/vol/13/3/000414/000414.html)
  - データ: 19世紀ドイツ語短編8作（Tieck『Der Pokal』など）。heureCLÉA プロジェクトで CATMA を使い、2人以上の注釈者が手作業でアノテーションした。自動アノテーションも検討されたが、使ったのは人手のデータ — [DHQ](https://dhq.digitalhumanities.org/vol/13/3/000414/000414.html)
- **Mapping Fabula and Sjužet in "Wandering Rocks"** (Moacir P. de Sá Pereira, Columbia xpmethod): Joyce『ユリシーズ』第10挿話の出来事を地図上に置き、アニメーションを fabula（時系列順）でも sjužet（語りの順）でも再生できる。データは公開されている。査読論文ではなくプロジェクトページで、公開日は不明 — [xpmethod](https://xpmethod.columbia.edu/lit-mod-viz/2017-01-07-mapping-fabula-and-sjuzet.html)
- **Timelines Revisited**: Matthew Brehmer, Bongshin Lee, Benjamin Bach, Nathalie Henry Riche, Tamara Munzner, "Timelines Revisited: A Design Space and Considerations for Expressive Storytelling", IEEE TVCG 23(9):2151–2164, 2017, DOI 10.1109/TVCG.2016.2614803 — [project](https://timelinesrevisited.github.io/); [catalog](https://katalog.dhi-paris.fr/vufind/Record/NLM268250510/Details)
  - 263個のタイムラインを調べ、representation・scale・layout の3次元で設計空間を作った。プロトタイプで7つの物語を作成し、Timeline Storyteller として公開した — [search summary of catalog/MSR](https://www.microsoft.com/en-us/research/wp-json/wp/v2/msr-research-item/305816); [project](https://timelinesrevisited.github.io/)
  - "smooth animated transitions between narrative points" を掲げ、"a scale transition from chronological to sequential"（Fig.6）や radial→linear の representation transition を示す — [project](https://timelinesrevisited.github.io/)
- **Yeager, "Visualizing the Temporal Space of Narratives"**（DH 会議アブストラクト）: fabula と syuzhet をプロットする "time maps"。Elisa Pezzotta がタイムトラベル SF 映画で同様のグラフを作ったと言及している — 検索スニペットのみ確認、[DH abstracts](https://dh-abstracts.library.virginia.edu/works/10147) は 403 で本文未確認。**未検証扱い**。

### Inferences
- Timelines Revisited の「chronological ⇄ sequential スケールの animated transition」は、対象テーマの「x 軸切替＋アニメーション遷移」に最も近い先行設計概念。ただし扱うのは単一の事象列のスケール変換で、「語りの順 ⇄ 物語時間」という2つの順序の対応や、キャラクター線の並びの保持は扱っていない。
- Wandering Rocks は「fabula と sjužet の切替をアニメーションで見せる」発想そのものの先例。ただし地図ベースで、手作業のデータを使い、ストーリーラインではない。
- Narrelations は後説法と先説法を明示的に符号化した貴重な DH 例。ただし人手アノテーションで、円形の水準図であり、キャラクターのストーリーラインではない。

### Gaps
- Timelines Revisited の scale 選択肢の全リスト（relative, logarithmic, sequential+interim duration など）は、プロジェクトページでは chronological と sequential しか確認できなかった。PDF（aviz.fr）は証明書エラーで取得できなかった。
- Yeager のアブストラクトは本文を確認できず、年・会議回は不明。

## Q3. 複数の時間軸・時間軸の切替・時間の並べ替えを扱うストーリーライン可視化

### Takeaway
ストーリーラインで非線形の時間を扱った研究は少ない。Yarn 系（Padia, Bandara, Healey）はフラッシュバック、フラッシュフォワード、複数タイムラインを扱うが、物語はプランニングで生成し、表現はノードリンク型。2026年の storyline survey（EuroVis STAR）は、時間ジャンプやタイムトラベルを未解決課題（"Temporal Oddities"）として明記している。語りの順と物語時間を切り替えて線の並びを保つストーリーラインは、確認した範囲では見つからなかった。

### Cited Findings
- **Survey**: S. Di Bartolomeo, A. Dobler, V. Filipov, M. Nöllenburg, H. Ehlers, "The Story(line) So Far: A Survey on Storyline Visualization", Computer Graphics Forum 45(3), EuroVis 2026 STAR, DOI 10.1111/cgf.70499 — [TU Wien PDF](https://www.cg.tuwien.ac.at/research/publications/2026/di_bartolomeo-2026-tss/di_bartolomeo-2026-tss-paper.pdf)
  - "Most storyline visualizations adopt a discrete (timesliced) temporal model"。例外は Dobler et al. の time-interval storylines（区間内の同時事象）だけで、"the temporal models used across the surveyed literature remain consistent" — [PDF](https://www.cg.tuwien.ac.at/research/publications/2026/di_bartolomeo-2026-tss/di_bartolomeo-2026-tss-paper.pdf)
  - §5.2 "Temporal Oddities": "One open challenge is how to represent stories that have time jumps or time travel"。xkcd の Primer、GD 2025 Creative Contest のテーマ（Dark の33年ジャンプ）、Tenet、Inception/Interstellar を例に挙げ、"Addressing these cases explicitly would require moving beyond a single linear timeline" と述べる — [PDF](https://www.cg.tuwien.ac.at/research/publications/2026/di_bartolomeo-2026-tss/di_bartolomeo-2026-tss-paper.pdf)
  - 本文に "flashback"、"story curve"、"nonlinear" は出てこなかった（テキスト抽出後の全文検索）— [PDF](https://www.cg.tuwien.ac.at/research/publications/2026/di_bartolomeo-2026-tss/di_bartolomeo-2026-tss-paper.pdf)
- **Yarn**: K. Padia, K. H. Bandara, C. G. Healey, "Yarn: Generating storyline visualizations using HTN planning", Proc. Graphics Interface 2018, pp. 26–33 — survey の参考文献 [PBH18] で確認 [PDF](https://www.cg.tuwien.ac.at/research/publications/2026/di_bartolomeo-2026-tss/di_bartolomeo-2026-tss-paper.pdf)
- **Yarn 拡張**: K. Padia, K. Bandara, C. G. Healey, "A system for generating storyline visualizations using hierarchical task network planning", Computers & Graphics 78:64–75, 2019。フラッシュバック、フラッシュフォワード、視点が非線形の語り、複数タイムラインとその比較を扱う。例として『Arrival』のフラッシュフォワードを空ノードと破線ボックスで示す。表現は因果・時間関係のノードリンクグラフ — [NCSU](https://healey.csc.ncsu.edu/publications/15753)
- **Story Ribbons**: Catherine Yeh, Tara Menon, Robin Singh Arya, Helen He, Moira Weigel, Fernanda Viégas, Martin Wattenberg, "Story Ribbons: Reimagining Storyline Visualizations with Large Language Models", arXiv:2508.06772 (2025) — [arXiv](https://arxiv.org/html/2508.06772v1)
  - LLM で小説から章・シーン（場所の変化で分割）・キャラクター・場所・感情などを抽出してストーリーラインを作る。人手が要るのは章境界だけ。x 軸はテキストの順（章/シーン）。時系列（fabula）の推定や順序切替はない。非線形の語りは参加者の要望・今後の用途として触れられるだけ — [arXiv](https://arxiv.org/html/2508.06772v1)
- **Richard Brath ブログ "Story(line) Visualizations"** (2023-10-04、査読なし): xkcd 由来のストーリーラインは x 軸がどの時間かを曖昧にしていると指摘し、world-time と narrative sequence を区別すべきだと論じる。フラッシュバックや Tenet の描き方をスケッチで提案している — [blog](https://richardbrath.wordpress.com/2023/10/04/storyline-visualizations/)

### Inferences
- 対象テーマとの差分: (a) Yarn は非線形を扱うが、入力はプランナーが生成した物語で、テキストからの推定ではない。表現もストーリーラインの線形レイアウトではない。(b) Story Ribbons はテキスト（LLM）から自動でストーリーラインを作る最新例だが、語りの順の1軸だけ。(c) survey は時間の非線形性を open challenge としている。したがって「テキストから2つの順序を推定 → ストーリーライン上で軸を切替（並びを保つ）＋逆順の弧を重ねる」は、survey が挙げた空白に直接当たる。
- Brath の world-time / narrative-sequence 二軸論は、対象テーマの問題設定（x 軸がどの時間か）を裏づける非学術ソースとして引用できる。

### Gaps
- Story Ribbons の正式な採録先（IEEE VIS 2025 / TVCG か）は arXiv v1 では確認できなかった（ResearchGate に掲載ありとの検索結果のみ）。
- Yarn GI 2018 の本文（"reality" と "diegetic" タイムラインの区別）は、検索スニペットでしか見ていない。
- 「ストーリーラインの x 軸を2つの時間の間で animated transition し、縦の並びを保つ」研究は、今回の検索範囲（約15回のツール呼び出し）では見つからなかった。網羅的に否定できたわけではない。
- StoryPrint (Watson et al., IUI 2019) は Brath のブログでの言及のみで、未検証。
- テキストから時間順序を推定する NLP 研究（temporal ordering / fabula reconstruction）は、この調査の範囲外として扱っていない。
