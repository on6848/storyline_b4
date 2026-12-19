# 他者の著作物と権利の一覧

公開用のブランチ gh-pages に含まれる、自分以外が権利を持つコード・文書・図・データの一覧である。ライセンスの全文は `licenses/` にある。

## コード

| 対象 | 場所 | 権利者 | ライセンス | 全文 |
|---|---|---|---|---|
| storyflow-d3（元にしたコード。2015 年の授業の課題） | リポジトリ全体の元。2015 年のコミット | Sorin Davidoi、Andreea Muscalagiu。公開元は https://github.com/ksh-zimuzu/storyflow-d3 | GNU GPL v3 | `LICENSE` |
| D3.js v3.5.5 | `lib/d3.v3.js`、`maker/lib/d3.v3.js` | Michael Bostock | BSD 3 条項 | `licenses/d3-BSD-3-Clause.txt` |
| jQuery UI 1.11.4 | `lib/jquery-ui-1.11.4/`、`lib/jquery-ui-themes-1.11.4/` | jQuery Foundation and other contributors | MIT | `licenses/jquery-ui-MIT.txt` |
| jQuery（jQuery UI に同梱） | `lib/jquery-ui-1.11.4/external/jquery/jquery.js`、`maker/lib/jquery-ui-1.11.4/external/jquery/jquery.js` | jQuery Foundation and other contributors | MIT | `licenses/jquery-ui-MIT.txt`（同じ権利者・同じ条件） |
| jquery.sumoselect 2.1.0 | `lib/jquery.sumoselect/` | Hemant Negi | MIT（元のリポジトリに LICENSE はなく、package.json の宣言による） | `licenses/jquery.sumoselect-MIT.txt` |
| OSQP | `lib/osqp/`、`maker/lib/osqp/`（OSQP を Emscripten で wasm にビルドしたもの） | Bartolomeo Stellato、Goran Banjac ほか OSQP の作者 | Apache 2.0 | `licenses/osqp-Apache-2.0.txt` |
| emsdk | サブモジュール `emsdk/`（ビルドにだけ使う） | Emscripten authors | MIT | `licenses/emsdk-MIT.txt` |

- `lib/osqp/osqp_wasm.c` は、OSQP を呼ぶために自分で書いたコードである。
- 2026 年以降に足したコード（`lib/storyline_order.js`、`scripts/`、`storyline_*.html` など）は自分のコードで、`LICENSE`（GPL v3）で公開する。
- storyflow-d3 に由来するファイルを改変したことは、git の履歴で確かめられる。

## 文書・図

| 対象 | 場所 | 権利者 | 扱い |
|---|---|---|---|
| storyflow-d3 の作者のレポートと発表資料（2015 年） | `report/report.tex`、`report/report.pdf`、`report/StoryFlow - Final Presentation.pdf`、`report/before.jpg`、`report/after_*.{png,jpg}`、`report/iterations_*.png` | Sorin Davidoi、Andreea Muscalagiu | 元のリポジトリの一部として GPL v3 で配布されたものを、そのまま保管している |
| xkcd「Movie Narrative Charts」 | `report/movie_narrative_chart*.png` | Randall Munroe（https://xkcd.com/657/） | CC BY-NC 2.5。非営利で、出典を明示して使う |
| `report/jurassic_park.png` | `report/` | 未確認（元の作者のレポートが使った図） | 出典を確かめるまで、新しい資料には使わない |
| 卒業論文 | `report/paper.pdf` | 自分 | — |

### 卒業研究のスライドに載せた論文の図（`sotsuken/slides/`）

| 図 | 出典 | 扱い |
|---|---|---|
| `reda_fig3.png` | K. Reda ほか, "Visualizing the evolution of community structures in dynamic social networks," *Comput. Graph. Forum*, vol. 30, no. 3, 2011, Fig. 3 | 著作権法第 32 条の引用として、スライドの説明に必要な範囲で載せ、図の下に出典を示している |
| `post_fig2.png` | T. Post ほか, "Visually guided flow tracking in software-defined networking," *Proc. IEEE VizSec*, 2016, Fig. 2 | 同上 |
| `sven_demo.png` | pnnl/sven（Battelle Memorial Institute、BSD ライセンス）を著者のデータで動かした画面を、自分で撮影したもの | 図の下に出典を示している |

- そのほかの `sotsuken/` の図・スライド・コードは自分で作ったものである。Stratiline の図は、ウォーターマークのある論文の図を使わず、自分で描いた模式図にした。

## データ

| 対象 | 場所 | 出典 | 扱い |
|---|---|---|---|
| 地名の緯度・経度（505 件） | `dataset/geocode_cache.json` | 433 件は国土地理院の住所検索 API、72 件は OpenStreetMap の Nominatim | 使うときは「国土地理院」と「© OpenStreetMap contributors（ODbL）」を出典として明示する |
| 作家の居住地などの年表 | `dataset/benchmark/`、`dataset/deep_raw/`、`dataset/bungo_*.json` | 公開されている伝記の事実を、自分と LLM（Gemini）でまとめたもの | 事実の記録であり、特定の文章の写しではない |
| 合成データ | `dataset/*_sessions*.json`、`sotsuken/dataset/` | 自分で生成 | — |
