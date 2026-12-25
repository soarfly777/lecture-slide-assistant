# 誤り検出の比較(2モデル): GitとGitHubの使い方

- 出力日: 2026-12-25
- 同じ誤り注入の事例(output/evalset_<題材ID>.json)を、2つのモデルで判定。本ファイルは件数のみを含む
- 事例数: 30 組 / 再判定のLLM呼び出し回数: 10

| モデル | 再現率 | 不支持のみの再現率 | 誤検出率 | 不支持のみの誤検出率 |
|---|---|---|---|---|
| gemini-3.6-flash | 29/30 (96.7%) | 27/30 (90.0%) | 4/30 (13.3%) | 0/30 (0.0%) |
| gemini-3.1-flash-lite | 29/30 (96.7%) | 26/30 (86.7%) | 6/30 (20.0%) | 0/30 (0.0%) |

- gemini-3.6-flash は検出したが、gemini-3.1-flash-lite は見逃した誤り: 0 件
- gemini-3.1-flash-lite だけが検出した誤り: 0 件
- 種類別の再現率 command: gemini-3.6-flash 18/18・gemini-3.1-flash-lite 18/18
- 種類別の再現率 number: gemini-3.6-flash 1/1・gemini-3.1-flash-lite 1/1
- 種類別の再現率 other: gemini-3.6-flash 10/11・gemini-3.1-flash-lite 10/11
