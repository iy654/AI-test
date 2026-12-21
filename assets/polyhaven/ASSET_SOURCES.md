# Poly Haven texture sources

The two material sets in this directory are downloaded at 1K and are licensed CC0 by Poly Haven.

| Material | Source | Maps used | License |
| --- | --- | --- | --- |
| Forest Ground 01 (`forrest_ground_01`) | https://polyhaven.com/a/forrest_ground_01 | diffuse, OpenGL normal, roughness, AO | CC0 1.0 |
| Bark Brown 02 (`bark_brown_02`) | https://polyhaven.com/a/bark_brown_02 | diffuse, OpenGL normal, roughness | CC0 1.0 |

Poly Haven's license page: https://polyhaven.com/license. The original tree shapes are generated as detailed branch and foliage meshes in `renderer3d.js`; no external tree model is bundled.

## 軽量版テクスチャ（2026-12-21〜）
ゲームは `assets/tex/`（合計約0.2MB）を読み込み、この `assets/polyhaven/` の1K画像（約5MB）は直接は読み込まない。
`assets/tex/` は `tools/gen_textures.ps1` で再生成できる（polyhaven 1Kの縮小版＋空・雲・炎・葉などの自作の白黒マスク）。
