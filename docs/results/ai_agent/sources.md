# 出典一覧: AIエージェント

- 出力日: 2026-12-13
- 本ファイルは出典のメタデータと言い換えた要点のみを含み、情報源の本文は含まない

## 集計

- 出典数: 7
- 一次情報の割合: 7/7 (100%)
- 鮮度: ok 1 / stale 2 / unknown 4 / archived_version 0
- 指示らしい文面を検出した出典: 0

## 一覧

| ID | タイトル | URL | 種別 | 鮮度 | 内容の日付 | 取得日時 | 関連度 | 注意 |
|---|---|---|---|---|---|---|---|---|
| S0baffed4 | [2210.03629] ReAct: Synergizing Reasoning and Acting in Language Models | https://arxiv.org/abs/2210.03629 | primary | unknown | 2022/10/06 | 2026-12-13T00:29:46+00:00 | 5 | 日付不明のため講師が確認 |
| S814d74c0 | Dive into Claude Code: The Design Space of Today’s and Future AI Agent Systems | https://arxiv.org/html/2604.14228v1 | primary | unknown | - | 2026-12-13T01:09:59+00:00 | 5 | 日付不明のため講師が確認 |
| S8010cd56 | How can I use function calling with response format (structured output feature) for final response? - Feedback - OpenAI Developer Community | https://community.openai.com/t/how-can-i-use-function-calling-with-response-format-structured-output-feature-for-final-response/965784 | primary | stale | 2024-10-03T10:45:41+00:00 | 2026-12-13T01:10:07+00:00 | 5 | 1年以上前の情報 |
| S27569f90 | Building Reliable Agents with Memory and Compaction | https://developers.openai.com/cookbook/examples/agents_sdk/building_reliable_agents_memory_compaction | primary | unknown | - | 2026-12-13T00:30:04+00:00 | 5 | 日付不明のため講師が確認 |
| Se3db65cd | Context Engineering for Personalization - State Management with Long-Term Memory Notes | https://developers.openai.com/cookbook/examples/agents_sdk/context_personalization | primary | unknown | - | 2026-12-13T01:10:02+00:00 | 5 | 日付不明のため講師が確認 |
| S9bc150ba | Introducing Structured Outputs in the API \| OpenAI | https://openai.com/index/introducing-structured-outputs-in-the-api/ | primary | stale | 2024-08-06 | 2026-12-13T00:53:11+00:00 | 5 | 1年以上前の情報 |
| Sdeb334f0 | Building effective AI agents \ Anthropic | https://www.anthropic.com/research/building-effective-agents | primary | ok | 2024-12-19T00:00:00.000Z | 2026-12-13T00:30:16+00:00 | 5 | - |

## 要点(言い換え)

### S0baffed4 [2210.03629] ReAct: Synergizing Reasoning and Acting in Language Models

- ReActは、大規模言語モデルにおいて推論（Reasoning）と行動（Acting）を交互に行う手法である。
- 推論プロセスにより、モデルは行動計画の立案や修正、例外処理を適切に行うことができる。
- 外部ツール（Wikipedia API等）と連携することで、情報の収集や事実確認が可能になる。
- 推論と行動を組み合わせることで、単なる推論のみの手法に比べ、ハルシネーションやエラーの伝播を抑制できる。
- 意思決定タスクにおいて、従来の強化学習や模倣学習の手法を上回る成果を上げている。
- 推論の過程を明示することで、モデルの判断プロセスが人間にとって解釈しやすくなる。

### S814d74c0 Dive into Claude Code: The Design Space of Today’s and Future AI Agent Systems

- Claude Codeの核心は、モデルの呼び出し、ツール実行、結果の評価を繰り返すwhileループ構造である。
- システムは「deny-first（拒否優先）」の権限管理と、複数の安全層を重ねる防御手法を採用している。
- コンテキストウィンドウの制約に対し、5段階の圧縮パイプラインを用いて効率的なメモリ管理を行っている。
- モデルはツール使用プロトコルを通じてのみ外部と対話し、推論と実行環境を分離することで安全性を確保している。
- 拡張機能としてMCP、プラグイン、スキル、フックを備え、柔軟なツール統合と機能拡張を実現している。
- タスク完了までループを継続する停止条件を持ち、人間による承認や介入を前提とした設計となっている。

### S8010cd56 How can I use function calling with response format (structured output feature) for final response? - Feedback - OpenAI Developer Community

- AIエージェント開発において、ツール呼び出しと構造化出力（response_format）を同時に利用する際の技術的課題が議論されている。
- 現状、ツール呼び出しと構造化出力を直接併用することは難しく、構造化出力を模したツールを定義して最終回答として呼び出させる回避策が提案されている。
- ツール呼び出しが完了したタイミングを判断し、その後に構造化出力用のパラメータを適用して再リクエストを行う手法が検討されている。
- Pydanticモデルをツールとして定義し、関数呼び出しの結果として構造化データを受け取る手法が有効な解決策の一つとして示されている。
- ツール定義においてstrictモードを有効にすることで、ツール呼び出しの精度が向上し、エージェントの動作安定に寄与する可能性がある。
- エージェントの反復的なプロセスにおいて、最終的な回答を特定のスキーマに適合させることは、データ収集や後続処理の自動化に重要である。

### S27569f90 Building Reliable Agents with Memory and Compaction

- AIエージェントの信頼性を高めるため、コンテキストの圧縮（Compaction）とメモリ（Memory）の活用が推奨される。
- コンテキスト圧縮は、長時間の会話において必要な状態を保持しつつ、コンテキストサイズを削減する。
- メモリ機能は、過去の実行から得られたワークフローの教訓を将来のタスクに再利用するために使用される。
- エージェントはサンドボックス環境でファイルシステムやシェルツールを使い、証拠の調査や成果物の作成を行う。
- 構造化されたマニフェストファイルを用いることで、エージェントは効率的にドキュメントを管理・参照できる。
- 最終的な成果物（メモなど）は、推論結果を保持しつつ、根拠となる証拠を明示する役割を果たす。

### Se3db65cd Context Engineering for Personalization - State Management with Long-Term Memory Notes

- AIエージェントのパーソナライズには、状態管理と長期記憶の統合が不可欠である。
- 状態ベースのメモリは、構造化されたプロファイルと非構造化のメモを組み合わせることで、一貫した推論を可能にする。
- メモリはユーザーレベル（グローバル）とセッションレベルに分け、必要に応じて情報を昇格・統合する。
- メモリの蒸留（抽出）と統合（整理・重複排除）のプロセスにより、エージェントの記憶を最新かつ正確に保つ。
- コンテキストのトリミング時にも重要なメモリを再注入することで、長期的な一貫性を維持する。
- メモリ設計は、人間がタスク遂行時に保持する情報に基づき、タスクの関連性を重視して構築する。

### S9bc150ba Introducing Structured Outputs in the API \| OpenAI

- OpenAIはAPIにおいて、モデルの出力を指定したJSONスキーマに厳密に適合させる「Structured Outputs」機能を導入した。
- この機能は、制約付きデコーディング（constrained decoding）技術を用いて、モデルが生成するトークンをスキーマに従うもののみに制限することで100%の信頼性を実現する。
- JSONスキーマを文脈自由文法（CFG）に変換し、推論エンジンが生成過程で有効なトークンのみを選択するように制御する。
- ツール呼び出し（Function calling）や、新しいresponse_formatパラメータを通じて利用可能であり、複雑なネスト構造や再帰的なスキーマにも対応する。
- モデルが安全でないリクエストを拒否した場合や、最大トークン数などの停止条件に達した場合には、スキーマに適合しない可能性がある。
- 初回リクエスト時にはスキーマの事前処理による遅延が発生するが、以降はキャッシュにより高速に動作する。

### Sdeb334f0 Building effective AI agents \ Anthropic

- AIエージェントはLLMが自律的にプロセスやツール利用を制御するシステムであり、固定的なワークフローとは区別される。
- エージェントは環境からのフィードバックをループ内で処理し、ツールを使用してタスクを遂行する。
- 複雑なタスクには、ループ構造や停止条件（最大反復回数など）を設けて制御を維持することが重要である。
- ツール利用においては、モデルが扱いやすい形式の定義や、明確なドキュメント作成といった「エージェント・コンピュータ・インターフェース（ACI）」の設計が不可欠である。
- エージェントの設計には、メモリや検索機能などの拡張を組み合わせ、必要に応じて段階的に複雑さを増すアプローチが推奨される。
- 開発者は、抽象化層の多いフレームワークに頼りすぎず、LLM APIを直接活用してシンプルに構築することが望ましい。
