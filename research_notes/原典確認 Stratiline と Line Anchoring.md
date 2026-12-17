# 原典確認：Stratiline と Line Anchoring（2026-12-03）

卒研の「anchor（前の表示に配置を寄せる項）」の新規性に関わる2件。どちらも本文はまだ読めていない。

## Stratiline

- 書誌：Mingdong Zhang, Li Chen, Junhai Yong. "Stratiline: A visualization system based on stratified storyline." Computers & Graphics 127, 104166, 2025. doi:10.1016/j.cag.2025.104166（Crossref・Semantic Scholar で確認。オンライン公開 2025-01-18）
- プレプリント：SSRN 4835629（doi:10.2139/ssrn.4835629）。SSRN・ScienceDirect ともに自動取得は拒否された。要旨は Crossref・Semantic Scholar・OpenAlex に未登録。
- 本文の入手先：大学の購読（ScienceDirect）か、SSRN をブラウザで開く。

### サーベイ（Di Bartolomeo et al., "The Story(line) So Far", CGF 2026）に書かれていること

本文から抜き出した記述（[ZCY25] が Stratiline）：

- 安定性：「Finally, stability objectives aim to preserve a reader's mental map during interactive exploration. This is achieved by minimizing the storyline's layout changes when filters or selections are changed [ZCY25].」最適化目的の表で Stability は Stratiline の1件だけ。
- レイアウト手法：場所を中心にした Storyline。人物と場所に重要度（significance score）を付ける。人物の重要度は相互作用に出る回数、場所の重要度は重要な人物がその場所で相互作用する回数。場所の縦の順は1次元の尺度構成（MDS）で決め、類似度は人物が場所を移動する回数を重要度で重み付けしたもの。人物の全体順を計算して相互作用の中を並べ、最後に layered sweep（重心法の変種を場所の中の並べ替えに使う）で交差を減らす。手法の分類は「Layered Sweep」と「MDS」。
- 場所の階層：「Trees and tables are further used to provide an overview and support exploration of location hierarchies and metadata [QC16, LCZ17, ZCY25].」木や表で場所の階層を概観・探索できる。
- その他：人物の名前ラベルを利用者が手で動かせる。評価は事例研究と実行時間で、レイアウトの改良を段階的に見せて定性的に議論している。データは映画・小説と移動データ。用語では人物を「Actor」、相互作用を「Scene」と呼ぶ。

### 卒研との違い（サーベイの記述からの見立て。本文で確かめる）

- 再レイアウトのきっかけ：Stratiline は「絞り込み・選択の変更」。卒研は「場所の階層の粒度の切り替え」。
- 配置の決め方：Stratiline は重要度と MDS で場所の順を決め、layered sweep で整える。卒研は StoryFlow（関係木の順序付け＋二次計画）に、前の表示の順序と y への anchor 項を足す。
- 場所の階層：Stratiline は木や表で階層を「探索」できるが、粒度を切り替えて Storyline 自体のセッションを作り直すかは不明。ここが一番重なりうる点で、本文で確認が要る。

## Line Anchoring of Line in Storyline Visualization（OSF 6ak9p）

- 種類：OSF の公開プロジェクト（事前登録でもプレプリントでもない）。作成 2025-02-07、最終更新 2025-03-16。説明文はタイトルと同じで、ファイルは osfstorage のフォルダだけ（中身は未確認）。
- 参加者（9人）：Tom Baumgartl、Daniel Braun、Max Sondag、Tatiana von Landesberger、Silvia Miksch、Daniel W. Archambault、Velitchko Filipov、Alessio Arleo、Jie Yu。
- 「anchoring」が何を指すか（線を固定するのか、読みやすさの実験か）はどこにも書かれていない。2026年のサーベイにも、この研究への言及や「anchor」の語は見当たらない。
- 見立て：参加者に可視化の評価実験の研究者が多いので、ユーザ実験の準備用プロジェクトの可能性がある。卒研の anchor（最適化の項）と同じ意味かは分からない。

## 次にやること

1. Stratiline の本文を大学の購読で読み、安定性の目的関数（何をどれだけ近づけるか）と、場所の階層を切り替えたときの扱いを確かめる。
2. Line Anchoring は、指導教員に心当たりを聞く。必要なら Filipov か Sondag の最近の論文（2025〜2026年の EuroVis・VIS）で「line anchoring」を探す。

## 出典

- Crossref：https://api.crossref.org/works/10.1016/j.cag.2025.104166
- Semantic Scholar：https://api.semanticscholar.org/graph/v1/paper/DOI:10.1016/j.cag.2025.104166
- サーベイ PDF：https://www.cg.tuwien.ac.at/research/publications/2026/di_bartolomeo-2026-tss/di_bartolomeo-2026-tss-paper.pdf
- OSF API：https://api.osf.io/v2/nodes/6ak9p/
