# PJT05 作業ログ(講義資料作成支援ツール)
最終更新: 2026-12-19 16:29

## 1. 基本情報
- 案件: AIE2026 最終課題 PJT05(発注書 第1.0版 2026-11-23)。個人で取り組む
- リポジトリ: https://github.com/soarfly777/lecture-slide-assistant (Public / Apache-2.0)
- 場所: C:\Users\inaba\Downloads\AIE\lecture-slide-assistant(配布物は ..\lsa_materials、Git管理外)
- 実行は必ずリポジトリ直下で行う(pytest.ini、.env、output/ の相対パスのため)
- 環境: Windows / VSCode / Python 3.14(venv) / LibreOffice導入済
- 期限: 提出受付 2027-01-25(月)〜 / 締切 2027-03-01(月)12:00。内部完了は 2/22(提案。予備週を計画に組み込み)、最終週(2/23〜3/1)は提出作業の余裕
- 提出物: ①説明資料PDF(1ファイル、zip不可、動作がスクリーンショットで分かること) ②GitHubリポジトリURL(Public)
- 稼働: 8h/週(仮。実態は要確認)
- 運用ルール: チャットから貼ったコードは添字(角括弧内の数字)が崩れることがある。貼った後に pytest と
  Select-String -Path src\lsa\*.py,tests\*.py -Pattern '\)\[\d\]', '"\[\d\]' で確認(正常な行: analyze_template_detail 61 / fetch 296前後 / test_smoke 16-17)
- 運用ルール: 貼り付けでインデントがずれたら py_compile で検出(例: python -m py_compile tests\test_sources.py)。VSCodeのインデントは「スペース: 4」。テストの追記は、直前のテストの末尾との間に空行2行を入れ、def は行頭から
- 運用ルール: 既存コードの置き換え指示は、名前(変数・関数)を Select-String で確認してから行う(_ISO と ISO_DATE の取り違えの教訓)
- 運用ルール: ファイルは保存してから git add / commit(未保存だと「変更なし」になる)
- 運用ルール: PowerShellで日本語ファイルを表示するときは Get-Content -Encoding UTF8(未指定だと文字化けして見える。ファイル自体はUTF-8)
- 運用ルール: 記録の取得日時(retrieved_at)・取得ログの時刻はUTC。作業ログの日時はJST(UTC+9)
- 運用ルール: コミットは「意味のある変更1つ」ごと、作業した日は必ず push(全体概要 16ページ。評価時に履歴も参考にされる)
- 運用ルール: 回答一覧(スプレッドシート)は各フェーズの冒頭で確認する(12/19は自動取得できず、要手動確認)

## 2. 決定事項
- 重点: 正確さ > 調査負担 ≒ スライド作成。将来、業務・私用へ転用できる題材非依存の設計
- 要件: 必須M-1〜M-11 / 推奨R-1,R-2 / 加点O-1〜O-4(O-3,O-1は余力次第。O-5,O-6は対象外)
- 削減優先順位(遅延時): O-3 → O-1 → O-2(必須・R-1・R-2・O-4は維持)。R-1の画像入力LLMによる補正は、ルール検査で足りれば省く
- LLM: Gemini(差し替え可能な抽象層)。生成は gemini-3.1-flash-lite(3.5 Flash Liteは別課題で使用中)。Bedrockは本案件で使用禁止(発注書 5・6章)
  - 公式ドキュメントのサンプルには、新しいAPI(interactions)とモデル名(gemini-4-hydrogen、gemini-3.6-flash)が出ている → Phase 3の開始時に、モデル一覧・価格・APIを再確認する
- ラベル付け・判定モデル(確定、12/13): 生成と同じ提供元(Google)の別モデル+誤り注入ラベルを基本。候補: gemini-3.6-flash(価格・利用可否はPhase 3開始時に確認)。限界は説明資料に記載
- 価格(2026-12-12確認): 3.1 Flash-Lite 入力 0.25 / 出力 1.50 USD per 1M tokens(出力は思考トークン含む)
- 費用実績: 出典1ページの要約あたり約0.002〜0.004 USD。累計 0.103446 USD(12/19 16:29)
- Gemini課金: 案A(PJT05専用プロジェクト pjt05-lsa で課金有効化。12/12対応済・詳細未報告)
  - 予算の4層: ①コード予算ガード(LSA_BUDGET_USD=3、80%で停止) ②AI Studio月次支出上限 4USD
    ③Cloud Billing spend cap型予算 3USD(50/80/100%通知) ④プリペイド残高 5USD(自動チャージはオフ)
  - 別課題のプロジェクトは同じ課金アカウントにリンクしない
  - 発注書 10章: 「APIはオプトアウトに設定するよう努める」→ 学習利用の設定を確認し、READMEに記載(未)
- 利用量の台帳: 既定 output/usage_ledger.jsonl。LSA_LEDGER_PATH で変更可(空なら既定。budget.py)
- 検索: 公式ドキュメント直接取得(基盤)+Tavily(補助、月1,000クレジット、basic=1/advanced=2)。
  コード上限 LSA_TAVILY_CREDITS=700/月、同一検索はキャッシュ、結果は許可ドメインのHTTPSのみ。Playwright/Computer Useは使わない
  - 検索結果は実行・設定ごとに変わる → 欠かせない出典は seed_urls(起点URL)に入れて決定的にする。検索は補助
  - Tavilyは版付きURL・他言語URL・関連の薄いページを返す → url_rewrites と exclude_url_patterns で整理
  - git-scm.com/book は章名が言語ごとに違うので、書き換えず他言語は除外する
  - Tavilyのplan_usageは反映に数十分〜1時間かかる。ローカル台帳を正とし、後で /usage と突合する(台帳 21/700。12/19に再実行したがキャッシュが効き、増えなかった)
- 回答一覧(2026-11-30更新)の要点:
  - 一般向けに契約できる有償サービスは、自己負担・自作コード制御なら可。費用と依存度も評価対象。必要性を示す。READMEに利用条件を記載
  - AI/ツール利用を制限するサイトの制限を迂回するツールは不可。判断が難しければComputer Useは使わない
  - フォールバックモードを実装し再現できれば、M-6を満たす
- 実行モード(実装済 2-6): online(検索+起点URL、Gemini鍵・Tavily鍵が必要) / fallback(起点URLのみ、Gemini鍵が必要・Tavily不要) / replay(保存済み出典記録のみ、鍵・ネットワーク不要。新規クローンで確認済)
- コマンド: lsa research --topic <toml> --mode <online|fallback|replay> / lsa sources --topic <toml>(実装済)。全工程の lsa run はPhase 4で追加
- 題材設定: configs/topics/<題材ID>.toml(allowlist, primary_domains, seed_urls, queries, url_rewrites, exclude_url_patterns, archived_url_patterns, reference_files, slide_count, max_sources)
  題材は git_github と ai_agent。ファイル名=id
- 現在の出典(12/19): git_github 11件(GitHub Docs 6、git-scm 5) / ai_agent 11件(Anthropic 1、OpenAI 4、arXiv 3、Gemini 2、MCP 1)。一次情報の割合 100%
  ai_agent の鮮度: ok 4 / stale 2 / unknown 5 / archived 0。指示らしい文面の検出 2件(Gemini 2ページ、agent_directed_text)
- 調査パイプライン(research.py): URL正規化 → URL除外パターン → 取得 → 最終URLで重複除去 → 旧版除外(ルール) → 短すぎる本文除外 →
  LLMで要約・関連度(0〜5)・旧版判定(不正な出力は温度を上げて1回再試行) → LLMが旧版と判定したら除外 → 関連度3未満は除外 → 記録を保存 → 取得ログを保存
- 出典記録の保存先: data/records/<題材ID>/sources.jsonl(コミットする。メタデータと言い換えた要点のみ)
- 取得ログ(実装済、12/19): data/records/<題材ID>/fetch_log.jsonl(url, final_url, fetched, robots[allowed/disallowed/unknown], result[recorded/スキップ理由], logged_at[UTC])。直近の実行の結果を上書き。コミットする
- 出典一覧: docs/results/<題材ID>/sources.md(lsa sources で生成、コミットする。集計: 出典数・一次情報の割合・鮮度の内訳・指示らしい文面の検出数。
  一覧の列: ID / タイトル / URL / 種別 / 鮮度 / 公開日 / 更新日 / 判定の基準日 / 取得日時(UTC) / 関連度 / 注意)
- 情報源の利用方針: docs/source_policy.md(ドメイン別の利用条件・取得方針・状態。2-13b、12/19作成。整合性テストで、許可ドメインの記載漏れを検出)
  - 確認済み: docs.github.com(文書は CC BY 4.0) / ai.google.dev・aistudio.google.com(文書 CC BY 4.0、コードサンプル Apache 2.0、帰属表示が必要) / Git本体(GPLv2)
  - 要確認: git-scm.com のドキュメント・書籍、arxiv.org、anthropic.com のサイト利用条件、modelcontextprotocol.io、openai.com 系
  - OpenAI: 利用規約が、関連サイトを含めて、データや出力の自動的な抽出を禁じる。公開ドキュメントの取得に当たるかは不明確。
    暫定=補助出典として続行(robots許可・低頻度・本文非保存・言い換えのみ)、質問フォームで確認、2027-01-08までに回答がなければ exclude_url_patterns で除外
- スキップ理由: robots_disallowed / domain_not_allowed(リダイレクト先を「->」で併記) / http_xxx / bad_content_type / too_large /
  archived_version / duplicate_final_url / empty_text / llm_invalid_output(エラー文を併記) / low_relevance
- 取得できる型: text/html, application/xhtml+xml, text/plain, text/markdown。PDFは未対応(PDFのURLは題材設定で除外。参考資料PDFはPhase 3で pypdf を導入)
- Geminiのドキュメント: ai.google.dev/gemini-api/docs/<name>.md.txt を起点にすると、aistudio.google.com/docs/<name>.md へリダイレクトされ、整形済みMarkdownが取れる。
  aistudio.google.com/docs/<name>(拡張子なし)はJSで本文を作るため空になる → 検索結果は .md.txt に書き換える(url_rewrites)
- MCPのドキュメントは版付きURL(…/docs/2026-07-28/…)にリダイレクトされる。取得した版は記録に残る
- 公式でない情報源(フォーラムなど)は除外: community.openai.com
- 評価: 参考資料由来の主張+誤り注入、別モデルでラベル、LLM-as-a-Judge。ベースライン=単純な一括生成。発注書の測り方の例(自分で正誤を付けた評価セット、数名への依頼、人の判断との一致)との関係で、
  自分で正誤を付ける小さな検証セット(約20件)の追加を提案中(要確認)
- 目標水準(暫定。Phase 3で見直し): 誤り検出の再現率80%以上・誤検出率20%以下 / 事実主張の出典付与95%以上・一次情報70%以上 /
  自動修正後のはみ出し・重なり0件・テンプレ準拠100%・枚数30±3 / ベースライン比の勝率70%以上 /
  3回再生成でのばらつき(検出率±10pt、枚数±3) / 1題材あたり30分以内・LLM 150リクエスト以内・Tavily 100クレジット以内
- スライド生成: レイアウトから作り、素材集の図形を実行時に複製する部品方式。テンプレ由来の値は定数化しない。リポジトリに置くのは「役割と図形の対応表」のみ
- 出典記録(sources.py): SourceRecord(id, url, title, publisher, source_type, published_at, modified_at, modified_source,
  retrieved_at, version_hint, is_archived_version, key_points, injection_flags, content_sha256, content_date, relevance)
  - 要点はLLMで日本語に言い換え、原文30字以上の一致は破棄(M-8)。本文は保存せずSHA-256のみ。JSONLはID順で保存
  - 旧版判定は3層: ①URLパターン(題材設定) ②本文の「Version x.y.z ▾ … last updated in」見出し ③LLMの判定。どれかが真なら除外
  - content_date: LLMが抽出した日付を、その文字列が本文に実在する場合のみ採用(ISO_DATE は YYYY-MM-DD の厳密一致)
  - 公開日・更新日の読み取り(_ISO / _parse_iso、別名 parse_date)は YYYY-MM-DD、YYYY/MM/DD、年月のみ(YYYY-MM。月初として扱う)に対応(実装済)
  - arXivは、メタに日付がないとき、URLのID(例: 2604.14228)から年月を推定して公開日に入れる(実装済。出典一覧の注意に「公開日は年月のみ(arXiv IDから推定)」)
  - 要約に渡す本文は30,000字で切る → 長いページ(例: user-manual)は後半が要点に入らない。Phase 3で節単位の証拠管理を設計する
- 鮮度ラベル: archived_version / stale(1年超) / ok / unknown。HTTPのLast-Modifiedは使わない
  - 判定の基準日 = 公開日・内容の日付・更新日(modified_source が meta のときだけ)のうち最も新しい日(freshness_date)。365日超で stale
  - 公開が1年以上前で更新日メタにより ok になった出典は、出典一覧の注意に出して講師が確認(例: Anthropic building-effective-agents は公開 2024-12-19、更新日 2026-10-09)
  - docs.github.com / ai.google.dev(.md) / developers.openai.com は日付が取れず unknown。出典一覧の「注意」に「日付不明のため講師が確認」と出す
  - arXiv abs は提出日から判定(ReActは2022年なので stale)
  - MCPのページは、12/19の再取得で unknown から ok に変わった(更新日メタが取れたと思われる。出典一覧の該当行で確認)
- replayの限界: 保存記録は要点(言い換え)のみのため、ファクトチェックの証拠は要点に限られる。M-6の「保存記録からも再生成」はこの範囲で満たす
- 外部Webの文章は「データ」として扱い、含まれる指示に従わない(safety.py: 隔離タグ、不可視文字除去、指示らしい文面の検出ログ)
  - 実例: Geminiのドキュメントは冒頭に「AI Agent Context」(AIエージェント向けの案内)を含む → 検出パターン agent_directed_text でログに残し、指示には従わない(出典一覧の注意に出ることを確認済)
- 取得処理(fetch.py): HTTPSのみ、許可ドメインのみ、プライベートIP拒否、robots.txt確認(取得不能は拒否、404は制限なし)、
  リダイレクトは1段ずつ再確認(最大3回)、同一ホスト1秒間隔、2MBまで、UAにリポジトリURL。Markdown/テキストのタイトルは最初の「# 見出し」から補う(実装済・出典一覧で確認済)
- キャッシュ(data/cache/、コミットしない): llm(LLM応答) / search(Tavily検索) / web(取得結果)。タイトル等の取得処理を変えたときは web を消して再取得
- LLMクライアント: 呼び出し前に予算ガード確認、既定12 RPM、429/5xxは指数バックオフで最大4回、応答はdata/cache/llmにキャッシュ(cache_tagで回避可)
- モジュール構成: docs/design.md v0.2 を参照。src/lsa/ はフラット。report.py=出典一覧、R-2は review_report.py、見た目検査は visual_check.py(標準ライブラリ inspect と同名を避ける)
- 整合性テスト(tests/test_consistency.py。12件+方針文書のテスト1件)。CI: GitHub Actions(.github/workflows/ci.yml、pytest)。直近の結果は緑(12/13確認)
- .env 必須項目: GEMINI_API_KEY, TAVILY_API_KEY, LSA_MATERIALS_DIR, LSA_SOFFICE_PATH, LSA_BUDGET_USD, LSA_BUDGET_STOP_RATIO, LSA_LLM_RPM, LSA_TAVILY_CREDITS。任意: LSA_LEDGER_PATH
- 設計書: docs/design.md v0.2(コミット済 265cbd5)。v1.0 は目標水準の根拠の調査後
- コミットは目的別、作業日は必ずpush

## 3. 要件トレーサビリティ
| 要件 | 内容 | Phase | 状態 |
|---|---|---|---|
| M-1 | 調査→構成→本文→ファクトチェック→pptx生成を一連で実行 | P2-P4 | 調査は実装・実行済(2-6)。構成以降は未 |
| M-2 | 2題材(Git/GitHub、AIエージェント)を同じ仕組みで | P2-P4 | 題材設定TOMLで2題材を同じ調査パイプラインで実行済(各11件) |
| M-3 | 一次情報優先の調査と出典記録(URL/タイトル/取得日時)、出典一覧の出力 | P2 | 実装済(タイトル補完・arXiv日付・取得ログまで完了)。日付不明(unknown)5件は講師確認として注意に出す |
| M-4 | 主張抽出→支持/不支持/確認不能の判定、確認要箇所の一覧 | P3 | 未(設計済) |
| M-5 | テンプレのレイアウトで、編集可能要素のpptx(約30枚/題材) | P4 | 未(解析済) |
| M-6 | READMEの手順で再生成、保存記録からも再生成(replay/fallback) | P2-P7 | replay/fallback実装・実行済。新規クローンで確認済(12/13)。README・Codespaces検証は未 |
| M-7 | 配布資料・生成pptxをコミットしない | P0- | 対策済(.gitignore+テスト+追跡ファイルのテスト) |
| M-8 | 転載しない、利用規約・robots.txt順守、情報源が認める方法で取得 | P2 | robots・許可ドメイン・要点の直写し破棄・取得ログは実装済。方針文書(docs/source_policy.md)を作成。OpenAIの利用規約の解釈は質問フォームで確認予定(期限 1/8)。要確認ドメインの利用条件の確認が残る |
| M-9 | 効果の確認(目標水準・実測・ベースライン比較) | P1,P3,P6 | 目標案あり。目標水準の根拠(類似サービス・ベンチマーク)は未調査。リクエスト数の実測には実行IDの集計が必要(2-14) |
| M-10 | 機密情報をコミットしない | P0- | 対策済(.env.exampleの鍵は空。追跡ファイルのテスト) |
| M-11 | README「最終課題での取り組み」節(①取り組んだ内容 ②機能 ③再生成手順(環境・配布資料の置き場所・コマンド・所要時間と費用) ④情報源・外部サービスと利用条件(LLMサービスとモデル名を含む) ⑤評価してほしい点) | P7 | 未 |
| R-1 | 画像化による見た目検査と自動修正 | P5 | 未(visual_check.py) |
| R-2 | 講師向け確認レポート | P5 | 未(review_report.py) |
| O-4 / O-2 | 講師ノート / 図表の生成 | P4 | 未 |
| O-1 / O-3 | 部分更新 / コマンド実行検証 | P6(余力) | 未 |
| 提出 | 説明資料: ①課題の捉え方と重点 ②設計 ③2題材の全ページ画像(修正前後) ④目標水準・根拠・結果 ⑤誤りが残るリスクへの対処 ⑥工夫・課題・改善案。リポジトリに出典一覧とファクトチェック結果(確認要箇所の一覧を含む) | P7 | 未 |
| 評価観点 | 要件定義・設計 / 開発・実装・検証(評価データ・モデルの選定、CI/CD、プロジェクトマネジメント) / 成果の報告 | 全期間 | CI稼働中(緑)。整合性テスト、設計書v0.2、情報源の利用方針。作業ログ・コミット履歴が過程の記録 |
| 8章 | 外部情報の取り込みリスクへの配慮(指示に従わない)、著作権・利用規約への配慮 | P2-P3 | 隔離・検出ログ・方針文書を実装。Phase 3で、プロンプトインジェクション入りの入力でのテストを追加 |

## 4. フェーズ計画と進捗(再計画 12/19。週8h仮置き)
- [x] P0 環境・リポジトリ(12/12完了)
- [ ] P1 要件・設計・目標水準(12/12〜12/25に見直し)
  - [x] 1-1 / 1-2 / 1-4a / 1-5 / 1-6 / 1-7 / 1-8 / 1-9 / 1-4c ラベル付けモデル案への合意 / 設計書 v0.2(265cbd5)
  - [ ] 1-3 目標水準の根拠の調査(類似サービス・ベンチマーク。発注書 4章)
  - [ ] 1-4b 設計書 v1.0 の確定(取得ログ・方針文書・フォーマットの実装反映を含む)
- [ ] P2 調査・出典記録・フォールバック(12/12〜12/25に見直し)
  - [x] 2-1〜2-7, 2-9〜2-11c, 2-13a(pytest 101件、コミット済 8f6bd0e、Tavily 21/700のまま)
  - [ ] 2-13b 方針文書 docs/source_policy.md(作成済・コミット待ち。pytest 103件の見込み)。要確認ドメインの利用条件の確認は継続
  - [ ] 2-13c OpenAIの利用規約の解釈を質問フォームで確認(期限 1/8。回答がなければ openai.com 系を除外)
  - [ ] 2-8 Tavily /usage と台帳の突合(台帳 21/700)
  - [ ] 2-12 pyproject の dev 依存(pytest)の追加(pyproject.toml の中身を確認してから)
  - [ ] 2-14 台帳に実行IDを持たせ、実行ごとのリクエスト数を集計(P6までに)
- [ ] P3 構成・本文・ファクトチェック・評価セット(12/26〜1/15)
  - [x] 3-0 参考資料PDFの診断: 01_Git・GitHub_講義資料.pdf 55ページ 12,277字 / 第3回 講義資料.pdf 71ページ 32,330字。どちらもテキスト層あり
  - 3-1 参考資料PDFの読み込み(src/lsa/refdoc.py: LSA_MATERIALS_DIR から reference_files を読み、ページ単位で保持。data/cache/refdocs に保存しコミットしない。lsa refdoc で、ページ数・文字数・文字が少ないページ(図中心)を表示。本文は出力しない)
  - 3-1b 図が中心のページの扱い(ページ画像をマルチモーダルで補う案は、費用と効果を見て判断)
  - 3-2 長いページの節単位の分割と証拠管理
  - 3-3 構成案(約30枚)→ 3-4 スライド仕様(JSON、主張ごとの出典ID)→ 3-5 ファクトチェック → 3-6 書き直し
  - 3-7 評価セット(主張抽出+誤り注入。検証用に自分で正誤を付ける約20件を提案)と評価指標。ラベル付けモデルの確定(価格・利用可否の確認)
- [ ] P4 pptx生成・講師ノート・図表(1/16〜1/29)。正式テンプレートの再解析(12月末配布予定)。lsa run を追加。1/25に提出ページの案内を確認
- [ ] P5 R-1見た目検査・R-2講師レポート(1/30〜2/5)
- [ ] P6 評価実験・余力でO-1,O-3(2/6〜2/12)
- [ ] P7 README・説明資料・再生成テスト(Codespaces)・提出前チェック(2/13〜2/22。内部完了は 2/22 に変更の提案)
- 最終週(2/23〜3/1)は提出作業と余裕。年末年始は稼働が落ちる可能性がある

## 5. テンプレート解析メモ(値はコミットしない)
- 16:9 / レイアウト6種 / サンプル9枚 / 全スライドにノートあり(O-4で利用可)
- 本文用はタイトル付き2種、章タイトル用1種、プレースホルダなし2種。スライド番号はph idx=12
- 素材集(スライド2,3)は自由配置の図形(色分けボックス、番号丸、表3x3、吹き出し、3列、リード文)。フォントはMeiryo
- 正式版(12月末までに配布予定)で再解析し、差分を確認。12/19時点の添付は現行ファイルとサイズが一致(同じ版と見られる)

## 6. 実Web調査メモ(12/13〜12/19)
- git-scm.com/docs/<cmd>(最新版): 見出しは「Latest version ▾ <cmd> last updated in x.y.z」。本文のリリース日一覧からページ固有の最終更新日が取れる。Last-Modifiedはビルド日時
- 旧版ページ(/docs/<name>/<version>): 見出しは「Version x.y.z ▾ …」。最新版にある --forked / --delete-merged / --omit-empty が無い(古い仕様)
- docs.github.com: 起点URLがリダイレクトされる(pull-requests/reference/...)。日付メタなし。about-git は基本コマンドと、共有リポジトリ・フォーク&プルの2つの協業モデル、forks は fork とブランチの違い・公開範囲・可視性を説明
- docs.github.com/en/enterprise-cloud@latest/contributing/...: GitHub Docs自身の貢献手順。教材の出典には不適 → /contributing/ を除外
- anthropic.com/engineering/building-effective-agents は /research/ へリダイレクト。公開 2024-12-19、更新日メタ 2026-10-09。docs.anthropic.com はrobots.txtで拒否
- ai.google.dev/gemini-api/docs/<name>.md.txt → aistudio.google.com/docs/<name>.md。冒頭に「AI Agent Context」。function-calling は、モデルが関数を実行するのではなく、名前と引数を返し、アプリ側が実行する流れを説明
- modelcontextprotocol.io: 「Version 2026-07-28 (latest)」。取得時に版付きURLへリダイレクト
- arxiv.org/abs: 提出日・最終改訂日が本文にある(ReAct: 2022-10 提出、2023-03 v3)。arxiv.org/html は日付が取れない(IDから年月を推定)
- openai.com のURLに ref / silentLogin パラメータが付くことがある。2024年の発表記事は stale。community.openai.com はフォーラム(非公式)
- user-manual は章立てが多く非常に長い(30,000字で切ると後半が漏れる)。developers.openai.com/api/docs/guides/structured-outputs は2MB超(too_large)
- 利用条件(12/19): Git本体は GPLv2(「Git」は商標方針あり) / github/docs の LICENSE は CC BY 4.0 / Google for Developers の文書は CC BY 4.0(コードサンプルは Apache 2.0、画像・動画・外部リンク先は対象外) /
  Anthropic の使用ポリシーは製品・サービスへの入力が対象(モデル出力での学習は無断で行わない) / OpenAI の利用規約は、関連サイトを含み、データや出力の自動的な抽出を禁じる

## 7. コミット履歴(push済)
2706341 Initial / 9fe77d7 gitignore・env / 3ce21d2 deps / e3b4d78 worklog / 45cf6d8 ping / 5d39428 worklog /
0a8d803 template解析 / d046c73 worklog / f75019f smoke tests / 17f728f pytest設定 / d6f60b5 予算ガード /
ed68e2e 価格表・予算設定 / 96f4290 CI / a807451 詳細テンプレ解析 / d51bcd1 worklog / 4b8e162 design.md /
9507fd3 worklog / 7ffd3fa llm.py / ba3be41 llm_smoke・RPM設定 / 8bfee81 予算ガードのエラーメッセージ / d4084c6 worklog /
(safety・fetch・search・sources・修正パッチのコミット群 〜56fd54d) /
2fc0687 題材設定・config / f37e01a 調査パイプライン・CLI / 509f1ca 初回の出典記録 / 2f67be7 worklog /
2d4804b URL正規化・関連度フィルタ等 / 806b318 出典記録の再生成 / f8829b9 worklog /
3a378a1 URL除外・LLM旧版スキップ・aistudio許可 / 37277e3 出典一覧コマンド / 5e22c49 出典記録・出典一覧 / 4d5928c worklog /
02e1c53 .md.txt・再試行・スラッシュ日付・agent向け文面の検出 / 9ca27ea ai_agentの出典記録 / 551edd3 worklog /
e23e1d9 整合性テスト・.env.example / 51e5d46 worklog / a1e32a8 出典一覧に公開日・更新日・基準日 / 033727c 出典一覧の再生成 / 610d98e worklog /
265cbd5 Markdownタイトル補完・設計書v0.2 / 6e18f79 worklog /
76ca891 取得ログ・arXiv年月推定・年月のみの日付 / cbff5e5 出典記録の再生成・取得ログ / 8f6bd0e worklog(12/19 16:29時点、push済)
テスト: pytest 101件成功(12/19)。Actions: 緑(12/13確認。以降の結果は要確認)
未コミット: docs/source_policy.md、整合性テスト追加、日付表示の修正、worklog(本更新)

## 8. 無料枠・費用メモ
- Gemini(3.1 Flash Lite、無料枠時): 15 RPM / 250K TPM / 500 RPD。現在は課金有効のプロジェクトで運用(上限は画面で再確認)
- Tavily: Researcher、月1,000クレジット(開発・評価で700程度を目安)。ローカル台帳 21/700(12/19)。12月分は月末にリセット
- 1回の実行: LLM 150リクエスト以内(目標。実測は2-14)、見積もり約70

## 9. 未解決・確認事項
- 週の稼働時間の実態(8hの仮置きで再計画。実態により期限・優先度を見直す)
- 内部完了を 2/22 に変更する提案への可否
- 自分で正誤を付ける検証セット(約20件)の追加の可否
- OpenAI系の出典の扱い(質問フォームで確認、期限 1/8。回答がなければ除外)
- 回答一覧(スプレッドシート)の最新の確認(PJT05に関する更新。12/19は自動取得できず)
- 課金設定の詳細(Tier表示、spend cap型予算の可否、プリペイド入金額)は報告なし。作業ログ上は「対応済」
- Gemini有償プロジェクトの学習利用の設定(オプトアウト)の確認
- 方針文書の「要確認」ドメインの利用条件(git-scm.com のドキュメント・書籍、arxiv.org、anthropic.com のサイト、modelcontextprotocol.io)
- 出典一覧の MCP の行(unknown から ok に変わった理由の確認)
- pyproject.toml の中身(dev 依存の検討に必要)
- Tavily /usage の再確認(台帳と突合)
- 目標水準の根拠(類似サービス・ベンチマーク)の調査
- 正式版テンプレートの配布(12月末まで)
- PDF(論文・公式ガイド)の取得: Web上のPDFは当面除外。参考資料PDFのみ pypdf で読む(pypdf 7.3.1 導入済)
- 関連度の閾値(3)の妥当性: rel=3 の出典あり(git-scmコマンド参照5件、structured-output、MCP)。Phase 3で、使う出典を関連度4以上に絞る方針を検討
- Python 3.14採用の影響: READMEに明記、Codespacesで再生成テスト

## 10. 履歴
- 12/2 計画作成 / 12/12 P0完了(約4日遅れ)
- 12/12 テンプレ解析、2ファイル再確認、Gemini無料枠のオプトアウト懸念→案A決定、CI・予算ガード・llm.py完成
- 12/13 safety・fetch・search・sourcesを実装。実Webで誤検出・旧版混入・LLMの旧版誤判定を発見し対応。2題材とも11件で安定
- 12/13 整合性確認、整合性テスト12件、参考資料PDFの診断、出典一覧に公開日・更新日・基準日、設計書v0.2
- 12/19 2つのPDFを再確認し再計画。Markdownタイトル補完、arXivの年月推定、取得ログを実装(pytest 101件)。再取得でも Tavily は 21/700 のまま
- 12/19 各ドメインの利用条件を確認し、方針文書(docs/source_policy.md)を作成。OpenAIの利用規約の解釈を要確認として記録(質問フォーム、期限 1/8)
