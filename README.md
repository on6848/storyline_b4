# storyline_b4

Storyline 可視化を D3.js で描くページと、自分のデータで Storyline を描く「Storyline可視化メーカー」を置いたリポジトリである。StoryFlow を D3.js で実装した storyflow-d3（2015 年）のコードを元にしている。

**公開ページとリンク**

<!-- readme-links:start -->
- サイト：[公開ページの一覧と StoryFlow のデモ](https://on6848.github.io/storyline_b4/)
- 参考資料：[StoryFlow の元の実装（storyflow-d3）の作者による発表資料（2015 年）](https://github.com/on6848/storyline_b4/blob/main/report/StoryFlow%20-%20Final%20Presentation.pdf)
<!-- readme-links:end -->

<!-- readme-links:skip https://on6848.github.io/storyline_b4/sotsuken -->

![Storyline可視化メーカーの画面：粒度・横軸・背景帯・名前・終点の切り替え](docs/img/maker.png)

## 概要

- **作ったもの**：人物ごとに場面と場所を入力して Storyline を描く「Storyline可視化メーカー」と、場所の粒度（大陸から施設まで）を切り替えて描くページ。どちらもブラウザで動く。
- **元にしたもの**：StoryFlow（Liu ほか 2013）を D3.js で実装した storyflow-d3 の描画のコード。

## 使った技術

```mermaid
flowchart LR
  data["データ<br>人物・場面・場所の JSON"] --> maker["Storyline可視化メーカー<br>D3.js（v3）"]
  maker <--> wasm["OSQP の wasm 版<br>StoryFlow の 2 次計画"]
  maker --> fig["Storyline の図<br>SVG"]
```

| 技術 | 使い道 |
|---|---|
| JavaScript・D3.js（v3） | Storyline の描画、Storyline可視化メーカー |
| OSQP | StoryFlow の 2 次計画。ブラウザ用に Emscripten で wasm にビルドした |
| GitHub Pages | メーカーとデモの公開 |

## 公開ページ

| ページ | 内容 |
|---|---|
| [Storyline可視化メーカー](https://on6848.github.io/storyline_b4/maker/) | 人物ごとに場面と場所を入れて Storyline を描く。データはブラウザ内に保存する |
| [storyflow-d3 のデモ](https://on6848.github.io/storyline_b4/) | 元にした storyflow-d3（2015 年）の描画 |

## Storyline とは

Storyline は、人を 1 本の線にして時間に沿って左から右へ描き、同じ場所で交流している人の線を隣り合わせて描く図である。人どうしの関係は、y 座標の値ではなく、線どうしの近さで表す。

![Storyline の模式図。人 A〜D の線が時刻 1→2 から 3→4 まで左から右へ走り、同じ session の線は間隔 d_in で隣り合い、違う session の線は d_out 以上離れる。B の上下の動き（wiggle）と、B と C の交差を示す](docs/img/storyline.png)

*図 1　Storyline の模式図。破線の枠は session（同じ場所で一緒にいる人の集まり）、背景の色は場所を表す。*

- **設計原則**（Ogawa と Ma 2010、Tanahashi と Ma 2012）
  1. 一緒にいる人の線は隣り合わせる。
  2. 一緒にいない人の線は隣り合わせない。
  3. 線は、他の線と合流するか分かれるときだけ上下に動く。
- **StoryFlow の約束**（Liu ほか 2013）：同じ session の線の間隔を d_in、違う session の線の間隔を d_out 以上にする。場所は背景の帯で表し、場所の階層（location tree）は帯の包含で表す。
- **配置の良さの指標**：交差数、wiggle（線の上下の動きの回数と距離）、余白。

## ローカルで見る

```bash
git clone https://github.com/on6848/storyline_b4.git
cd storyline_b4
python3 -m http.server 8000
# ブラウザで http://localhost:8000/storyline_maker.html を開く
```

`file://` で直接開くと、ブラウザの制限によりデータの読み込みに失敗する場合がある。

## ブランチの構成

- `main`：D3.js による Storyline の描画のコード。StoryFlow を D3.js で実装した storyflow-d3 のコードを元に改変したものである（下の「権利」を参照）。
- `gh-pages`：公開ページ。

## main のフォルダの構成

| 場所 | 中身 |
|---|---|
| `index_region_alpha_demo.html` | 描画エンジン。`storyline_*.html` の元になるテンプレート |
| `storyline_maker.html` | Storyline可視化メーカー（自分でデータセットを作って描く） |
| `editor.html` | 文豪データのエディタ（`editor.sh` / `editor.bat` でローカルサーバーごと起動） |
| `storyline_drilldown.html` | 場所の粒度を切り替えるドリルダウン表示（`drilldown.bat` で起動） |
| `storyline_{continent,country,region,prefecture,city,district,facility,subfacility}.html` | 粒度ごとの表示。`scripts/build_bungo_granularity.py` が生成する |
| `docs/img/` | この README の画像 |
| `dataset/` | 元データと変換済みデータ。`dataset/samples/` は小さい試験用データ |
| `lib/` | D3.js、jQuery UI、SumoSelect、OSQP（wasm）と、並べ方・派生データの JS |
| `scripts/` | ローカルサーバー、データ生成、抽出（LLM）のスクリプトと、その試験（`test_*`） |
| `report/` | StoryFlow の原論文（`paper.pdf`、Liu ほか 2013）、元の storyflow-d3 の作者の 2015 年のレポート（`report.tex` と LaTeX の中間ファイル）と発表資料（`StoryFlow - Final Presentation.pdf`）、図、調査メモ |
| `research_notes/` | 修士の研究のための調査ノート |
| `legacy/` | 卒業研究のときの実験ページ 11 件と、2025-03-08 のバックアップ |
| `osqp/`, `emsdk/` | OSQP を wasm にビルドするための外部リポジトリ（サブモジュール） |
| `licenses/` | 同梱している他者のコードのライセンス全文 |

使っているページは、ローカルサーバーと生成スクリプトがルートに置かれていることを前提にしているため、ルートに残している。卒業研究のときの実験ページは `legacy/` にある（`legacy/index.html` が基本のデモ、`legacy/index_tradeoff*.html` が重みと交差数の関係のデモ）。

## 参考文献

- S. Liu, Y. Wu, E. Wei, M. Liu, and Y. Liu, "StoryFlow: Tracking the evolution of stories," *IEEE Trans. Vis. Comput. Graph.*, vol. 19, no. 12, pp. 2436–2445, 2013.
- M. Ogawa and K.-L. Ma, "Software evolution storylines," in *Proc. ACM SOFTVIS*, 2010, pp. 35–42.
- Y. Tanahashi and K.-L. Ma, "Design considerations for optimizing storyline visualizations," *IEEE Trans. Vis. Comput. Graph.*, vol. 18, no. 12, pp. 2679–2688, 2012.
- D. Arendt and M. Pirrung, "The 'y' of it matters, even for storyline visualization," in *Proc. IEEE VAST*, 2017, pp. 81–91.

## 権利

このリポジトリには、自分のコードと他者のコードが入っている。権利者とライセンスの一覧は [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md)、ライセンスの全文は `licenses/` にある。

- リポジトリ全体は `LICENSE`（GNU GPL v3）の条件に従う。元にした storyflow-d3（Sorin Davidoi、Andreea Muscalagiu、2015 年、GPL v3）に由来する部分には、元の作者の著作権が残る。改変した部分も GPL v3 で公開する。
- 同梱しているライブラリ（D3.js、jQuery UI、SumoSelect、OSQP）は、それぞれのライセンス（BSD 3 条項、MIT、MIT、Apache 2.0）に従う。
- 論文の図・外部のデータは、各出典の権利者に権利がある。使うときは出典を明示すること。
