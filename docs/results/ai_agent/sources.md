# 出典一覧: AIエージェント

- 出力日: 2026-12-20
- 本ファイルは出典のメタデータと言い換えた要点のみを含み、情報源の本文は含まない
- 鮮度の判定: 公開日・内容の日付・更新日(metaのみ)のうち最も新しい日から365日以内なら ok、超えれば stale、日付がなければ unknown

## 集計

- 出典数: 12
- 一次情報の割合: 12/12 (100%)
- 鮮度: ok 5 / stale 3 / unknown 4 / archived_version 0
- 指示らしい文面を検出した出典: 2

## 一覧

| ID | タイトル | URL | 種別 | 鮮度 | 公開日 | 更新日 | 判定の基準日 | 取得日時(UTC) | 関連度 | 注意 |
|---|---|---|---|---|---|---|---|---|---|---|
| S0ccb91dd | Function calling with the Gemini API | https://aistudio.google.com/docs/function-calling.md | primary | unknown | - | - | - | 2026-12-20T12:25:30+00:00 | 4 | 日付不明のため講師が確認、agent_directed_text |
| S02acda6d | Structured outputs | https://aistudio.google.com/docs/structured-output.md | primary | unknown | - | - | - | 2026-12-20T12:25:34+00:00 | 3 | 日付不明のため講師が確認、agent_directed_text |
| S2ece8705 | [2604.14228] Dive into Claude Code: The Design Space of Today’s and Future AI Agent Systems | https://ar5iv.labs.arxiv.org/html/2604.14228 | primary | unknown | - | - | - | 2026-12-20T12:26:08+00:00 | 5 | 日付不明のため講師が確認 |
| S0baffed4 | [2210.03629] ReAct: Synergizing Reasoning and Acting in Language Models | https://arxiv.org/abs/2210.03629 | primary | stale | 2022-10-06 | - | 2022-10-06 | 2026-12-20T12:25:43+00:00 | 5 | 1年以上前の情報 |
| S6cdbc9a6 | [2304.03442] Generative Agents: Interactive Simulacra of Human Behavior | https://arxiv.org/abs/2304.03442 | primary | stale | 2023-04-07 | - | 2023-04-07 | 2026-12-20T12:25:58+00:00 | 4 | 1年以上前の情報 |
| Sa7bf3f1e | [2310.08560] MemGPT: Towards LLMs as Operating Systems | https://arxiv.org/abs/2310.08560 | primary | stale | 2023-10-12 | - | 2023-10-12 | 2026-12-20T12:26:02+00:00 | 5 | 1年以上前の情報 |
| S0ea09a0f | InfMem: Learning System-2 Memory Control for Long-Context Agent | https://arxiv.org/html/2602.02704v1 | primary | ok | 2026-02 | - | 2026-02-01 | 2026-12-20T12:26:12+00:00 | 5 | 公開日は年月のみ(arXiv IDから推定) |
| S814d74c0 | Dive into Claude Code: The Design Space of Today’s and Future AI Agent Systems | https://arxiv.org/html/2604.14228v1 | primary | ok | 2026-04 | - | 2026-04-01 | 2026-12-20T12:25:47+00:00 | 5 | 公開日は年月のみ(arXiv IDから推定) |
| Sb80c5b3e | Understanding Stage-Wise Utility-Risk Trade-offs in LLM Agent Memory | https://arxiv.org/html/2608.30177v1 | primary | ok | 2026-08 | - | 2026-08-01 | 2026-12-20T12:26:22+00:00 | 5 | 公開日は年月のみ(arXiv IDから推定) |
| S0c7e6f81 | Grounding Agent Memory: Environment-Probing Curation for Enterprise Agents | https://arxiv.org/html/2609.11060v1 | primary | ok | 2026-09 | - | 2026-09-01 | 2026-12-20T12:25:53+00:00 | 5 | 公開日は年月のみ(arXiv IDから推定) |
| S4c6ef880 | Who Schedules Agent Memory? A Sidecar Approach to Long-Horizon Tasks | https://arxiv.org/html/2611.00779 | primary | ok | 2026-11 | - | 2026-11-01 | 2026-12-20T12:26:18+00:00 | 5 | 公開日は年月のみ(arXiv IDから推定) |
| Se9560889 | What is the Model Context Protocol (MCP)? - Model Context Protocol | https://modelcontextprotocol.io/docs/2026-07-28/getting-started/intro | primary | unknown | - | - | - | 2026-12-20T12:25:39+00:00 | 3 | 日付不明のため講師が確認 |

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

### S2ece8705 [2604.14228] Dive into Claude Code: The Design Space of Today’s and Future AI Agent Systems

- Claude Codeは、ユーザーの代わりにシェルコマンド実行やファイル編集を行うエージェント型コーディングツールである。
- システムの中心は、モデルの呼び出し、ツール実行、結果の評価を繰り返すwhileループ構造である。
- 安全性を確保するため、デフォルトで拒否する「deny-first」ルールや、複数の防御層を組み合わせた設計が採用されている。
- コンテキストウィンドウの制限を管理するため、5段階の圧縮パイプライン（予算削減、スニップ、マイクロコンパクト等）が実装されている。
- ツール利用や外部サービス連携には、MCP（Model Context Protocol）やプラグイン、フックなどの拡張メカニズムが活用されている。
- モデルの推論と実行環境を分離し、モデルが直接ファイルシステムを操作できないようにすることでセキュリティを担保している。

### S0baffed4 [2210.03629] ReAct: Synergizing Reasoning and Acting in Language Models

- ReActは、大規模言語モデルにおいて推論（Reasoning）と行動（Acting）を交互に行う手法である。
- 推論プロセスにより、モデルは行動計画の立案や修正、例外処理を適切に行うことができる。
- 外部ツール（Wikipedia API等）と連携することで、情報の収集や事実確認が可能になる。
- 推論と行動を組み合わせることで、単なる推論のみの手法に比べ、ハルシネーションやエラーの伝播を抑制できる。
- 意思決定タスクにおいて、従来の強化学習や模倣学習の手法を上回る成果を上げている。
- 推論の過程を明示することで、モデルの判断プロセスが人間にとって解釈しやすくなる。

### S6cdbc9a6 [2304.03442] Generative Agents: Interactive Simulacra of Human Behavior

- 大規模言語モデルを拡張し、人間の行動をシミュレートする生成エージェントのアーキテクチャを提案している。
- エージェントは経験を自然言語で記録し、長期的な記憶として保持する。
- 記憶を時間経過とともに高次の振り返り（リフレクション）として統合し、行動計画に活用する。
- 観察、計画、振り返りの各コンポーネントが、エージェントの行動の信憑性に寄与している。
- シムズのようなサンドボックス環境で、25体のエージェントが自律的に社会行動をとる様子を実証した。
- ユーザーの指示に基づき、エージェント同士が招待や調整を行い、社会的なイベントを自律的に形成する。

### Sa7bf3f1e [2310.08560] MemGPT: Towards LLMs as Operating Systems

- MemGPTは、LLMの限られたコンテキストウィンドウを克服するために、OSの階層メモリ管理を応用した仮想コンテキスト管理技術を提案している。
- 高速メモリと低速メモリ間でデータを移動させることで、LLMが大規模なメモリリソースを持っているかのように振る舞う仕組みを実現している。
- システムは割り込み（interrupts）を利用して、ユーザーとエージェント間の制御フローを管理する。
- 長大な文書の分析や、長期的な対話を通じて進化するマルチセッションチャットにおいて、高い性能を発揮する。
- LLMをオペレーティングシステムのように扱う設計思想に基づき、メモリ階層をインテリジェントに管理する。
- 本研究は、LLMのコンテキスト制限による制約を解消し、AIエージェントの能力を拡張することを目的としている。

### S0ea09a0f InfMem: Learning System-2 Memory Control for Long-Context Agent

- InfMemは、長文ドキュメントの推論において、メモリ制約下で効率的に証拠を管理する制御中心のAIエージェントである。
- PreThink–Retrieve–Writeというプロトコルを用い、メモリの十分性を監視し、必要に応じてドキュメント内を検索し、情報を更新する。
- 従来の受動的なストリーミングエージェントとは異なり、能動的な検索と早期停止（Early Stop）により、冗長な推論を削減する。
- SFT（教師あり微調整）でプロトコルを学習し、RL（強化学習）でタスクの正確性と効率性を最適化する訓練レシピを採用している。
- 100万トークン規模の長文QAにおいて、既存のMemAgentを上回る精度と、最大5.1倍の推論速度向上を達成した。
- メモリの更新には、検索した証拠と現在のチャンクを統合する「共同圧縮（joint compression）」の手法を用いる。

### S814d74c0 Dive into Claude Code: The Design Space of Today’s and Future AI Agent Systems

- Claude Codeの核心は、モデルの呼び出し、ツール実行、結果の評価を繰り返すwhileループ構造である。
- システムは「deny-first（拒否優先）」の権限管理と、複数の安全層を重ねる防御手法を採用している。
- コンテキストウィンドウの制約に対し、5段階の圧縮パイプラインを用いて効率的なメモリ管理を行っている。
- モデルはツール使用プロトコルを通じてのみ外部と対話し、推論と実行環境を分離することで安全性を確保している。
- 拡張機能としてMCP、プラグイン、スキル、フックを備え、柔軟なツール統合と機能拡張を実現している。
- タスク完了までループを継続する停止条件を持ち、人間による承認や介入を前提とした設計となっている。

### Sb80c5b3e Understanding Stage-Wise Utility-Risk Trade-offs in LLM Agent Memory

- AIエージェントの長期記憶における有用性とリスクのトレードオフを、書き込み、管理、検索の3段階で分析するフレームワーク「MemGauge」を提案。
- 書き込み段階では、情報量が増えるとリスクが急増する非線形な閾値が存在することが判明。
- 管理段階では、ポリシーの選択により有用性を維持しつつ攻撃成功率を抑制できる「局所的な分離」が可能。
- 検索段階では、有用な情報とリスク情報の両方が露出するため、有用性とリスクが連動して増加する。
- 既存のメモリシステムを分析した結果、MemGaugeで得られた段階別のリスク特性と一致する傾向が確認された。
- 本研究は、エージェントのメモリ操作における段階的な評価と制御の重要性を示唆している。

### S0c7e6f81 Grounding Agent Memory: Environment-Probing Curation for Enterprise Agents

- AIエージェントの長期記憶において、過去のタスク実行履歴のみに基づくキュレーションは、誤った情報の保持や環境変化への追従不足を招く。
- 「環境プローブ（Environment-probing）」手法は、タスク終了後にキュレーターエージェントが読み取り専用ツールで環境を直接確認し、記憶を検証・更新する。
- この手法はモデルの再学習を必要とせず、既存のタスクエージェントやメモリ構造を変更せずに導入可能である。
- 実験の結果、環境プローブを導入することで、タスクの正解率向上、ツール呼び出し回数の削減、およびコスト効率の改善が確認された。
- 環境変化（スキーマドリフト等）が発生する環境において、プローブによる記憶の更新は、タスクエージェントが個別に環境を再探索する負荷を軽減する。
- 記憶のキュレーションを「提案・検証・コミット」のプロセスに分けることで、より信頼性が高く再利用可能な知識を蓄積できる。

### S4c6ef880 Who Schedules Agent Memory? A Sidecar Approach to Long-Horizon Tasks

- AIエージェントの長期タスクにおいて、メモリのスケジューリング（取得タイミングや準備）が実行効率を低下させる課題を指摘。
- 「MemSidecar」という手法を提案し、メインエージェントからメモリ管理を分離してサイドカーモジュールに委譲。
- 「Hooks」モードは、特定の実行イベントや条件に合致した際にメモリを自動的に提供する。
- 「Foresight」モードは、初期指示から必要な情報を予測し、バックグラウンドで事前取得・キャッシュを行う。
- メモリを「Global Memory（共通知識）」と「Workspace Memory（タスク固有の進捗・スキル）」の2層に分けて管理。
- 提案手法により、メモリ取得に伴う待機時間を削減し、長期タスクの実行精度と効率を向上させた。

### Se9560889 What is the Model Context Protocol (MCP)? - Model Context Protocol

- MCP（Model Context Protocol）は、AIアプリケーションと外部システムを接続するためのオープンソースの標準規格である。
- USB-Cポートのように、AIがデータソースやツールへ接続するための標準化されたインターフェースを提供する。
- AIエージェントがローカルファイル、データベース、検索エンジン、計算機などのツールにアクセスすることを可能にする。
- 開発者はMCPを利用することで、AIアプリケーションやエージェントの統合にかかる複雑さと開発時間を削減できる。
- ClaudeやChatGPT、Visual Studio Codeなど、幅広いクライアントやサーバーがMCPをサポートしている。
- MCPはAIエージェントの機能を拡張し、ユーザーの代わりにタスクを実行したり、パーソナライズされた支援を提供したりする。
