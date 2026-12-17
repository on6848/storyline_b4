# Storyline可視化のレイアウト安定性・逐次更新・メンタルマップ保持・対話的編集（オーサリング）

検証方法: 各論文の存在は OpenAlex API（DOI・掲載誌）、Crossref、出版社／arXiv／DROPS のページ、または EuroVis 2026 のサーベイ（Di Bartolomeo et al., CGF 2026, DOI 10.1111/cgf.70499）の参考文献リストで確認した。本文の主張は、取得できた全文（StoryFlow, PlotThread, GD 2026 の extension 論文、サーベイ）か、OpenAlex に載っているアブストラクトに基づく。DBLP はボット対策でアクセスできなかった。

対象テーマ（比較の基準）: StoryFlow 型のパイプライン（離散順序付け → 整列 → 連続二次最適化）に、前のビューの線の順序・位置に近づける「アンカー」を加え、場所階層の粒度（地方／県／市）を切り替えても線の配置が保たれるようにしたもの。院での候補テーマは、テキストから自動抽出したstorylineデータを人が修正するとき、修正の前後で配置の一貫性（メンタルマップ）を保ち、修正作業を楽にすること。

---

## Q1. 中核となるstorylineレイアウト論文（存在確認済み）と、各論文の内容・対象テーマとの差分

### Takeaway
基礎的なレイアウト論文（Ogawa & Ma 2010、Tanahashi & Ma 2012、StoryFlow 2013、ブロック交差・ILP系）は、どれも1つの静的入力に対して交差・wiggle・余白を最適化している。「前のレイアウトとの近さ」を目的や制約に明示的に入れているのは、ストリーミング版（Tanahashi et al. 2015）と、オーサリング系（iStoryline/PlotThread）の「ユーザーの中間レイアウトに似せる」という設計だけである。

### Cited Findings
- **Ogawa, M. & Ma, K.-L. "Software evolution storylines." ACM SoftVis 2010.** 開発者間のやり取りの推移を、XKCDのMovie Narrative Chartsと地下鉄路線図に着想を得たstoryline形式で描いた最初期の自動化手法。最大級のプロジェクト（Eclipse, Mozilla）にはスケールしないと著者自身が結論している。安定性やメンタルマップの扱いはない。差分: 1回限りの静的レイアウトで、編集・粒度切替を想定していない。— [DOI 10.1145/1879211.1879219](https://doi.org/10.1145/1879211.1879219)
- **Tanahashi, Y. & Ma, K.-L. "Design Considerations for Optimizing Storyline Visualizations." IEEE TVCG 18(12), 2012（VIS 2012）.** 見やすいstorylineのための設計指針を示し、複数の目的関数を進化計算（GA）で最適化する。差分: GAなので実行ごとに解が変わる。StoryFlow論文は、TM法の結果を10試行の平均で比較し、自法の出力は安定（決定的）だったと書いている。前のレイアウトへのアンカーはない。— [DOI 10.1109/TVCG.2012.212](https://doi.org/10.1109/tvcg.2012.212); [StoryFlow paper PDF](https://www.shixialiu.com/publications/storyflow/paper.pdf)
- **Liu, S., Wu, Y., Wei, E., Liu, M., Liu, Y. "StoryFlow: Tracking the Evolution of Stories." IEEE TVCG 19(12):2436–2445, 2013（VIS 2013）.** 離散最適化（関係木による順序付け → 整列）と連続最適化（二次計画でコンパクト化）を組み合わせたハイブリッド手法。入力は session table と **location tree（場所の階層）** で、関係木を時刻ごとに作り、その順序は location tree と整合するように決める。リアルタイムの対話操作として、(1) エンティティ／セッション／場所の追加・削除、(2) ドラッグ（順序付けを補う）、(3) 直線化（整列ステップを再実行）、(4) バンドル（コンパクト化を再実行し、LODで同じセッションの線を d_in=0 にまとめる）を備える。貢献の1つに「progressive updates が可能なハイブリッド最適化」を挙げている。ただし「mental map」という語が出てくるのは今後の課題（非線形タイムラインとメンタルマップの両立）だけで、編集前後の配置保持を明示した目的関数・制約は本文中に見当たらない。差分: 対象テーマはこのパイプラインに「前ビューへのアンカー」を加え、階層粒度の切替や人手修正の前後で一貫性を保つことを主目的にしている。StoryFlowの追加・削除・LODは関係木を変えて再最適化するだけである。— [StoryFlow paper PDF (Shixia Liu)](https://www.shixialiu.com/publications/storyflow/paper.pdf); [DOI 10.1109/TVCG.2013.196](https://doi.org/10.1109/tvcg.2013.196)
- **Kostitsyna, I., Nöllenburg, M., Polishchuk, V., Schulz, A., Strash, D. "On Minimizing Crossings in Storyline Visualizations." GD 2015, LNCS 9411.** 交差最小化の計算量とアルゴリズムを扱う理論研究。差分: 静的な組合せ最適化で、更新・編集は扱わない。— [DOI 10.1007/978-3-319-27261-0_16](https://doi.org/10.1007/978-3-319-27261-0_16)
- **Gronemann, M., Jünger, M., Liers, F., Mambelli, F. "Crossing Minimization in Storyline Visualization." GD 2016, LNCS 9801.** ILPを中心とした交差最小化の厳密解法で、相互作用するキャラクタの隣接を制約として保証する（サーベイの記述による）。差分: 静的な厳密解法で、前レイアウトへの制約はない。— [DOI 10.1007/978-3-319-50106-2_29](https://doi.org/10.1007/978-3-319-50106-2_29); [Survey PDF](https://www.cg.tuwien.ac.at/research/publications/2026/di_bartolomeo-2026-tss/di_bartolomeo-2026-tss-paper.pdf)
- **van Dijk, T. C., Fink, M., Fischer, N., Lipp, F., Markfelder, P., Ravsky, A., Suri, S., Wolff, A. "Block Crossings in Storyline Visualizations." JGAA 21(5), 2017（GD 2016 版あり）.** 線の束同士の交差（block crossing）を最小化する問題の計算量・近似。— [DOI 10.7155/jgaa.00443](https://doi.org/10.7155/jgaa.00443)
- **van Dijk, T. C., Lipp, F., Markfelder, P., Wolff, A. "Computing Storyline Visualizations with Few Block Crossings." GD 2017, LNCS 10692（2018刊）.** block crossing の少ないレイアウトを実際に計算する手法（SAT/ILP など）。差分: どちらも静的で、安定性は扱わない。— [DOI 10.1007/978-3-319-73915-1_29](https://doi.org/10.1007/978-3-319-73915-1_29); [arXiv 1709.01055](https://arxiv.org/pdf/1709.01055)
- **Tang, T., Rubab, S., Lai, J., Cui, W., Yu, L., Wu, Y. "iStoryline: Effective Convergence to Hand-drawn Storylines." IEEE TVCG 25(1):769–778, 2019（VIS 2018）.** 手描きstorylineの予備調査から設計空間を作り、高レベルのユーザー操作を最適化アルゴリズムに組み込むオーサリングツールを開発した。自動生成されたレイアウトをユーザーが修正して作り込む。PlotThread論文の説明では、iStorylineはユーザー操作を**数学的制約**（順序・整列・コンパクト化の各段の制約）に変換し、StoryFlowの最適化モデルを制御している。差分: 「ユーザーの意図を制約として固定し、残りを再最適化する」という仕組みは対象テーマに最も近い先行研究である。ただし固定されるのはユーザーが直接触った部分だけで、データそのもの（キャラクタ・セッション）が修正されたときに、触っていない部分の旧配置を保つ（アンカー）設計にはなっていない。— [DOI 10.1109/TVCG.2018.2864899](https://doi.org/10.1109/tvcg.2018.2864899); [PlotThread arXiv PDF](https://arxiv.org/pdf/2009.00249)
- **Tang, T., Li, R., Wu, X., Liu, S., Knittel, J., Koch, S., Yu, L., Ren, P., Ertl, T., Wu, Y. "PlotThread: Creating Expressive Storyline Visualizations using Reinforcement Learning." IEEE TVCG 27(2):294–303, 2021（VIS 2020）.** 強化学習エージェントと設計者が同じキャンバス上で共同作業する mixed-initiative オーサリングツール。設計原則 **D1「エージェントが生成するstorylineは、ユーザーが作業中のものに似せて、ユーザーのメンタルマップを保つ」**、D2「エージェントはユーザーと同じ行動空間を持つ」。エージェントは、自動最適化レイアウト L_o をユーザーレイアウト L_u に近づける高レベル操作（順序・整列・コンパクト化の制約）を予測し、再生成には StoryFlow の最適化モデルを使う。差分: メンタルマップ保持を明言したstorylineオーサリング研究で、引用の軸になる。ただし保持の対象は「ユーザーのデザイン中間結果」であって、データの修正（抽出誤りの訂正）による入力の変化ではない。学習ベースなので、二次計画のアンカー項のような明示的な制御量は持たない。— [arXiv 2009.00249](https://arxiv.org/pdf/2009.00249); [DOI 10.1109/TVCG.2020.3030467](https://doi.org/10.1109/tvcg.2020.3030467)
- **Watson, K., Sohn, S. S., Schriber, S., Gross, M., Muñiz, C. M., Kapadia, M. "StoryPrint: an interactive visualization of stories." ACM IUI 2019.** 脚本を解析し、場面ごとの舞台・キャラクタの登場・目立ち度・感情を同心円の放射状図で表す。2つの入力の差分オーバーレイを切り替えられる。差分: 線形のstorylineレイアウトではない（放射状）。差分表示は比較のための仕組みで、レイアウトの安定化ではない。— [DOI 10.1145/3301275.3302302](https://doi.org/10.1145/3301275.3302302)
- **Arendt, D. & Pirrung, M. "The 'y' of it Matters, Even for Storyline Visualization." IEEE VAST 2017.** 縦方向の位置付けの重要性を論じる（サーベイが位置付け最適化の例として引用）。— [DOI 10.1109/VAST.2017.8585487](https://doi.org/10.1109/vast.2017.8585487)
- **Padia, K., Bandara, K. H., Healey, C. G. "Yarn: Generating Storyline Visualizations Using HTN Planning." Graphics Interface 2018**／**"A system for generating storyline visualizations using hierarchical task network planning." Computers & Graphics 2019.** HTN計画でstorylineを生成する。— [DOI 10.20380/GI2018.05](https://doi.org/10.20380/gi2018.05); [DOI 10.1016/j.cag.2018.11.004](https://doi.org/10.1016/j.cag.2018.11.004)

### Inferences
- 対象テーマの技術的な位置付けは「StoryFlow（二次計画）＋iStoryline/PlotThread（ユーザー操作を制約化）＋Tanahashi 2015（既存レイアウトを保ったまま追加分を最適化）」の交点にある。新規性は「**データ修正**（キャラクタ・セッション・場所の誤り訂正）による入力変化」に対する安定化と、「**場所階層の粒度切替**」に対する安定化、と言い切れる。
- StoryFlow は location tree を持ち LOD 表示もあるが、粒度を切り替えたときの配置保持を目的化した記述は全文に見当たらない。学部論文の「アンカー」は、この欠けている部分を埋める拡張として説明できる。

### Gaps
- PlotThread/iStoryline のどちらでも、編集前後の配置差（安定性）の定量評価があるかは全文で確認していない（iStoryline のPDFは取得に失敗した）。
- van Dijk et al. JGAA 2017 の著者は、OpenAlex では先頭6名までしか確認できなかった（Suri, Wolff は記憶による追記で、未検証）。

---

## Q2. データ更新・ユーザー編集・詳細度／階層変更の前後でメンタルマップや安定性を明示的に保つ論文

### Takeaway
明示的に扱っているのは次の4本だけで、どれも対象テーマと狙いがずれている。サーベイ（2026）も、安定性の目的関数を持つ論文は1本（Stratiline）しかないと集計している。
- Tanahashi et al. 2015: ストリーミングで既存レイアウトを固定する
- PlotThread 2021: ユーザーの作業中レイアウトに似せる
- Stratiline 2025: フィルタ・選択の変更時にレイアウト変化を最小化する
- Dobler et al. GD 2026: 固定した部分レイアウトに欠けたキャラクタを挿入する問題の計算量

「人がデータを修正するたびに配置を保つ」ことを主題にした研究は見つからなかった。

### Cited Findings
- **Tanahashi, Y., Hsueh, C.-H., Ma, K.-L. "An Efficient Framework for Generating Storyline Visualizations from Streaming Data." IEEE TVCG 21(6):730–742, 2015.** 構成要素は3つ: 入ってくるデータを処理・保存するデータ管理、ストリーミングから**逐次的に**レイアウトを作る構築アルゴリズム、読みやすさを上げる refinement。構築と改良を分けることで、ユーザーが動的データを追い続けられるようにした。サーベイの要約では、StoryFlow の線形計画の拡張として「**既存レイアウトはそのまま保ち、新しいデータだけを最適化する**（既存部分をまとめて1つとして扱う）」。目的は余白最小化のみで、wiggle 高さは最小化しない。差分: 時間軸の右端へデータが追加されることだけを想定し、過去部分は凍結する。対象テーマでは過去を含む任意の時刻のデータが修正・粒度変更されるので、凍結ではなく「近さのペナルティ（アンカー）」による柔らかい保持が必要になる。— [DOI 10.1109/TVCG.2015.2392771](https://doi.org/10.1109/tvcg.2015.2392771); [Survey PDF §4](https://www.cg.tuwien.ac.at/research/publications/2026/di_bartolomeo-2026-tss/di_bartolomeo-2026-tss-paper.pdf)
- **Zhang, M., Chen, L., Yong, J. "Stratiline: A visualization system based on stratified storyline." Computers & Graphics 127:104166, 2025.** サーベイは、最適化目的が「Stability」に分類される唯一の論文としてこれを挙げている。「stability objectives は対話的探索の間、読み手のメンタルマップを保つことを狙い、フィルタや選択が変わったときにレイアウトの変化を最小化する」。さらに、木や表を使って**場所の階層**とメタデータの概観・探索を支援する論文としても引用されている（QC16, LCZ17 と並ぶ）。差分: 粒度・場所階層＋安定性という組合せは対象テーマ（学部論文）に最も近い既存研究と考えられる。院テーマとの比較点は、安定化の引き金が「フィルタ・選択」で、「データ修正」ではないこと。**必読**。— [Crossref DOI 10.1016/j.cag.2025.104166](https://doi.org/10.1016/j.cag.2025.104166); [Survey PDF（Table 2 と §3.1）](https://www.cg.tuwien.ac.at/research/publications/2026/di_bartolomeo-2026-tss/di_bartolomeo-2026-tss-paper.pdf)
- **PlotThread（上記）**: D1「ユーザーが作業中のレイアウトに似せてメンタルマップを保つ」。— [arXiv 2009.00249](https://arxiv.org/pdf/2009.00249)
- **Dobler, A., Gupta, S., Kindermann, P., Montecchiani, F., Nöllenburg, M. "On the Complexity of Extending Storylines." GD 2026, LIPIcs.GD.2026.18（arXiv 2603.08340）.** 部分storylineのレイアウトを固定したまま、欠けている k 人のキャラクタを挿入して完成させる「drawing extension」問題（StoryLineExtension / LocalStoryLineExtension）。追加交差の総数、または1キャラクタあたりの最大交差を最小化する。パラメータ化計算量（k, σ, μ）の結果を網羅しており、多くはタイト。差分: 「既存レイアウトを固定して追加分だけ入れる」というのは、修正時の安定化をハード制約にした極端な場合にあたり、その計算量を与えた理論的な根拠になる。ただし削除・移動・場所の変更は扱っておらず、連続座標（二次計画）での近さも扱っていない。— [arXiv 2603.08340](https://arxiv.org/html/2603.08340v1); [DROPS LIPIcs.GD.2026.18](https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.GD.2026.18)
- **StoryFlow（上記）**: 追加・削除・ドラッグ・LODバンドルをリアルタイムで実行し、「progressive updates」を貢献に挙げる。ただしメンタルマップへの言及は今後の課題の節にしかない。— [StoryFlow PDF](https://www.shixialiu.com/publications/storyflow/paper.pdf)
- **Sondag, M., Filipov, V., Miksch, S., Archambault, D., Baumgartl, T., von Landesberger, T., Arleo, A., Yu, J., Braun, D. "Line Anchoring of Line in Storyline Visualization." OSF, 2025-03.** OpenAlex に「preprint（OSFの raw type は Project）」として登録されているが、アブストラクトも本文も取得できなかった（[OSF 6ak9p](https://osf.io/6ak9p)）。タイトルからは、線のアンカーを扱うユーザースタディの事前登録・資料である可能性がある。**要確認（未検証扱い）**。名前が学部論文の「アンカー」と重なるので、指導教員と一緒に必ず確認すること。— [OpenAlex W7165977989](https://api.openalex.org/works/W7165977989)
- サーベイの総括: 安定性の目的は Stratiline [ZCY25] の1件だけ。目的関数は交差・wiggle・コンパクトさが中心で、「交差やwiggleが少ないほど理解しやすい」という前提自体が実証されていないことを open challenge としている。— [Survey PDF](https://www.cg.tuwien.ac.at/research/publications/2026/di_bartolomeo-2026-tss/di_bartolomeo-2026-tss-paper.pdf)
- 関連（storyline型の動的ネットワーク）: **Arendt, D. "SVEN: An Alternative Storyline Framework for Dynamic Graph Visualization." GD 2015 poster, LNCS 9411** — [DOI 10.1007/978-3-319-27261-0_48](https://doi.org/10.1007/978-3-319-27261-0_48)。**Peña-Araya, V., Xue, T., Pietriga, E., Amsaleg, L., Bezerianos, A. "HyperStorylines: Interactively untangling dynamic hypergraphs." Information Visualization 21(1):38–62, 2022** — [DOI 10.1177/14738716211045007](https://doi.org/10.1177/14738716211045007)（サーベイ参考文献で確認）。**Kuo, Y.-H., Liu, D., Ma, K.-L. "SpreadLine: Visualizing Egocentric Dynamic Influence." IEEE TVCG 31(1):1050–1060, 2025** — [DOI 10.1109/TVCG.2024.3456373](https://doi.org/10.1109/TVCG.2024.3456373)（サーベイは ZCY25 と並べて「レイアウトを段階的に改良し、アーティファクトの低減を定性的に議論した」例として引用）。

### Inferences
- 先行研究の安定化のトリガーは「時間方向の追加（streaming）」「ユーザーのデザイン操作（authoring）」「フィルタ・選択（Stratiline）」「キャラクタの欠落補完（extension）」の4つである。「**抽出データの誤り訂正**」と「**場所階層の粒度切替**」は、どちらも明示的には扱われていない。
- 院テーマの評価軸の案: 修正前後の (a) 順序の Kendall τ 距離、(b) 縦位置の変位量、(c) 交差・wiggle の悪化量、の3つのトレードオフ。加えて、修正作業の時間・誤りを測るユーザースタディ。Archambault & Purchase の知見から、メンタルマップ保持の効果は課題によって変わるので、課題設計（修正箇所を探す・確認する）が鍵になる。

### Gaps
- Stratiline の本文（安定性の定式化、階層の扱い）は取得できず、内容はサーベイの記述に頼っている。ScienceDirect で本文を確認する必要がある。
- 「Line Anchoring of Line in Storyline Visualization」が出版済みか、中身が何かは不明。

---

## Q3. 一般の動的グラフ描画におけるメンタルマップ研究（主要なもの）

### Takeaway
メンタルマップの概念は Misue et al. 1995 が起点である。実験研究では、保持の効果は課題によって違い、効果がはっきり出るのは主に「ユーザーの定位（どこに何があるかを追う）」課題である（Archambault & Purchase）。データ修正の作業は、修正箇所への再定位を繰り返す作業なので、効果が期待できる側の課題と言える。

### Cited Findings
- **Misue, K., Eades, P., Lai, W., Sugiyama, K. "Layout Adjustment and the Mental Map." Journal of Visual Languages & Computing 6(2):183–210, 1995.** メンタルマップの保持を、直交順序・近接関係・トポロジーの保存として定式化した古典。— [DOI 10.1006/jvlc.1995.1010](https://doi.org/10.1006/jvlc.1995.1010)
- **Purchase, H. C., Hoggan, E., Görg, C. "How Important Is the 'Mental Map'? – An Empirical Investigation of a Dynamic Graph Layout Algorithm." GD 2006, LNCS 4372（2007）.** — [DOI 10.1007/978-3-540-70904-6_19](https://doi.org/10.1007/978-3-540-70904-6_19)
- **Archambault, D., Purchase, H. C., Pinaud, B. "Animation, Small Multiples, and the Effect of Mental Map Preservation in Dynamic Graphs." IEEE TVCG 17(4), 2011（オンライン公開2010）.** — [DOI 10.1109/TVCG.2010.78](https://doi.org/10.1109/tvcg.2010.78)
- **Archambault, D. & Purchase, H. C. "Mental Map Preservation Helps User Orientation in Dynamic Graphs." GD 2012, LNCS 7704（2013）.** — [DOI 10.1007/978-3-642-36763-2_42](https://doi.org/10.1007/978-3-642-36763-2_42)
- **Archambault, D. & Purchase, H. C. "The 'Map' in the mental map: Experimental results in dynamic graph drawing." International Journal of Human-Computer Studies 71(11), 2013.** — [DOI 10.1016/j.ijhcs.2013.08.004](https://doi.org/10.1016/j.ijhcs.2013.08.004)
- 二次情報: 安定性の効果は研究によって分かれる。ある研究では最大の安定性が記憶に最もよく、別の研究では解釈課題で中程度より両極端の方がよかった。そのため安定度をユーザーが調整できるようにする提案がある（arXiv 1608.08936 の関連研究節。原典は未確認）。— [arXiv 1608.08936](https://arxiv.org/pdf/1608.08936)
- 関連: **Simonetto, P., Archambault, D., Kobourov, S. "Event-Based Dynamic Graph Visualisation." IEEE TVCG 26(7), 2020（オンライン2018）.** — [DOI 10.1109/TVCG.2018.2886901](https://doi.org/10.1109/tvcg.2018.2886901)

### Inferences
- 二次計画のアンカー項の重み（安定性と最適性のトレードオフ）をユーザーが調整できるようにする設計は、上の「安定度を調整可能にする」提案と整合し、院テーマの機能として説明しやすい。

### Gaps
- 各実験論文の具体的な効果量・課題設定は、今回は本文で確認していない（タイトルと書誌のみ確認済み）。「保持は定位に効く」は GD 2012 論文のタイトルが示す範囲の主張である。

---

## Q4. 近年（2021–2026）のstoryline研究: サーベイ、厳密最適化、LLM／テキスト抽出系

### Takeaway
2026年に初の包括的サーベイ（EuroVis STAR）が出た。アルゴリズム面では TU Wien 周辺が厳密最適化（ILP、wiggle、公平性、extension）を進めている。応用面では LLM を使ったテキストからの自動抽出（Story Ribbons, StoryExplorer）が出てきたが、**抽出結果を人が修正するときのレイアウト一貫性**を扱った研究は見当たらない。これが院テーマの隙間になる。

### Cited Findings
- **Di Bartolomeo, S., Dobler, A., Filipov, V., Nöllenburg, M., Ehlers, H. "The Story(line) So Far: A Survey on Storyline Visualization." Computer Graphics Forum 45(3), 2026（EuroVis 2026 STAR）.** レイアウトアルゴリズムの視覚構造、最適化目的、アルゴリズム特性を整理したサーベイ。安定性の目的は1件（ZCY25）、公平性も1件（PLM*25）と集計している。— [DOI 10.1111/cgf.70499](https://doi.org/10.1111/cgf.70499); [PDF](https://www.cg.tuwien.ac.at/research/publications/2026/di_bartolomeo-2026-tss/di_bartolomeo-2026-tss-paper.pdf)
- **Yeh, C., Menon, T. K., Arya, R. S., He, H., Weigel, M., Viégas, F. B., et al. "Story Ribbons: Reimagining Storyline Visualizations with Large Language Models." IEEE TVCG, 2025（VIS 2025）.** 小説・脚本から物語情報を自動抽出する LLM パイプラインと、それを使った対話的storylineシステム。36作品で評価し、AIシステムの限界と、それに対処するための interaction motifs も記述している。差分: **自動抽出＋可視化**は院テーマの前半と同じだが、抽出誤りを人が直したときのレイアウト一貫性は焦点になっていない（アブストラクトからの判断）。— [DOI 10.1109/TVCG.2025.3634265](https://doi.org/10.1109/tvcg.2025.3634265)
- **Ye, L., Wang, L., Ruan, S., Wang, H., Meng, Y., Wang, Y., Chen, W., Zhou, Z. "StoryExplorer: A Visualization Framework for Storyline Generation of Textual Narratives." IEEE Transactions on Human-Machine Systems 55(5):886–895, 2025.** ストローク注釈と GPT による視覚的ヒントで物語の断片を抽出し、対話的にstorylineを組み立てる（insight finding → scripting → storytelling のワークフロー）。16名で評価した。レイアウト生成には StoryFlow を使い、要素のドラッグと他ビューへの連動更新がある（arXiv版の記述）。差分: 人手と LLM で storyline を「構築」する研究で、構築・修正のたびに配置を安定させる最適化は主題ではない。院テーマの最も直接的な比較対象になる。— [DOI 10.1109/THMS.2025.3592357](https://doi.org/10.1109/thms.2025.3592357); [arXiv 2411.05435](https://arxiv.org/html/2411.05435v1)
- **Piselli, T., Liotta, G., Montecchiani, F., Nöllenburg, M., Di Bartolomeo, S. "F²Stories: A Modular Framework for Multi-Objective Optimization of Storylines with a Focus on Fairness." IEEE TVCG, 2025（VIS 2025）.** MILP によるモジュール型の多目的最適化で、fairnessMode / focusMode / standardMode を持つ。新しい概念を追加制約として、アルゴリズムを作り直さずに組み込める。差分: 「前レイアウトとの近さ」もモジュールとして足せる可能性がある（推測）。— [DOI 10.1109/TVCG.2025.3634228](https://doi.org/10.1109/tvcg.2025.3634228)
- **Dobler, A., Hegemann, T., Nöllenburg, M., Wolff, A. "Optimizing Wiggle in Storylines." GD 2025, LIPIcs 357, 39:1–39:17.** 順序が与えられたときの wiggle count 最小化は NP 完全である。線形・二次の wiggle 高さは数理計画で効率よく解ける。並走する線の間隔を一定に保つ新しい経路付けも提案している。差分: 対象テーマの連続段（二次計画）の理論的な裏付けになる。— [DOI 10.4230/LIPIcs.GD.2025.39](https://doi.org/10.4230/lipics.gd.2025.39)
- **Dobler, A., Jünger, M., Jünger, P. J., Meffert, J., Mutzel, P., Nöllenburg, M. "Revisiting ILP Models for Exact Crossing Minimization in Storyline Drawings." GD 2024, LIPIcs 320.** 最先端より平均 2.6〜3.2 倍速い厳密解法。— [DOI 10.4230/LIPIcs.GD.2024.31](https://doi.org/10.4230/lipics.gd.2024.31)
- **Hegemann, T. & Wolff, A. "Storylines with a Protagonist." GD 2024, LIPIcs 320, 26:1–26:22.** — [DOI 10.4230/LIPIcs.GD.2024.26](https://doi.org/10.4230/lipics.gd.2024.26)
- **Dobler, A., Nöllenburg, M., Stojanovic, D., Villedieu, A., Wulms, J. "Crossing Minimization in Time Interval Storylines." arXiv 2302.14213, 2023.** 相互作用を年などの粗い時間区間でまとめるモデルで、区間内の順序が決まっていない。差分: **時間の粒度**を扱う点で、対象テーマの「場所の粒度」と対になる発想である。— [arXiv 2302.14213](https://doi.org/10.48550/arxiv.2302.14213)
- **Dobler et al. "On the Complexity of Extending Storylines." GD 2026**（Q2を参照）。— [arXiv 2603.08340](https://arxiv.org/html/2603.08340v1)
- **Hulstein, G., Peña-Araya, V., Bezerianos, A. "Geo-Storylines: Integrating Maps Into Storyline Visualizations." IEEE TVCG 29(1):994–1004, 2023（VIS 2022）.** スケッチワークショップから地図統合の設計空間を作り、Time Glyphs / Coordinated Views / Map Glyphs を比較実験した。差分: 地理情報をstorylineに統合する研究だが、場所階層の粒度切替やレイアウト安定性は扱っていない。院テーマ・学部論文（地方／県／市）の関連研究として引用すべき。— [DOI 10.1109/TVCG.2022.3209480](https://doi.org/10.1109/tvcg.2022.3209480)
- **Di Giacomo, E., Didimo, W., Liotta, G., Montecchiani, F., Tappini, A. "Storyline Visualizations with Ubiquitous Actors." GD 2020, LNCS 12590:324–332.** 1人のキャラクタが同時に複数の場所にいる場合を扱う（StoryFlow が今後の課題に挙げた制約への対応）。— [DOI 10.1007/978-3-030-68766-3_25](https://doi.org/10.1007/978-3-030-68766-3_25)
- **Wang, Y., Sun, G., Zhu, Z., Li, T., Chen, L., Liang, R. "E²Storyline: Visualizing the Relationship with Triplet Entities and Event Discovery." ACM TIST 15(1), 2024.** テキスト由来の三つ組エンティティとイベント発見をstorylineにする。— [DOI 10.1145/3633519](https://doi.org/10.1145/3633519)
- **Lin, J., Yang, C.-K., Kao, C.-H. "Visualizing NBA information via storylines." Computers & Graphics 127:104169, 2025.** — [DOI 10.1016/j.cag.2025.104169](https://doi.org/10.1016/j.cag.2025.104169)
- **Yao, H., Zhao, L., Chen, B., Li, K., Liang, H.-N., Yu, L. "3DStoryline: immersive visual storytelling." Journal of Visualization, 2025.** — [DOI 10.1007/s12650-025-01058-5](https://doi.org/10.1007/s12650-025-01058-5)
- **Liu, Y., Miao, Y., Liu, S., Zhou, Y., Kim, D. H., Weng, D. "AdaLens: Interactive Storyline for Monitoring and Steering Long-Running Agentic Data Analysis." arXiv 2608.17834, 2026.**（タイトルとメタデータのみ確認。内容は未読）— [DOI 10.48550/arXiv.2608.17834](https://doi.org/10.48550/arxiv.2608.17834)
- **Wang, L. & Wallner, G. "A Storyline Visualization for Retelling Emergent Narratives: A Case Study with The Sims 4." LNCS, 2026**（メタデータのみ）— [DOI 10.1007/978-3-032-46125-4_31](https://doi.org/10.1007/978-3-032-46125-4_31)
- **Di Bartolomeo, S., Riedewald, M., Gatterbauer, W., Dunne, C. "STRATISFIMAL LAYOUT: A modular optimization model for laying out layered node-link network visualizations." IEEE TVCG 28(1), 2022（VIS 2021）.** 層状ネットワーク（storylineを含む）のモジュール型ILP。— [DOI 10.1109/TVCG.2021.3114756](https://doi.org/10.1109/TVCG.2021.3114756)

### Inferences
- 院テーマの立ち位置は次の一文にまとめられる。「Story Ribbons / StoryExplorer は LLM による自動抽出と対話的構築を示したが、抽出結果を人が修正するたびにレイアウトが組み直され、メンタルマップが崩れる問題は扱っていない。Stratiline と PlotThread は、それぞれフィルタ操作とデザイン操作に対する安定性を扱ったが、データ修正は対象外である。」
- 理論面では、Dobler et al. GD 2026（extension の計算量）を「ハード固定は計算困難になり得る。だからソフトなアンカー（二次ペナルティ）を使う」という論拠に使える。

### Gaps
- 深層学習・LLM で**レイアウトそのもの**を生成するstoryline研究（PlotThread 以後）は、今回の検索では見つからなかった。
- STRATISFIMAL LAYOUT の DOI（10.1109/TVCG.2021.3114756）は OpenAlex のタイトル照合で確認し、DOI 文字列は記憶から補った。最終引用の前に要確認。
- OpenAlex の書誌（Story Ribbons の著者リストなど）は先頭6名までしか確認していない。
