# storyline_b4

複数の粒度（地方・都道府県・市区町村）で同じ人の移動を描く Storyline について、粒度を切り替えても場所の位置が変わらない配置を研究するリポジトリである。

## 公開ページ

| ページ | 内容 |
|---|---|
| [本編](https://on6848.github.io/storyline_b4/sotsuken/) | 提案手法の説明と、3 つのデータの図 |
| [比較ページ](https://on6848.github.io/storyline_b4/sotsuken/gallery.html) | 合成データ 73 個について、各手法の図と数値を並べる |
| [スライド](https://on6848.github.io/storyline_b4/sotsuken/slides/) | 課題、先行研究、提案手法、結果のまとめ（1920×1080） |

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

## 課題：粒度を切り替えると、同じ場所の y 座標が変わる

location tree は、粗い粒度の場所ほど親ノード、細かい粒度の場所ほど子ノードに持つ木構造である（例：国 → 地方 → 都道府県 → 市区町村 → 施設）。同じ移動をこの木の段ごとの粒度で描くと、StoryFlow は粒度ごとに別々に配置する。そのため、同じ地方の線の y 座標が、粒度を切り替えるたびに変わる。

![StoryFlow による市区町村・都道府県・地方の 3 つの図。図の間の色の帯は、同じ地方の線が占める上下の範囲を結び、帯が傾いて重なる](docs/img/problem.png)

*図 2　StoryFlow による 3 つの粒度の図（10 人・8 時刻）。図の間の色の帯が傾いて重なるのは、同じ地方の位置が粒度で変わるためである。*

y 座標を場所ごとに固定する既存手法（Arendt と Pirrung 2017）でも、粒度ごとに別々に配置するため、粒度を変えると場所の上下の順番が入れ替わる。また、過去にいた場所に戻ってきた人の y 座標が、前にいたときと変わる。

## 提案手法：場所ごとの入れ子の区間を、全時刻・全粒度で固定する

- location tree の各場所に、y 軸上の区間を 1 つ割り当てる。親ノードの区間は、子ノードの区間を全て含む。
- どの時刻、どの粒度の図でも、その場所の線を同じ区間の中に置く。そのため、粒度を切り替えても場所の位置が変わらない。
- 場所と線の上下の順番は整数計画で決め、3 つの粒度の交差数の合計を最小にする。y 座標は線形計画で決め、wiggle、縦幅、過去にいた場所に戻ってきた人の y 座標のずれの順に小さくする。
- 線の間隔（d_in、d_out）は StoryFlow と同じ値を使い、提案する部分以外は既存手法にそろえる。

結果の図と数値は、公開ページを参照のこと。

## ローカルで見る

```bash
git clone https://github.com/on6848/storyline_b4.git
cd storyline_b4
git checkout gh-pages
python3 -m http.server 8000
# ブラウザで http://localhost:8000/sotsuken/ を開く
```

`file://` で直接開くと、ブラウザの制限によりデータの読み込みに失敗する場合がある。

## ブランチの構成

- `main`：D3.js による Storyline の描画のコード。StoryFlow を D3.js で実装した storyflow-d3 のコードを元に改変したものである（下の「権利」を参照）。
- `gh-pages`：公開ページ。`sotsuken/` に本編、比較ページ、スライドがある。

## 参考文献

- S. Liu, Y. Wu, E. Wei, M. Liu, and Y. Liu, "StoryFlow: Tracking the evolution of stories," *IEEE Trans. Vis. Comput. Graph.*, vol. 19, no. 12, pp. 2436–2445, 2013.
- M. Ogawa and K.-L. Ma, "Software evolution storylines," in *Proc. ACM SOFTVIS*, 2010, pp. 35–42.
- Y. Tanahashi and K.-L. Ma, "Design considerations for optimizing storyline visualizations," *IEEE Trans. Vis. Comput. Graph.*, vol. 18, no. 12, pp. 2679–2688, 2012.
- D. Arendt and M. Pirrung, "The 'y' of it matters, even for storyline visualization," in *Proc. IEEE VAST*, 2017, pp. 81–91.

## 権利

このリポジトリは `LICENSE`（GNU GPL v3）の条件に従う。元にした storyflow-d3 のコードに由来する部分には、元の作者の権利が残る。StoryFlow の論文と外部のデータを使うときは、それぞれの出典を明示すること。
