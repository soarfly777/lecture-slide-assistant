# 誤り検出の比較(2モデル): AIエージェント

- 出力日: 2026-12-25
- 同じ誤り注入の事例(output/evalset_<題材ID>.json)を、2つのモデルで判定。本ファイルは件数のみを含む
- 事例数: 17 組 / 再判定のLLM呼び出し回数: 8

| モデル | 再現率 | 不支持のみの再現率 | 誤検出率 | 不支持のみの誤検出率 |
|---|---|---|---|---|
| gemini-3.6-flash | 17/17 (100.0%) | 16/17 (94.1%) | 0/17 (0.0%) | 0/17 (0.0%) |
| gemini-3.1-flash-lite | 15/17 (88.2%) | 13/17 (76.5%) | 0/17 (0.0%) | 0/17 (0.0%) |

- gemini-3.6-flash は検出したが、gemini-3.1-flash-lite は見逃した誤り: 2 件
- gemini-3.1-flash-lite だけが検出した誤り: 0 件
- 種類別の再現率 number: gemini-3.6-flash 7/7・gemini-3.1-flash-lite 6/7
- 種類別の再現率 other: gemini-3.6-flash 5/5・gemini-3.1-flash-lite 5/5
- 種類別の再現率 spec: gemini-3.6-flash 5/5・gemini-3.1-flash-lite 4/5
