# 出典一覧: AIエージェント

- 出力日: 2026-12-19
- 本ファイルは出典のメタデータと言い換えた要点のみを含み、情報源の本文は含まない
- 鮮度の判定: 公開日・内容の日付・更新日(metaのみ)のうち最も新しい日から365日以内なら ok、超えれば stale、日付がなければ unknown

## 集計

- 出典数: 11
- 一次情報の割合: 11/11 (100%)
- 鮮度: ok 4 / stale 2 / unknown 5 / archived_version 0
- 指示らしい文面を検出した出典: 2

## 一覧

| ID | タイトル | URL | 種別 | 鮮度 | 公開日 | 更新日 | 判定の基準日 | 取得日時(UTC) | 関連度 | 注意 |
|---|---|---|---|---|---|---|---|---|---|---|
| S0ccb91dd | Function calling with the Gemini API | https://aistudio.google.com/docs/function-calling.md | primary | unknown | - | - | - | 2026-12-19T07:26:19+00:00 | 4 | 日付不明のため講師が確認、agent_directed_text |
| S02acda6d | Structured outputs | https://aistudio.google.com/docs/structured-output.md | primary | unknown | - | - | - | 2026-12-19T07:26:23+00:00 | 3 | 日付不明のため講師が確認、agent_directed_text |
| S0baffed4 | [2210.03629] ReAct: Synergizing Reasoning and Acting in Language Models | https://arxiv.org/abs/2210.03629 | primary | stale | 2022/10/06 | - | 2022-10-06 | 2026-12-19T07:26:32+00:00 | 5 | 1年以上前の情報 |
| S814d74c0 | Dive into Claude Code: The Design Space of Today’s and Future AI Agent Systems | https://arxiv.org/html/2604.14228v1 | primary | ok | 2026-04 | - | 2026-04-01 | 2026-12-19T07:26:34+00:00 | 5 | 公開日は年月のみ(arXiv IDから推定) |
| S0c7e6f81 | Grounding Agent Memory: Environment-Probing Curation for Enterprise Agents | https://arxiv.org/html/2609.11060v1 | primary | ok | 2026-09 | - | 2026-09-01 | 2026-12-19T07:26:37+00:00 | 5 | 公開日は年月のみ(arXiv IDから推定) |
| S27569f90 | Building Reliable Agents with Memory and Compaction | https://developers.openai.com/cookbook/examples/agents_sdk/building_reliable_agents_memory_compaction | primary | unknown | - | - | - | 2026-12-19T07:26:35+00:00 | 5 | 日付不明のため講師が確認 |
| Se3db65cd | Context Engineering for Personalization - State Management with Long-Term Memory Notes | https://developers.openai.com/cookbook/examples/agents_sdk/context_personalization | primary | unknown | - | - | - | 2026-12-19T07:26:37+00:00 | 5 | 日付不明のため講師が確認 |
| Se9560889 | What is the Model Context Protocol (MCP)? - Model Context Protocol | https://modelcontextprotocol.io/docs/2026-07-28/getting-started/intro | primary | ok | 2026-11-24 | - | 2026-11-24 | 2026-12-19T07:26:28+00:00 | 3 | - |
| S0072654d | A Practical Guide to Building AI Agents \| OpenAI | https://openai.com/business/guides-and-resources/a-practical-guide-to-building-ai-agents/ | primary | unknown | - | - | - | 2026-12-19T07:26:14+00:00 | 5 | 日付不明のため講師が確認 |
| S9bc150ba | Introducing Structured Outputs in the API \| OpenAI | https://openai.com/index/introducing-structured-outputs-in-the-api/ | primary | stale | 2024-08-06 | - | 2024-08-06 | 2026-12-19T07:26:44+00:00 | 5 | 1年以上前の情報 |
| Sdeb334f0 | Building effective AI agents \ Anthropic | https://www.anthropic.com/research/building-effective-agents | primary | ok | 2024-12-19 | 2026-10-09 | 2026-10-09 | 2026-12-19T07:26:12+00:00 | 5 | 公開は1年以上前(更新日メタで ok と判定。講師が確認) |

## 要点(言い換え)

### S0ccb91dd Function calling with the Gemini API

- Gemini APIの関数呼び出し機能により、モデルが外部ツールやAPIと連携して実世界のアクションを実行可能になる。
- モデルはユーザーの要求を解析し、構造化された引数を出力することで、外部システムでの処理をトリガーする。
- 関数呼び出しのプロセスには、宣言の定義、モデルへの送信、アプリケーション側での実行、結果のモデルへのフィードバックが含まれる。
- モデル自体は関数を実行せず、アプリケーション側で関数名と引数を抽出して実行する必要がある。
- 単一ターンでの並列呼び出しや、複数ターンにわたる逐次的な関数呼び出し（コンポジション）をサポートしている。
- 会議のスケジュール設定、外部情報の取得、グラフ生成など、多様なユースケースに対応可能である。

### S02acda6d Structured outputs

- GeminiモデルはJSONスキーマを指定することで、予測可能で型安全な構造化出力を生成できる。
- 構造化出力は、テキストからのデータ抽出、分類、およびエージェントのツール利用における入力生成に有効である。
- Google GenAI SDKでは、PythonのPydanticやJavaScriptのZodを使用してスキーマを定義できる。
- REST APIや各言語のSDKを通じて、複雑なネスト構造や条件付きスキーマ（anyOfなど）をモデルに適用可能である。
- 構造化出力を用いることで、非構造化データから特定の情報を正確に抽出・変換できる。
- 特定の決定や分類タスクには、Gemini Decision 2モデルとDecisions APIの利用が推奨される。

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

### S0c7e6f81 Grounding Agent Memory: Environment-Probing Curation for Enterprise Agents

- AIエージェントの長期的な学習において、過去のタスクの軌跡のみに基づくメモリ管理は、誤った情報の保持や環境変化への対応不足を招く。
- 「環境プローブ（Environment-probing）」という手法を導入し、タスク終了後にキュレーターエージェントが読み取り専用ツールで環境を検証することで、メモリの精度を向上させる。
- この手法は既存のタスクエージェントやメモリ構造を変更せず、追加の学習も不要なため、既存のエンタープライズ向けエージェント基盤に容易に統合可能である。
- 実験の結果、環境プローブを導入したメモリ管理は、タスクの成功率を高めつつ、タスクエージェントのツール呼び出し回数やコストを削減することに成功した。
- メモリは、タスク実行時のコンテキストを肥大化させることなく、スキーマや手順などの再利用可能な知識を効率的に保持・更新できる。
- 環境変化（ドリフト）が発生する環境下でも、プローブによる検証を行うことで、古い知識を最新の状態に更新し、エージェントの性能低下を防ぐことができる。

### S27569f90 Building Reliable Agents with Memory and Compaction

- AIエージェントの信頼性を高めるために、メモリとコンパクション（圧縮）という2つの主要なプリミティブが活用される。
- コンパクションは、長時間の会話においてコンテキストウィンドウを効率的に管理し、必要な状態を維持するために使用される。
- メモリは、過去の実行から得られたワークフローの教訓やパターンを蓄積し、将来のタスク実行に再利用することを可能にする。
- エージェントはサンドボックス環境で動作し、ファイルシステムやシェルツールを通じて証拠の調査や成果物の作成を行う。
- 調査結果の信頼性を担保するため、エージェントは推測を避け、証拠に基づいた引用を含む構造化されたメモを作成する。
- メモリとコンパクションは、調査の結論そのものではなく、作業状態の維持やプロセス改善のために使い分ける必要がある。

### Se3db65cd Context Engineering for Personalization - State Management with Long-Term Memory Notes

- AIエージェントのパーソナライズには、モデルの作業メモリを管理するコンテキストエンジニアリングが重要である。
- RunContextWrapperを使用して、セッション間で永続化される構造化された状態オブジェクトを定義できる。
- メモリは、恒久的な「グローバルメモリ」と一時的な「セッションメモリ」に分けて管理することで効率化する。
- 状態ベースのメモリは、検索ベースよりも一貫性のある推論や矛盾の解決に適している。
- メモリのライフサイクルは、実行中の抽出（蒸留）、終了後の統合（コンソリデーション）、開始時の注入というプロセスで行う。
- 不要な情報の削除（忘却）や重複排除を適切に行うことで、メモリの肥大化と品質低下を防ぐ必要がある。

### Se9560889 What is the Model Context Protocol (MCP)? - Model Context Protocol

- MCP（Model Context Protocol）は、AIアプリケーションと外部システムを接続するためのオープンソースの標準規格である。
- USB-Cのように、AIがデータソースやツールへ接続するための標準化されたインターフェースを提供する。
- AIエージェントがカレンダーやデータベース、開発ツールなどの外部リソースにアクセスし、タスクを実行可能にする。
- 開発者はMCPを利用することで、AIアプリケーションやエージェントの統合にかかる複雑さと開発時間を削減できる。
- ClaudeやChatGPT、Visual Studio Codeなど、幅広いAIクライアントや開発ツールがMCPをサポートしている。
- MCPは、AIがユーザーの代わりに情報を取得し、アクションを実行する能力を向上させることを目的としている。

### S0072654d A Practical Guide to Building AI Agents \| OpenAI

- AIエージェントは、LLMを用いてワークフローの実行を管理し、自律的に判断やツール操作を行うシステムである。
- エージェントの基本構成要素は、推論を行うモデル、外部システムと連携するツール、および行動を定義する指示である。
- エージェントの実行は通常ループ構造で管理され、特定の停止条件（ツール呼び出しや構造化出力など）に達するまで継続する。
- 複雑なタスクに対しては、単一エージェントから始め、必要に応じてマネージャー型や分散型のマルチエージェント構成へ拡張する。
- ガードレールは、入力の妥当性確認や安全性の確保のために不可欠であり、エージェントの実行と並行して機能させる。
- 高リスクな操作やエージェントがタスクを完了できない場合には、人間による介入（ヒューマン・イン・ザ・ループ）へ制御を移す仕組みが重要である。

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
