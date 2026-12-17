# データストーリーテリングと資料の構成順（2026-12-03）

本メモは、研究発表スライドと論文の章の順序（現在：背景・現状 → 課題 → 提案手法 → 結果 → 考察 → まとめ）を、データストーリーテリング研究と科学技術文書の構成の文献に基づいて見直すための調査記録である。各文献は原典（PDF・出版社ページ・著者のページ）を開いて確認した。原典を開けず二次情報に頼った項目には「未確認」または「二次情報」と明記した。

結論を先に書く。文献が共通して支持する点は以下の4点である。

1. 主張（要点）を冒頭に置き、その後に根拠を順に示す [10], [13], [17], [19], [20]。ただし、聞き手が初見の技術者である場合は、時系列の順で示す方がよいとする実務家の見解もある [11]。研究発表では「冒頭に要旨1枚＋本体は IMRaD の順」が両方の条件を満たす。
2. 事実と意見を分けて書く [19]。論文の「結果」は主要な所見から順に事実を示し、「考察」は所見の要約から始めて、解釈・先行研究との関係・限界を述べる [17]。
3. スライドは見出しを主張の文にし、本体を図で示す（assertion–evidence 構造）と、理解度と遅延再生が向上した [14]。図の題を結論の文にする手法（explanatory title）も、データストーリーテリングの構成要素として評価されている [9]。
4. 連続するスライド（図）の間の変化は小さくし、同じ型の遷移を繰り返す（並行構造）と、記憶と主観評価が向上した [3]。

---

## (a) 各文献の要点

### A. データストーリーテリング・ナラティブ可視化の研究

#### [1] Segel & Heer, "Narrative Visualization: Telling Stories with Data," IEEE TVCG 16(6), 2010
- 書誌：E. Segel and J. Heer, IEEE Trans. Vis. Comput. Graph., vol. 16, no. 6, pp. 1139–1148, 2010. doi:10.1109/TVCG.2010.179（Crossref で確認、PDF を開いて本文確認）
- 要点：
  - ナラティブ可視化の設計空間を、ジャンル・視覚的語りの手法（visual narrative tactics）・語りの構造の手法（narrative structure tactics）の3つで整理している（4.1節）。語りの構造は ordering（順序付け）、interactivity（対話性）、messaging（テキストによる観察・説明の提示）からなる。ordering には、著者が経路を決める linear、経路を示さない random access、利用者が選ぶ user-directed がある（4.1節）。
  - ジャンルは7つ：magazine style、annotated chart、partitioned poster、flow chart、comic strip、slide show、film/video/animation（4.3節、図8）。ジャンルの適否は、データの複雑さ・話の複雑さ・聞き手・媒体に依存し、「事前に決まる正解はない」と述べている（4.3節）。
  - 著者主導（author-driven：線形の順序、多くのメッセージ、対話性なし）と読者主導（reader-driven：順序の指定なし、メッセージなし、自由な対話）の両極を定義し、多くの事例はその間にあるとする（表1）。
  - 両者を組み合わせる3つの構造（4.4節）：
    - Martini Glass（4.4.1節）：最初に著者主導の部分（問い・観察・文章）で可視化を導入し、主要なメッセージを伝えた後で、読者が自由に探索する段階に移る。
    - Interactive Slideshow（4.4.2節）：スライドの形式を保ち、各スライドの中で対話を許す。個々のスライドもマティーニグラス型（著者の意図したメッセージを先に伝えてから対話を促す）で動くことが多い。
    - Drill-Down Story（4.4.3節）：全体の主題を先に示し、読者が個別の事例を選んで詳細を見る。
  - messaging の手法として「要点の繰り返し」「導入文」「要約」などを挙げている（4.2節）。
- 本研究への意味：研究発表は linear ordering と多くの messaging を持つ著者主導の型である。デモや対話的な可視化を見せる場面は、最初に主張を言ってから操作を見せるマティーニグラス型にすると、読者主導の探索が主張から外れない。

#### [2] Hullman & Diakopoulos, "Visualization Rhetoric: Framing Effects in Narrative Visualization," IEEE TVCG 17(12), 2011
- 書誌：J. Hullman and N. Diakopoulos, IEEE Trans. Vis. Comput. Graph., vol. 17, no. 12, pp. 2231–2240, 2011. doi:10.1109/TVCG.2011.255（PDF を開いて確認）
- 要点：特定の解釈を優先させる設計手法（データ・視覚表現・注釈・対話性の各層での情報の追加と省略）が、閲覧者の解釈に大きく影響すると主張する（要旨）。修辞の種類として、情報アクセスの修辞（提示する情報量を制限する）、来歴の修辞（provenance：データの出所などの背景情報を示す）、写像の修辞、言語的修辞、手続きの修辞（時間に沿って対話を制約する）を挙げる（3.2節）。
- 本研究への意味：「現状（事実）」の節でデータの出所（来歴）を示すことは、来歴の修辞として信頼性の判断材料になる。一方で、結果の図に付ける注釈や題は解釈を誘導するため、結果の節では観測事実に限った題にし、解釈は考察で述べる必要がある。

#### [3] Hullman et al., "A Deeper Understanding of Sequence in Narrative Visualization," IEEE TVCG 19(12), 2013
- 書誌：J. Hullman, S. Drucker, N. H. Riche, B. Lee, D. Fisher, and E. Adar, IEEE Trans. Vis. Comput. Graph., vol. 19, no. 12, pp. 2406–2415, 2013. doi:10.1109/TVCG.2013.119（PDF を開いて確認）
- 要点：
  - 線形のスライド形式の提示を対象に、専門家が作った42件のナラティブ可視化を質的に分析した（要旨）。
  - 遷移（ある図から次の図への変化）を5つの主要な種類に分類した（3節）：Dialogue（問いを示した図の次に答えの図）、Temporal（時間順。逆時系列・将来予測を含む）、Causal（因果を仮定して並べる）、Granularity（詳細度の変化。概観から特定の部分へ等）、Comparison（独立変数か従属変数の一方を固定して他方を変える。Spatial はその下位分類）。
  - 利用者実験：変化の少ない（コストの低い）遷移が好まれた。種類の間では「Temporal ＞（Dimension｜Measure）＞ Granularity」の順に好まれた（5.1節）。
  - 同じ遷移の型を繰り返す「並行構造（parallelism）」を使った系列は、記憶と主観評価が向上した（要旨、5.2節、6.1節）。
  - 関連研究として、物語を正常な順序（時間順・因果のまとまり）で示すと、順序を崩した場合より理解と再生が高いという Thorndyke 1977 の実験と、証拠を下位の物語ごとにまとめると陪審員の判断が確信を持って一致しやすいという Pennington & Hastie 1992 の実験を引いている（2節）。
- 本研究への意味：結果の節で複数の図を並べるときは、各図の軸・符号化を揃えて1か所だけ変える（比較の遷移）と、聞き手の負担が減る。複数の実験・条件を報告するときは「条件→図→所見」の同じ型を繰り返すと記憶されやすい。

#### [4] Kosara & Mackinlay, "Storytelling: The Next Step for Visualization," IEEE Computer 46(5), 2013
- 書誌：R. Kosara and J. Mackinlay, Computer, vol. 46, no. 5, pp. 44–50, 2013. doi:10.1109/MC.2013.36（Crossref で書誌確認。著者版 PDF を Internet Archive 経由で開いて確認）
- 要点：
  - 物語（story）を「明確に定義された経路を持つ、順序付きの段階の系列」と定義する（"Story Definition and Model" 節）。
  - 「順序は物語の重要な特徴である」と述べ、伝統的な物語では順序が時間に対応し、因果の理解に重要であるとする。回想などで非線形に語る場合も、各区切りの中では順序が一貫し、区切りの間の順序も明示しないと理解できないと述べる（同節）。
  - 物語は情報を記憶しやすい構造に包むため、分析者と意思決定者が異なる場面で重要であるとする（要旨）。
- 本研究への意味：要旨を先に置いて時系列を崩す場合も、本体の中の順序（現状→課題→提案→評価）は一貫させ、どこで順序が戻るかを明示する必要がある。

#### [5] Riche, Hurter, Diakopoulos, Carpendale (eds.), *Data-Driven Storytelling*, A K Peters/CRC Press, 2018
- 書誌：N. H. Riche, C. Hurter, N. Diakopoulos, and S. Carpendale, Eds., AK Peters Visualization Series, 2018. ISBN 978-1-138-19710-7（Routledge の書籍ページで目次を確認）
- 要点：11章構成。Tversky「From Cognitive to Design Principles」、Thudt ら「Exploration and Explanation in Data-Driven Storytelling」、Stolper ら「Data-Driven Storytelling Techniques」、Bach ら「Narrative Design Patterns」[6]、Drucker ら「Communicating Data to an Audience」、Diakopoulos「Ethics」、Amini ら「Evaluating Data-Driven Stories」などを含む。
- 本文は [6] の章のみ確認した。他の章の内容は未確認。

#### [6] Bach et al., "Narrative Design Patterns for Data-Driven Storytelling," in [5], 2018
- 書誌：B. Bach, M. Stefaner, J. Boy, S. Drucker, L. Bartram, J. Wood, P. Ciuccarelli, Y. Engelhardt, U. Koeppen, and B. Tversky, in *Data-Driven Storytelling*, pp. 107–133, 2018. doi:10.1201/9781315281575-5（著者版 PDF を開いて確認）
- 要点：
  - 18の語りのパターンを5群（argumentation、narrative flow、framing、empathy and emotion、engagement）に分類する（図2）。
  - 論証（argumentation）の群に Compare、Concretize、Repetition を置く。Repetition はメッセージの重要度と記憶しやすさを高めるとする。
  - 流れ（flow）の群に Reveal（データを段階的に示し、最後に全体像と最終的な主張に至る）、slow-down、speed-up を置く。
  - 語り（narrative）は線形（出来事を時系列で示す）にも非線形にもでき、同じ物語を多くの順序で語れると述べる（1節）。
- 本研究への意味：「まとめ」で冒頭の主張を繰り返すことは Repetition パターンに当たる。Reveal（結論を最後に出す）とは逆の選択であるため、研究発表でどちらを採るかは聞き手で決める必要がある（(c) 参照）。

#### [7] Lee, Riche, Isenberg, Carpendale, "More Than Telling a Story: Transforming Data into Visually Shared Stories," IEEE CG&A 35(5), 2015
- 書誌：B. Lee, N. H. Riche, P. Isenberg, and S. Carpendale, IEEE Comput. Graph. Appl., vol. 35, no. 5, pp. 84–90, 2015. doi:10.1109/MCG.2015.99（Crossref と Semantic Scholar の要旨で確認）
- 要点（要旨から）：視覚的データストーリーテリングの過程を、洞察を見つける段階（explore data）、洞察を語りにする段階（make a story）、聞き手に伝える段階（tell a story）の3段階で示す。
- 本研究への意味：研究の時系列（探索→物語の構成→伝達）と、資料での提示順は別の工程である。資料の順序は「make a story」の段階で、聞き手に合わせて組み直す対象になる。
- 本文（HAL の PDF）は bot 対策で取得できず、本文中の「story pieces」等の定義は未確認。

#### [8] Amini et al., "Understanding Data Videos: Looking at Narrative Visualization through the Cinematography Lens," CHI 2015
- 書誌：F. Amini, N. H. Riche, B. Lee, C. Hurter, and P. Irani, in Proc. CHI 2015, pp. 1459–1468.（著者版 PDF を開いて確認）
- 要点：50本のデータ動画を Cohn の視覚的語りの構造で分析した。区分は Establisher（参照情報を示す）、Initial（出来事を始動させる）、Peak（最も重要なことが起きる）、Release（Peak の後始末）。最も多い型は「E+I+PR+」（34%）で、Peak は動画の中ほどに置かれ、複数の Release で持ち帰るメッセージを伝える。
- 本研究への意味：研究発表に当てはめると、Establisher＝現状、Initial＝課題、Peak＝主結果、Release＝考察とまとめに対応する（この対応は筆者の解釈）。

#### [9] Shao et al., "Data Storytelling in Data Visualisation: Does it Enhance the Efficiency and Effectiveness of Information Retrieval and Insights Comprehension?," CHI 2024
- 書誌：H. Shao, R. Martinez-Maldonado, V. Echeverria, L. Yan, and D. Gasevic, in Proc. CHI 2024, pp. 1–21. doi:10.1145/3613904.3643022（arXiv 2402.12634 の PDF を開いて確認）
- 要点：
  - 参加者103人の被験者内実験で、通常の可視化とデータストーリー（同じデータに要素を加えたもの）を比較した。データストーリーは理解課題の効率を高め、洞察が1つの理解課題では正答も高めた。効果は参加者の可視化リテラシーとは関連しなかった（要旨）。
  - データストーリーの要素（3.1節）：目的に合った可視化手法の選択、不要な要素の削除、色や太さによる強調、注釈、主要な洞察を要約する説明的な題（explanatory title）。題は「データストーリーの見出し」として、意図した結論や行動に読み手を導くとする。
- 本研究への意味：結果の図の題を「何の図か」ではなく「何が分かったか（観測事実）」の文にする根拠になる。

#### [10] Knaflic, *Storytelling with Data*, Wiley, 2015 と著者ブログ
- 書誌：C. N. Knaflic, *Storytelling with Data: A Data Visualization Guide for Business Professionals*. Hoboken, NJ, USA: Wiley, 2015. ISBN 978-1-119-00225-3（O'Reilly の書誌ページで刊行年を確認。本文は未確認）
- 確認できた内容（著者ブログ）：
  - 3分間の物語（3-minute story）：「聞き手に伝えるべきことを3分で話すとしたら」という形で、スライドに頼らずに話の筋を言えるかを確かめる方法（"the 3-minute story," 2014年2月）。
  - Big Idea：伝達全体の「so what」を1文に絞ったもの。Duarte の *Resonate* に由来し、(1) 独自の視点を述べる、(2) 何が懸かっているかを伝える、(3) 完全な文にする、の3条件を持つ（"what's the Big Idea?," 2014年2月）。
  - 「物語を埋もれさせず、先に言う」。分析者は自分がたどった時系列の経路を聞き手にもたどらせがちだが、「so what」を先に述べ、必要な場合に限って経路に戻るよう勧める（"lead with story," 2014年7月）。
  - 物語の弧（narrative arc）：plot（開始時の状況）→ 発端の出来事で緊張が生じる → rising action → climax → falling action → resolution（"the structure(s) of story," 5月21日、年はページに表示なし）。
- 書籍の章番号・ページは未確認。

#### [11] Esselman, "should I begin or end with my recommendation?," Storytelling with Data ブログ
- 書誌：A. Esselman, storytellingwithdata.com, 5月16日（年はページに表示なし）。
- 要点：推奨を最初に言うか最後に言うかは聞き手と、聞き手との関係で決まる。時系列の経路が向くのは、初対面の聞き手、話題に不慣れな聞き手、技術的・細部志向の聞き手である。結論を先に言う方が向くのは、関係と信頼が確立している場合、話題を聞き手が知っている場合、経営層など全体像を重視する聞き手の場合である。「so what」に早く到達すると、注意を失う危険が減るとする。
- 本研究への意味：研究室ゼミや学会の聞き手は技術的・細部志向に当たるため、本体は時系列（IMRaD）で示し、冒頭に要旨を1枚置く折衷が妥当と考えられる（筆者の推論）。

#### [12] Dykes, *Effective Data Storytelling*, Wiley, 2019
- 書誌：B. Dykes, *Effective Data Storytelling: How to Drive Change with Data, Narrative and Visuals*. Hoboken, NJ, USA: Wiley, 2019. ISBN 978-1-119-61571-2（検索結果の書誌情報で確認。O'Reilly の索引に「Data Storytelling Arc」pp. 163–167 の項目がある）
- 要点（二次情報）：Freytag の弧をビジネス向けに改変した「Data Storytelling Arc」を示す。著者のポッドキャストでは、導入を hook、山場を aha moment（中心となる洞察が伝わる点）と呼んでいる。段階名の全体（setup、hook、rising insights、aha moment、solution、next steps 等）は書籍本文で未確認。

#### その他の関連研究（要旨のみ確認）
- [21] L. Yang et al., "A Design Space for Applying the Freytag's Pyramid Structure to Data Stories," IEEE TVCG 28(1), pp. 922–932, 2022. doi:10.1109/TVCG.2021.3114774：103本のデータ動画から Freytag のピラミッド（導入・上昇・山場・下降・結末）の使い方を分析し、設計空間を提案した（要旨）。
- [22] Z. Wang et al., "Comparing Effectiveness and Engagement of Data Comics and Infographics," CHI 2019. doi:10.1145/3290605.3300483：データコミックはインフォグラフィックより理解と再生を高めた（要旨）。
- [23] C. Tong et al., "Storytelling and Visualization: An Extended Survey," Information 9(3), 65, 2018. doi:10.3390/info9030065：可視化におけるストーリーテリングのサーベイ（要旨）。
- [24] B. Bach et al., "Dashboard Design Patterns," IEEE TVCG, 2023（VIS 2022）. doi:10.1109/TVCG.2022.3209448：144件のダッシュボードから8群の設計パターンを抽出し、narrative・analytical・embedded などの「ダッシュボードのジャンル」を論じた（要旨）。巻号・ページは未確認。

### B. 資料・論文の構成の型

#### [13] Minto, *The Minto Pyramid Principle*
- 書誌：B. Minto, *The Minto Pyramid Principle: Logic in Writing, Thinking and Problem Solving*. London: Minto Books International, 1996（著者のサイトで確認。初版 *The Pyramid Principle* は1987年、2002年に変更なしで再刊とある）
- 確認できた内容（著者サイト）：1つの主要な主張の下にピラミッド状に考えを配置して、読み手が理解しやすくする。導入には SCQ（Situation・Complication・Question）の枠組みを使い、読み手の頭にある問いを特定する。
- 二次情報（大学の学習支援ページ・コンサルティング系の解説）：Situation は読み手が既に知っている・同意する内容、Complication はその状況に生じた変化や問題、Question はそこから生じる問い、Answer がピラミッドの頂点の主張である。Answer を本体の冒頭に置き、その下に根拠を並べる。SCQA の語の定義は書籍本文で未確認。
- 本研究への意味：学生の「現状（意見を含まない事実）」は Situation、「課題」は Complication に対応する。Situation は読み手が異論なく受け入れる事実に限る点が、学生の現状の定義と一致する。

#### [15] Duarte, *Resonate*（Wiley, 2010）と *DataStory*（Ideapress, 2019）
- 確認できた内容：Duarte 社のブログ（P. Perelman, "Good business communication demands a 3-act story structure," 2024年8月2日）は、Presentation Sparkline を「what is（現状）」と「what could be（あり得る姿）」の間を行き来する構成として説明し、ビジネスの発表は両者を対比すべきとしている。3幕構成（Act 1：設定と主要な対立、Act 2：対比とデータの提示、Act 3：解決と行動の呼びかけ）も説明している。
- *DataStory* の書誌：Ideapress Publishing, 2019年9月17日, 240ページ（Simon & Schuster の書誌ページで確認）。両書の本文は未確認。
- 本研究への意味：「現状（what is）」と「提案によって可能になる姿（what could be）」の対比は、課題の節で差を明示する書き方に使える。

#### BLUF（Bottom Line Up Front）
- 内容：通信文の冒頭に主要な点（推奨・結論・書く理由）を置く米陸軍の文書規則。出典は Army Regulation 25-50 "Preparing and Managing Correspondence" の「Standards for Army writing」（Wikipedia は 2013年5月17日版の 1–36b を引用、2020年10月10日版の目次では 1–38）。
- 状態：規則本体の PDF は取得できず、文言は二次情報（Wikipedia 等）で確認したのみ。未確認。

#### [16] IMRaD の歴史：Sollaci & Pereira, J. Med. Libr. Assoc. 92(3), 2004
- 書誌：L. B. Sollaci and M. G. Pereira, "The introduction, methods, results, and discussion (IMRAD) structure: a fifty-year survey," J. Med. Libr. Assoc., vol. 92, no. 3, pp. 364–371, 2004.（PMC で確認）
- 要点：BMJ、JAMA、Lancet、NEJM の1935〜1985年の原著論文1,297本を調べた。1935年に IMRaD 形式は0本であり、1970年代に80%を超え、1980年代には原著論文の唯一の形式になった。完全な採用は NEJM が1975年、BMJ が1980年、JAMA と Lancet が1985年である。対象が内科系4誌のため、他分野への一般化には注意が要ると著者は述べている。

#### [17] ICMJE Recommendations, "Preparing a Manuscript for Submission to a Medical Journal"
- 出典：International Committee of Medical Journal Editors, icmje.org（2026-12-03 閲覧）
- 要点（原文を確認）：
  - IMRAD 構造は「恣意的な形式ではなく、科学的発見の過程を反映したもの」（IV.A.1）。
  - Introduction：研究の文脈・背景（問題の性質とその重要性）を示し、目的・仮説を述べる。報告する研究自体のデータや結論は含めない（IV.A.3.c）。
  - Results：本文・表・図で論理的な順に示し、「主要な、または最も重要な所見を先に」示す。表や図のデータを本文で全部繰り返さず、最も重要な観察を強調・要約する（IV.A.3.e）。
  - Discussion：主要な所見を短く要約することから始め、その所見の機構や説明を検討する。新しく重要な点を強調し、関連する証拠全体の中に所見を位置付け、限界を述べ、今後の研究への含意を述べる。結論は研究の目的と結び付け、データが十分に支えない主張は避ける（IV.A.3.f）。
  - Abstract：背景・目的・基本的な手順・主要な所見・主要な結論を含め、過剰に解釈しない。
- 本研究への意味：「背景」は「問題の性質と重要性」であり、学生の「背景＝動向・動機・意義」の定義と一致する。結果の節の中でも「重要な所見から先に」という順序規則がある。

#### [14] Garner & Alley, Int. J. Eng. Educ. 29(6), 2013（assertion–evidence）
- 書誌：J. K. Garner and M. P. Alley, "How the Design of Presentation Slides Affects Audience Comprehension: A Case for the Assertion–Evidence Approach," Int. J. Eng. Educ., vol. 29, no. 6, pp. 1564–1579, 2013.（PDF を開いて確認。Technical Communication 誌ではない）
- 要点：工学系の学生110人に、マルチメディア学習の6原則に従ったスライド（assertion–evidence 構造）と、PowerPoint の既定（題目＋箇条書き）のスライドで同じ技術的内容を提示した。assertion–evidence 群は、記述式の理解度が高く、誤概念が少なく、主観的な認知負荷が低く、遅延事後テストでの再生が高かった（要旨）。assertion–evidence 構造は、見出しを主要な主張を明示する文にし、本体を主張を裏付ける図で構成する（1.4節、図3）。
- 関連書：M. Alley, *The Craft of Scientific Presentations*, 2nd ed. New York: Springer, 2013. doi:10.1007/978-1-4419-8279-7（Springer の書誌ページで確認。本文は未確認）

#### [18] 阿部重夫, 「論文の書き方と発表の仕方」, 電気学会論文誌C 125(1), 2005
- 書誌：電気学会論文誌C（電子・情報・システム部門誌）, vol. 125, no. 1, pp. 1–6, 2005. doi:10.1541/ieejeiss.125.1（J-STAGE で確認）
- 要点（英文抄録）：論文は、独創性を示す中心となる考えから細部へ向かってトップダウンに書くべきである。発表では、数式に頼らず図で考えを説明すべきである。

#### [19] 木下是雄, 『理科系の作文技術』, 中公新書 624, 中央公論社, 1981
- 書誌：ISBN 4-12-100624-0, 244 p.（群馬大学の講義資料に記載された書誌で確認。出版社ページでは未確認）
- 確認できた内容（講義資料による目次と要約。書籍本文は未確認）：
  - 目次：1章 序章、2章 準備作業（立案）、3章 文章の組立て、4章 パラグラフ、5章 文の構造と文章の流れ、6章 はっきり言い切る姿勢、7章 事実と意見、8章 わかりやすく簡潔な表現、9章 執筆メモ、10章 手紙・説明書・原著論文、11章 学会講演の要領。
  - 3章（文章の組立て）：「読者への配慮 重点先行主義」。まず大づかみな説明を与えて概観を示してから細部に入る。
  - 4章（パラグラフ）：トピック・センテンスをパラグラフの最初に書き、冒頭のトピック・センテンスを読めば文章の流れが分かるようにする。
  - 7章（事実と意見）：事実の記述に意見を混入させない。意見を述べるときは、その文が意見であることを明示する。仕事の文書に書く意見は、事実の上に立って論理的に導いた意見でなければならない。
- 重点先行主義の節番号・ページは未確認。

#### [20] 阿倍博信, 「査読付き論文を書くには」, 情報処理学会第84回全国大会「論文必勝法」, 2022年3月4日
- 出典：情報処理学会 論文誌ジャーナル編集委員会 ネットワークグループ主査による講演資料（ipsj.or.jp の PDF を開いて確認）。学会の正式な執筆要領ではない。
- 要点（スライド4「一般的な論文の構成」）：0. 題目（提案手法の特徴が分かる題目）、1. 序論（提案手法の概要・全体像と学術的貢献を説明する）、2. 関連研究（既存手法との違いと、既存手法で不足する理由）、3. 提案手法（詳細と新規性）、4. 結果（再現に必要な情報を含めて実験結果を説明する）、5. 結論と今後の課題。
- 本研究への意味：情報系の論文では、序論の時点で提案の概要と貢献を述べる。学生の構成には「関連研究」と「評価方法（実験の設定）」の節がない。

---

## (b) 構成の型の比較表

表1　資料の構成の型の比較

| 型 | 順序 | 目的 | 結論の位置 | 向く資料 | 根拠 |
|---|---|---|---|---|---|
| IMRaD | 序論（背景・目的）→ 方法 → 結果 → 考察 | 研究の過程を再現可能に報告する | 本体では考察の後。要旨で先に示す | 論文、研究発表の本体 | [16], [17] |
| 情報系論文の一般形 | 題目 → 序論（提案の概要と貢献）→ 関連研究 → 提案手法 → 結果 → 結論 | 新規性と有用性を示す | 序論で概要を先に示す | 情報系の論文・発表 | [20] |
| SCQA／ピラミッド | 状況 → 複雑化（問題）→ 問い → 答え → 根拠 | 意思決定者に主張と根拠を伝える | 導入の直後（答えが本体の頂点） | 報告書、提案書、要旨のスライド | [13] |
| BLUF | 結論・推奨 → 根拠・詳細 | 読み手がすぐに判断できるようにする | 冒頭 | メール、業務連絡、進捗報告 | AR 25-50（未確認） |
| 物語の弧（narrative arc） | 状況 → 発端 → 上昇 → 山場 → 下降 → 解決 | 聞き手の関心を保ち、記憶に残す | 山場（中盤〜後半） | 一般向け講演、データ動画 | [10], [21] |
| Sparkline／3幕 | 現状（what is）と可能な姿（what could be）の対比を繰り返す → 行動の呼びかけ | 聞き手を説得し、行動を促す | 最後（行動の呼びかけ） | 提案・説得の発表 | [15] |
| Martini Glass | 著者主導の導入（主張・問い）→ 読者の自由な探索 | 主張を伝えた後で探索を許す | 冒頭 | 対話的可視化、デモ、ダッシュボード | [1] |
| Interactive Slideshow | スライドの順序 ＋ 各スライド内の対話 | 順序を保ちつつ部分的に探索させる | 各スライドの冒頭 | 対話的な発表、スクロール型記事 | [1] |
| Drill-Down Story | 全体の主題 → 読者が選んだ事例の詳細 | 読者の関心に応じて詳細を示す | 冒頭（主題） | ダッシュボード、地図型の記事 | [1] |
| Assertion–evidence | 各スライド：主張の文の見出し → 図による根拠 | 各スライドの要点を理解・記憶させる | 各スライドの見出し | 研究発表スライド | [14] |
| E-I-P-R（視覚的語りの文法） | 参照情報 → 始動 → 山場 → 後始末 | データ動画の構成 | 中盤（Peak） | データ動画 | [8] |

表1から読み取れる点は、型によって「資料全体の結論の位置」が異なることである。論文と研究発表では、IMRaD の本体の順序（結論は後）と、要旨・序論での結論の先出し（[17], [20]）を組み合わせる形が既に標準になっている。

---

## (c) 学生の現在の順序に対する改善提案

現在の順序：背景・現状 → 課題 → 提案手法 → 結果 → 考察 → まとめ

### 提案1：冒頭に要旨（主張）を1枚・1段落置く
- 内容：題目の直後に、課題・提案・主な結果・結論を3〜4文で示す要旨を置く。スライドでは1枚、論文では概要と序論の最終段落（本論文の貢献）がこれに当たる。
- 根拠：
  - 論文の要旨は主要な所見と主要な結論を含める [17]。情報系の論文では序論で提案の概要と学術的貢献を述べる [20]。
  - 「so what」を先に言い、経路は必要な場合に示す [10]。最も重要なポイントが表題か書き出しの文で分かるようにする（重点先行主義）[19]。
  - 一方で、技術的・細部志向の聞き手には時系列の経路が向くとする見解がある [11]。そのため、本体の順序（IMRaD）は変えず、冒頭に要旨のみを足す形が両方の条件を満たすと考えられる。
- 確認できていない点：研究発表で「冒頭の要旨あり」と「なし」を比べて理解度・再生を測った実験は見つからなかった（(d) 参照）。

### 提案2：「背景・現状」を「現状（事実）」と「背景・意義（意見）」に分け、課題を挟む
- 現在の定義では、背景（分野の動向、調べた動機、意義）に事実と意見が混在している。分野の動向は事実であり、動機と意義は書き手の意見である。
- 提案する順序：
  1. 現状：分野の動向とデータの事実。読み手が異論なく受け入れる内容に限る（Minto の Situation [13]）。データの出所を示す（来歴の修辞 [2]）。
  2. 課題：現状に生じている問題。「現在、〜という課題が生じている」と書く（Complication [13]）。what is と what could be の差として示すと、課題の大きさが伝わる [15]。
  3. 研究の問い・目的：課題から導かれる問い（Question [13]）。
  4. 意義：課題を解くと何が可能になるか。ICMJE は序論の背景を「問題の性質とその重要性」としている [17] ため、意義は課題の直後に置くと、何に対する意義かが明確になる。
  5. 関連研究：既存手法との違いと、既存手法で不足する理由 [20]。
- 根拠：事実と意見を峻別して書く [19]。意義は課題に依存するため、課題より前に置くと読み手は何の意義かを判断できない（筆者の推論）。

### 提案3：「提案手法」と「結果」の間に「評価方法（実験の設定）」を置く
- 根拠：IMRaD は Methods を独立した節に置き [17]、情報系の論文でも結果の節に実験の再現に必要な情報を含める [20]。評価方法（データ、比較対象、指標、参加者）を結果と分けると、結果の節を観測事実に限定しやすくなる。

### 提案4：結果と考察を分ける基準を明示する
- 結果の節に書くもの（事実）：
  - 指標の値、統計量、図から直接読み取れる差や傾向。
  - 主要な所見から先に、論理的な順に示す [17]。
  - 結果の図の題は観測事実の文にする（例：「条件Aの交差数は条件Bより平均32%少ない」）。説明的な題は理解を助ける [9] が、解釈まで入れると結果と考察が混ざる。
- 考察の節に書くもの（意見）：
  - 主要な所見の短い要約から始める [17]。
  - 所見の原因・機構の推定、先行研究との関係、限界、一般化の範囲、今後の課題 [17]。
  - 意見であることを文で明示する（「〜と考えられる」）[19]。
- 判定の基準（筆者の提案）：同じデータと図を見た別の人が同じ文を書けるなら結果、書き手の推論や外部の知識が必要なら考察とする。この基準は [19] の「事実の記述に意見を混入させない」を操作的にしたものであり、文献に同じ基準は書かれていない。

### 提案5：各章・各スライドの1文目（見出し）に、その章の結論を書く
- スライド：見出しを主張の文にし、本体を図で示す。assertion–evidence 構造は理解度・誤概念・認知負荷・遅延再生の4点で、題目＋箇条書きの既定形式より良い結果を示した（工学系学生110人）[14]。
- 文書：各段落の1文目をトピック・センテンスにし、1文目だけで流れが分かるようにする [19]。中心となる考えから細部へトップダウンに書く [18]。
- 注意：結果の節のスライドでは、見出しの主張は観測事実に限る（提案4）。

### 提案6：結果のスライドの並べ方を揃える
- 連続する図の間で変える要素を1つにする（比較の遷移）。変化の少ない遷移が好まれ、種類では時間順の遷移が最も好まれた [3]。
- 複数の実験・条件を報告するときは「条件 → 図 → 所見」の同じ型を繰り返す。並行構造の系列は記憶と主観評価を高めた [3]。

### 提案7：「まとめ」で冒頭の要旨を繰り返し、今後の課題を足す
- 根拠：要点の繰り返しは messaging の手法の1つであり [1]、Repetition パターンはメッセージの重要度と記憶しやすさを高める [6]。ICMJE も考察の冒頭で主要な所見を要約するよう求めている [17]。

### 提案をまとめた順序

```mermaid
flowchart LR
  T[題目：主張を含む] --> S[要旨：課題・提案・主結果・結論]
  S --> F[現状：事実のみ]
  F --> P[課題と研究の問い]
  P --> M[意義と関連研究]
  M --> X[提案手法]
  X --> E[評価方法]
  E --> R[結果：事実のみ]
  R --> D[考察：解釈・限界]
  D --> C[まとめ：要旨の再提示と今後]
```

図1　改善後の章の順序。冒頭の要旨と末尾のまとめで同じ主張を2回示し、本体は IMRaD の順を保つ（[11], [13], [17], [19], [20] に基づく）。

### 資料の種類ごとの使い分け

表2　資料の種類ごとの推奨構成

| 資料 | 推奨構成 | 根拠 |
|---|---|---|
| 研究発表スライド（ゼミ・学会） | 図1の順序。各スライドは assertion–evidence。デモはマティーニグラス型（主張を先に言ってから操作する） | [1], [3], [14], [20] |
| 論文 | 概要 → 序論（現状・課題・目的・意義・貢献）→ 関連研究 → 提案 → 評価方法 → 結果 → 考察 → 結論。各段落の1文目をトピック・センテンスにする | [17], [18], [19], [20] |
| 進捗報告・指導教員へのメール | BLUF または SCQA：結論・相談事項を先に書き、根拠を後に書く | [13]、AR 25-50（未確認） |
| ダッシュボード | 読者主導が中心。最上部に要点（結論の文）を置き、全体から詳細へ進む Drill-Down の構成にする | [1], [24]（ダッシュボードでの効果は未確認） |

---

## (d) 未確認事項

1. 順序の効果の実証研究：研究発表や可視化で「結論を先に示す順序」と「時系列の順序」を比べ、理解度・再生を測った実験は見つからなかった。確認できた順序の実験は、物語を正常な順序と崩した順序で比べた Thorndyke 1977（[3] の関連研究として引用。原典は未読）と、遷移の種類と並行構造の実験 [3] のみである。
2. Knaflic [10]：書籍の章番号・ページ。確認した内容は著者ブログのものである。
3. Dykes [12]：Data Storytelling Arc の段階名の全体。二次情報のみ。
4. Minto [13]：SCQA の各語の定義の原文。著者サイトでは SCQ の3語のみ確認した。
5. BLUF：AR 25-50 本文の文言と段落番号。規則の PDF は取得できず、Wikipedia 等の二次情報のみ。
6. Duarte [15]：*Resonate* と *DataStory* の本文。Duarte 社のブログでのみ確認した。
7. 木下 [19]：書籍本文、重点先行主義の節番号とページ。講義資料の要約で確認した。
8. Lee et al. [7]：本文（HAL が bot 対策で取得不可）。要旨のみ確認した。
9. Riche et al. [5]：[6] 以外の章の内容。
10. 電子情報通信学会の論文の書き方：学会としての公式の手引きは見つからなかった（原稿の体裁の規定のみ）。情報処理学会も、正式な執筆要領ではなく編集委員の講演資料 [20] で確認した。
11. Bach et al. [24]：巻号・ページ、ダッシュボードにおける順序の推奨の有無。
12. 提案2の「意義を課題の直後に置く」と、提案4の「結果と考察の判定基準」は筆者の推論であり、直接の実証はない。

---

## 参考文献

- [1] E. Segel and J. Heer, "Narrative visualization: Telling stories with data," *IEEE Trans. Vis. Comput. Graph.*, vol. 16, no. 6, pp. 1139–1148, 2010.
- [2] J. Hullman and N. Diakopoulos, "Visualization rhetoric: Framing effects in narrative visualization," *IEEE Trans. Vis. Comput. Graph.*, vol. 17, no. 12, pp. 2231–2240, 2011.
- [3] J. Hullman, S. Drucker, N. H. Riche, B. Lee, D. Fisher, and E. Adar, "A deeper understanding of sequence in narrative visualization," *IEEE Trans. Vis. Comput. Graph.*, vol. 19, no. 12, pp. 2406–2415, 2013.
- [4] R. Kosara and J. Mackinlay, "Storytelling: The next step for visualization," *Computer*, vol. 46, no. 5, pp. 44–50, 2013.
- [5] N. H. Riche, C. Hurter, N. Diakopoulos, and S. Carpendale, Eds., *Data-Driven Storytelling*. Boca Raton, FL, USA: A K Peters/CRC Press, 2018.
- [6] B. Bach *et al.*, "Narrative design patterns for data-driven storytelling," in *Data-Driven Storytelling*, N. H. Riche *et al.*, Eds. Boca Raton, FL, USA: A K Peters/CRC Press, 2018, pp. 107–133.
- [7] B. Lee, N. H. Riche, P. Isenberg, and S. Carpendale, "More than telling a story: Transforming data into visually shared stories," *IEEE Comput. Graph. Appl.*, vol. 35, no. 5, pp. 84–90, 2015.
- [8] F. Amini, N. H. Riche, B. Lee, C. Hurter, and P. Irani, "Understanding data videos: Looking at narrative visualization through the cinematography lens," in *Proc. CHI*, 2015, pp. 1459–1468.
- [9] H. Shao, R. Martinez-Maldonado, V. Echeverria, L. Yan, and D. Gasevic, "Data storytelling in data visualisation: Does it enhance the efficiency and effectiveness of information retrieval and insights comprehension?," in *Proc. CHI*, 2024, pp. 1–21.
- [10] C. N. Knaflic, *Storytelling with Data: A Data Visualization Guide for Business Professionals*. Hoboken, NJ, USA: Wiley, 2015. 著者ブログ "the 3-minute story"（2014）, "what's the Big Idea?"（2014）, "lead with story"（2014）, "the structure(s) of story." [Online]. Available: https://www.storytellingwithdata.com/blog （2026-12-03 閲覧）
- [11] A. Esselman, "should I begin or end with my recommendation?," Storytelling with Data. [Online]. Available: https://www.storytellingwithdata.com/blog/should-i-begin-or-end-with-my-recommendation （2026-12-03 閲覧）
- [12] B. Dykes, *Effective Data Storytelling: How to Drive Change with Data, Narrative and Visuals*. Hoboken, NJ, USA: Wiley, 2019.
- [13] B. Minto, *The Minto Pyramid Principle: Logic in Writing, Thinking and Problem Solving*. London, U.K.: Minto Books International, 1996. [Online]. Available: https://www.barbaraminto.com/ （2026-12-03 閲覧）
- [14] J. K. Garner and M. P. Alley, "How the design of presentation slides affects audience comprehension: A case for the assertion–evidence approach," *Int. J. Eng. Educ.*, vol. 29, no. 6, pp. 1564–1579, 2013.
- [15] P. Perelman, "Good business communication demands a 3-act story structure," Duarte, Aug. 2, 2024. [Online]. Available: https://www.duarte.com/blog/business-communication-demands-3-act-story-structure/ （2026-12-03 閲覧）／N. Duarte, *Resonate*. Hoboken, NJ, USA: Wiley, 2010（本文未確認）／N. Duarte, *DataStory*. Oakton, VA, USA: Ideapress, 2019（本文未確認）
- [16] L. B. Sollaci and M. G. Pereira, "The introduction, methods, results, and discussion (IMRAD) structure: A fifty-year survey," *J. Med. Libr. Assoc.*, vol. 92, no. 3, pp. 364–371, 2004.
- [17] International Committee of Medical Journal Editors, "Preparing a manuscript for submission to a medical journal," ICMJE Recommendations. [Online]. Available: https://www.icmje.org/recommendations/browse/manuscript-preparation/preparing-for-submission.html （2026-12-03 閲覧）
- [18] 阿部重夫, 「論文の書き方と発表の仕方」, 電気学会論文誌C, vol. 125, no. 1, pp. 1–6, 2005.
- [19] 木下是雄, 『理科系の作文技術』, 中公新書 624. 東京: 中央公論社, 1981.（内容は 鈴木孝明, 「理科系の作文技術」講義資料, 群馬大学, https://mems.mst.st.gunma-u.ac.jp/lecture/monodzukuri_13.pdf で確認）
- [20] 阿倍博信, 「査読付き論文を書くには」, 情報処理学会第84回全国大会 論文必勝法, 2022年3月. [Online]. Available: https://www.ipsj.or.jp/journal/info/nh6cpr0000000bo3-att/20220304_1.pdf （2026-12-03 閲覧）
- [21] L. Yang *et al.*, "A design space for applying the Freytag's pyramid structure to data stories," *IEEE Trans. Vis. Comput. Graph.*, vol. 28, no. 1, pp. 922–932, 2022.
- [22] Z. Wang, S. Wang, M. Farinella, D. Murray-Rust, N. H. Riche, and B. Bach, "Comparing effectiveness and engagement of data comics and infographics," in *Proc. CHI*, 2019, pp. 1–12.
- [23] C. Tong *et al.*, "Storytelling and visualization: An extended survey," *Information*, vol. 9, no. 3, p. 65, 2018.
- [24] B. Bach *et al.*, "Dashboard design patterns," *IEEE Trans. Vis. Comput. Graph.*, 2023, doi:10.1109/TVCG.2022.3209448.
