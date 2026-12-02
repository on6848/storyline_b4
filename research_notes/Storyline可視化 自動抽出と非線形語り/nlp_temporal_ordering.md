# 物語テキストからの物語内時間（story time）と語り順（narrative order）の推定：NLP研究の調査

（調査日 2026-12-02。各論文は出典ページ（ACL Anthology / arXiv / 著者PDF）で書誌を確認した。確認できなかったものには「未検証」と付けた）

## Q1. 古典的な時間関係抽出（TimeML / TempEval / MATRES / TDDiscourse / CaTeRS ほか）

### Takeaway
基礎になる資源と手法はそろっているが、ほぼすべてが**ニュース文書の文・事象ペア単位**である。CaTeRS は短い物語（ROCStories）、NarrativeTime は物語に向けた密な注釈である。どれも小説・脚本の**シーン単位**の時間順は扱っていない。

### Cited Findings
- **UzZaman et al. (2013) "SemEval-2013 Task 1: TempEval-3: Evaluating Time Expressions, Events, and Temporal Relations"**, *SEM/SemEval 2013。時間表現・事象・時間関係（TimeML）の抽出を評価した共有タスク。対象はニュース。物語のシーン順は扱わない — [ACL Anthology S13-2001](https://aclanthology.org/S13-2001/)
- **Kolomiyets, Bethard & Moens (2012) "Extracting Narrative Timelines as Temporal Dependency Structures"**, ACL 2012。物語中の事象を時間依存木として構造化した初期の研究。対象は短い児童向け物語の事象で、シーン単位ではない — [ACL Anthology P12-1010](https://aclanthology.org/P12-1010/)
- **Ning, Wu & Roth (2018) "A Multi-Axis Annotation Scheme for Event Temporal Relations"**, ACL 2018（MATRES）。従来の時間関係注釈は専門家間でも一致率が低い、という問題から出発した。事象をマルチ軸でモデル化し、終点ではなく**開始点**で関係を注釈することで一致率を上げた（パイロット研究）— [ACL Anthology P18-1122](https://aclanthology.org/P18-1122/)
  - MATRES のラベルは before / after / vague（+equal）に縮約されている — [Hasegawa et al. arXiv 2403.00990](https://arxiv.org/pdf/2403.00990)
  - 文書数は出典によって食い違う。あるサーベイ表は36文書、MATRES系の論文は275〜276ニュース文書と記している。数値は原典で再確認が必要 — [検索結果中のサーベイ (OpenReview)](https://openreview.net/pdf?id=jWBZdlU5Xl)
- **Naik, Breitfeller & Rosé (2019) "TDDiscourse: A Dataset for Discourse-Level Temporal Ordering of Events"**, SIGDIAL 2019, pp.239–249。TimeBank-Dense（英語ニュース）を拡張し、**1文より離れた事象ペア**の時間リンクを人手で注釈した。リンク数は約2倍になった。最先端の3モデルは、局所ペアより談話レベルの順序付けで性能が落ちた — [ACL Anthology W19-5929](https://aclanthology.org/W19-5929/)
- **Mostafazadeh, Grealish, Chambers, Allen & Vanderwende (2016) "CaTeRS: Causal and Temporal Relation Scheme for Semantic Annotation of Event Structures"**, Fourth Workshop on Events 2016 — [ACL Anthology W16-1007](https://aclanthology.org/W16-1007/)。ある比較表では 320文書・4関係タイプとされる — [Hasegawa et al.](https://arxiv.org/pdf/2403.00990)（原典の abstract はページ上で確認できず、規模の数値は二次情報）
- **Ning et al. (2020) "TORQUE: A Reading Comprehension Dataset of Temporal Ordering Questions"**, EMNLP 2020。ニュース断片3.2kに、時間関係を問う人手作成の質問21kを付けた — [ACL Anthology 2020.emnlp-main.88](https://aclanthology.org/2020.emnlp-main.88/)
- **Zhou et al. (2021) "Temporal Reasoning on Implicit Events from Distant Supervision"**, NAACL 2021（TRACIE）。暗黙の事象に関する時間推論 — [ACL Anthology 2021.naacl-main.107](https://aclanthology.org/2021.naacl-main.107/)
- **Rogers, Karpinska, Gupta, Lialin, Smelkov & Rumshisky (2024) "NarrativeTime: Dense Temporal Annotation on a Timeline"**, LREC-COLING 2024, pp.12053–12073。ペア単位ではなく**タイムライン上に事象を配置する**注釈方式で、すべての時間リンクを網羅することを狙う。TimeBankNT コーパス、ガイドライン、TimeML 変換ツール、ベースラインを公開した — [ACL Anthology 2024.lrec-main.1054](https://aclanthology.org/2024.lrec-main.1054)
  - 得られた時間リンクは 102,313 件で、TimeBank-Dense の 12,715 件を大きく上回る。不確定さには事象タイプ・タイムラインの分岐・事実性で対処する — [NSF PAR 全文](https://par.nsf.gov//servlets/purl/10594875)
  - 2019年の arXiv 版（旧題 "Dense High-Speed Temporal Annotation on a Timeline"）は、TimeBank-Dense に相当する**フィクション**コーパスに言及している — [arXiv 1908.11443](https://arxiv.org/pdf/1908.11443)

### Inferences
- 本テーマとの違い：これらの手法は「事象ペアの前後関係」を出力し、「シーンごとの物語内時刻」は出力しない。シーン順を得るには、シーン内の事象関係をシーンレベルに集約する処理と、大域的な整合（推移律）をとる処理が別に必要である。
- NarrativeTime の「タイムライン上の配置＋分岐」という発想は、物語内時間軸へのマッピングにいちばん近い。この注釈単位をシーンに上げれば、Storyline の時間軸に直接使える可能性がある。
- TDDiscourse の結果（文をまたぐと性能が落ちる）から考えると、長編小説のように**章をまたいで離れたシーン同士の順序**は、従来の抽出器にはかなり難しいと推定される。

### Gaps
- MATRES・TDDiscourse・CaTeRS の最新 SOTA の数値（F1）は今回の範囲で原典確認ができず、記載していない。
- TimeBank（Pustejovsky et al. 2003）の原典ページは確認していない（未検証）。

## Q2. 物語固有の時間順：fabula/syuzhet の再構成、フラッシュバック検出、シーン分割、物語時間の計測

### Takeaway
**語り順と時系列順の両方を持つ長編物語のコーパス**は、2026年になってようやく登場した（83作品、各12〜20イベント）。ただしこれは生成ベンチマークで、自動推定の精度はまだ報告されていない。シーン分割は依然として難しく（BERT の F1 約24%）、フラッシュバック検出を直接評価した研究は見つからなかった。

### Cited Findings
- **Raiyan, Tariquzzaman, Ishmam & Huang (2026) "Can LLMs Tell Stories Out of Order? A Corpus and Benchmark for Nonlinear Narrative Generation"**, arXiv 2610.21468（2026-10-15、査読中）。出版作品83件について、**同じイベントリストに時系列順（chronological）と語り順（telling order）の両方**を注釈した。物語グラフ（因果、登場人物の知識、提起され回収される問い）も付けている — [arXiv abs](https://arxiv.org/abs/2610.21468)
  - 内訳は非線形73件・ほぼ時系列順10件で、7種の語り形状に分類される。各作品のキーイベントは12〜20個 — [検索結果に出た arXiv 本文の抜粋](https://arxiv.org/html/2610.21468)
  - 結果：19モデルとも、時系列順のイベントを渡すと出版作より時系列寄りに語った。指定された非線形構造は約半数でしか人間の範囲に入らなかった。読者71人は、要求に応じて書かれた非線形版を81%（決着した判断のうち）で「追いにくい」と判断した。指定形状以外の6クラスのうち5クラスで、出力の29〜46%が analepsis（フラッシュバック）に寄った — [arXiv abs](https://arxiv.org/abs/2610.21468), [arXiv html](https://arxiv.org/html/2610.21468)
  - 本テーマとの違い：これは**生成**の評価で、テキストから時系列を**推定**する精度（Kendall τ など）は abs ページに報告がない。粒度もシーンではなくキーイベントである。それでも、評価用の正解（2つの順序）として最も近い資源である。
- **Zehe et al. (2021) "Detecting Scenes in Fiction: A new Segmentation Task"**, EACL 2021, pp.3167–3177。ドイツ語の大衆小説（dime novels）約55万トークンにシーン境界を注釈した（一致率 γ=0.7）。BERT ベースラインの F1 は **24%** にとどまり、タスクの難しさを示した — [ACL Anthology 2021.eacl-main.276](https://aclanthology.org/2021.eacl-main.276)
- **Heyns & van Zaanen (2024) "Annotating Mystery Novels: Guidelines and Adaptations"**, 6th Workshop on Narrative Understanding (WNU 2024), pp.55–66。既存のシーン・語りレベルの注釈ガイドライン（Gaizauskas & Alrashid 2019; Kearns 2020; Zehe et al. 2021 ほか）を比較・統合した。**anachronism（flashback / flash-forward）** などの定義を標準化し、ミステリー（whodunit）用のモジュール拡張とその注釈データを提示した — [ACL Anthology PDF](https://aclanthology.org/anthology-files/pdf/wnu/2024.wnu-1.9.pdf)
  - 検索要約によると、Kearns に倣い ANALEPSIS / PROLEPSIS のタグを使い、EMBEDDED / INTERRUPTIVE の性質を付ける — [同上](https://aclanthology.org/anthology-files/pdf/wnu/2024.wnu-1.9.pdf)（今回読めたのは冒頭2ページのみ。タグの細部は要確認）
- **Han, Chen, Tian & Peng (2022) "Go Back in Time: Generating Flashbacks in Stories with Event Temporal Prompts"**, NAACL 2022, pp.1450–1470。事象とその前後関係（before / after / vague）を「時間プロンプト」として storyline に埋め込み、Plan-and-Write と強化学習で**フラッシュバックを含む物語を生成**する。事前学習や物語データには「単調な時系列順」へのバイアスがあることを指摘した。ROCStories と WritingPrompts で評価 — [ACL Anthology 2022.naacl-main.104](https://aclanthology.org/2022.naacl-main.104), [arXiv 2205.01898](https://arxiv.org/abs/2205.01898)
  - 本テーマとの違い：検出ではなく生成。ただし「談話順 ≠ 時系列順」をペア関係で表す枠組みはそのまま検出側にも転用できる。
- **CHAPTERBREAK（Sun et al., 2022）**：章の切れ目300件を人手で分析したところ、analepsis は**2%** のみだった。視点・場所・時間の移動が頻繁で、長い入力を大域的に理解する必要があると述べている — [arXiv 2204.10878](https://arxiv.org/pdf/2204.10878)（著者全員とvenueは未確認）
- **物語時間（narrated time / duration）の計測**
  - Underwood (2018) "Why Literary Time is Measured in Minutes"（ELH）：約250語の区間ごとに経過した物語内時間を人手で注釈した — 二次引用：[Piper, So & Bamman (2021) "Narrative Theory for Computational Narrative Understanding", EMNLP 2021](https://aclanthology.org/2021.emnlp-main.26.pdf)（原典ページは未確認）
  - **Yauney, Underwood & Mimno "Computational Prediction of Elapsed Narrative Time"**（会議名・年はPDFから確認できず）。ユニグラム線形回帰とランキング手法で経過時間を予測し、1700年代以降の小説53,000冊以上に適用した。物語内時間は20世紀中頃まで短くなり続ける傾向を再現した — [著者PDF](https://gyauney.github.io/papers/elapsed-narrative-time.pdf)
  - **Bamman, Chang, Lucy & Zhou (2024) "On Classification with Large Language Models in Cultural Analytics"**, CHR 2024。Underwood のデータ（train 589 / dev 588 / test 588、タイトル単位で分割）で経過秒数を回帰した。Spearman ρ は、fine-tune した RoBERTa **0.782**、Llama 3 8B（fine-tune）0.772 に対し、プロンプト（10-shot）の GPT-4o **0.485**、Mixtral 8x22B 0.447、Llama 3 70B 0.371 — [arXiv 2410.12029](https://arxiv.org/html/2410.12029v1)
  - "An Archaeology of Books Known to ChatGPT/GPT-4"（EMNLP 2023）にも、Underwood の枠組みで GPT-4 に narrative time を予測させる実験がある — [ACL Anthology 2023.emnlp-main.453](https://aclanthology.org/2023.emnlp-main.453.pdf)（数値は未確認）
- **未検証・要注意**
  - IEEE の "AI Powered Fabula and Syuzhet Modeling for Narrative Structure Analysis in Contemporary Cinema" は Fabula 抽出 94.8%・Syuzhet タグ付け 91.6% と自己申告しているが、評価設定を確認できなかった。引用は推奨しない — [IEEE Xplore](https://ieeexplore.ieee.org/document/11379595/)
  - Visser Solissa, van Cranenburgh ほかによる fabula/syuzhet 関連の論文がヒットしたが、題名とvenueは未確認 — [TU Darmstadt tuprints](https://tuprints.ulb.tu-darmstadt.de/server/api/core/bitstreams/ca0e5cf2-9185-4e38-b3ff-f541ee6ea499/content)

### Inferences
- 本テーマに必要な要素（シーン分割 → シーン時刻・語り順の推定 → フラッシュバック判定）のうち、**シーン分割は未解決**（F1 24%）である。脚本なら「INT./EXT.」の柱書きがシーン境界になるので、小説より格段に容易と考えられる。
- 「経過時間（duration）」の推定は、fine-tune すれば ρ≈0.78 まで届いている。一方、プロンプトだけの LLM は ρ≈0.49 にとどまる。シーン間の**絶対的な物語内時刻**を推定する研究は見つからなかった。
- フラッシュバックの出現頻度は低い（章の切れ目では2%）。正例が少ない不均衡な検出問題になるため、評価には非線形作品を意図的に集めたコーパス（Raiyan et al. 2026 の73作品など）が必要である。

### Gaps
- 小説・映画の**シーン単位**で語り順と時系列順の両方を注釈した公開データセットは見つからなかった。Raiyan et al. 2026 は作品ごとに12〜20イベントで、シーン全体を網羅していない。
- フラッシュバック／analepsis の**自動検出**を精度つきで評価した論文は見つからなかった。
- STSS 共有タスク（KONVENS 2021, Zehe et al.）の結果ページは今回確認していない（未検証）。
- 映画・脚本の非線形構造（Pulp Fiction 型）を対象にした NLP データセットは確認できなかった。

## Q3. LLM時代の時間推論ベンチマークと物語の順序付け（2022–2026）

### Takeaway
汎用の時間推論ベンチマーク（TRAM、TimeBench）や、物語を介した推論手法（Narrative-of-Thought）は成熟してきた。ただし対象は短い文脈やスクリプト的な事象集合で、**長編物語のシーン順を再構成する評価はない**。LLM はゼロ／少数ショットだと fine-tune モデルに劣り、時系列順に寄るバイアスがある。

### Cited Findings
- **Wang & Zhao (2024) "TRAM: Benchmarking Temporal Reasoning for Large Language Models"**, Findings of ACL 2024, pp.6389–6415。10データセット・38サブタスク・52.67万問で、順序・算術・頻度・継続時間などを扱う — [arXiv 2310.00835](https://arxiv.org/abs/2310.00835)
- **Chu et al. (2024) "TimeBench: A Comprehensive Evaluation of Temporal Reasoning Abilities in Large Language Models"**, ACL 2024 (long)。階層的な時間推論ベンチマークで、10タスク・16サブタスク — [ACL Anthology 2024.acl-long.66](https://aclanthology.org/2024.acl-long.66/), [arXiv 2311.17667](https://arxiv.org/pdf/2311.17667)
  - TRAM や TimeBench のような静的ベンチマークには、データ汚染のリスクがあると指摘されている — [arXiv 2607.04784](https://arxiv.org/pdf/2607.04784)
- **Zhang, Beauchamp & Wang (2024) "Narrative-of-Thought: Improving Temporal Reasoning of Large Language Models via Recounted Narratives"**, Findings of EMNLP 2024。目標と順不同の事象集合から時間グラフを生成するタスクで、事象をコード化し、時間に沿った物語を書かせてから並べ替える。GPT-3.5/4 にとっても難しく、10B 未満の小型モデルは約50%劣る。NoT は構造的類似度で最良となり、self-faithfulness は 72.8% — [ACL Anthology 2024.findings-emnlp.963](https://aclanthology.org/2024.findings-emnlp.963), [arXiv 2410.05558](https://arxiv.org/abs/2410.05558)
  - 本テーマとの違い：入力はスクリプト的な事象集合で、物語テキスト（談話順）から時系列を復元する設定ではない。ただし「語り直してから並べる」手順は、フラッシュバックを含むシーン列の並べ替えにも応用できる。
- Hasegawa et al. "Formulation Comparison for Timeline Construction using LLMs"（arXiv 2403.00990）。LLM によるタイムライン構築の定式化を比較した研究 — [arXiv](https://arxiv.org/abs/2403.00990)（venue と結果は未確認）
- LLM の時系列順バイアス：Raiyan et al. (2026) の19モデルはすべて、出版作より時系列寄りに語った — [arXiv 2610.21468](https://arxiv.org/abs/2610.21468)。Han et al. (2022) も、事前学習データに単調な時系列順のバイアスがあると指摘している — [ACL Anthology](https://aclanthology.org/2022.naacl-main.104)
- Bamman et al. (2024)：物語内経過時間の推定で、プロンプトの GPT-4o（ρ=0.485）は fine-tune した RoBERTa（ρ=0.782）に大きく劣る — [arXiv 2410.12029](https://arxiv.org/html/2410.12029v1)

### Inferences（実現可能性の評価）
- **語り順（narrative order）**：シーンが本や脚本に現れる順序なので、シーン分割さえできれば自明に得られる。脚本は柱書きがあるため容易、小説は難しい（自動分割の F1 24% ＝ 現状は人手補正が前提）。
- **物語内時間（story time）の相対順序**：LLM に「各シーンが前のシーンより前か後か」「明示的な時間表現（"three years earlier" など）」を問う方式は実装できる。精度は短い文脈の時間関係ベンチマークから類推するしかない。長編のシーン間順序を評価した報告はなく、**定量的な期待精度は不明**である。
- **絶対的な物語内時刻・経過時間**：経過時間は fine-tune で ρ≈0.78 だが、プロンプトのみの LLM は ρ≈0.49。日付が明示されない作品では、相対順序（半順序）＋粗い時間帯にとどまるのが現実的である。
- **フラッシュバック検出**：「語り順 i < j なのに時系列順で後ろのシーンより前に置かれる」という定義から、推定した2つの順序の不一致として導ける。ただし直接の評価研究がない。さらに LLM は時系列順に寄るバイアスがあるため、取りこぼし（偽陰性）が出やすいと推定される。
- **総合**：2026年時点で、「LLM で下書きを作り、人が確認・修正する」半自動パイプラインは十分に実現可能である。完全自動で高精度な抽出は未実証。可視化側では、推定の不確実性（vague 関係、時間不明のシーン）を表現できる設計（半順序、不確実帯）が望ましい。評価データには Raiyan et al. (2026) の2つの順序つき83作品が最も近い。

### Gaps
- 2025〜2026年の「シャッフルした物語を元に戻す」系や、LLM による長編小説のシーン時系列推定の定量研究は、今回の検索では見つからなかった（存在しない、とは断定できない）。
- TimeBench・TRAM における GPT-4 系の具体的スコアは原典表で確認していない。
- 映画（脚本）の非線形構造を自動推定し、精度を報告した査読論文は見つからなかった（上記の IEEE 論文は評価設定が不明なため除外）。
