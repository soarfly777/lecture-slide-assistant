# PJT05 作業ログ(講義資料作成支援ツール)
最終更新: 2026-12-13 11:09

## 1. 基本情報
- 案件: AIE2026 最終課題 PJT05(発注書 第1.0版 2026-11-23)。個人で取り組む
- リポジトリ: https://github.com/soarfly777/lecture-slide-assistant (Public / Apache-2.0)
- 場所: C:\Users\inaba\Downloads\AIE\lecture-slide-assistant(配布物は ..\lsa_materials、Git管理外)
- 実行は必ずリポジトリ直下で行う(pytest.ini、.env、output/ の相対パスのため)
- 環境: Windows / VSCode / Python 3.14(venv) / LibreOffice導入済
- 期限: 内部完了 2027-02-15(予備〜02-22)/ 提出受付 01-25〜 / 締切 2027-03-01 12:00
- 提出物: ①説明資料PDF(1ファイル、zip不可、動作がスクリーンショットで分かること) ②GitHubリポジトリURL(Public)
- 稼働: 8h/週(仮)
- 運用ルール: チャットから貼ったコードは添字(角括弧内の数字)が崩れることがある。貼った後に pytest と
  Select-String -Path src\lsa\*.py,tests\*.py -Pattern '\)\[\d\]', '"\[\d\]' で確認(正常な行: analyze_template_detail 61 / fetch 289 / test_smoke 16-17)
- 運用ルール: 貼り付けでインデントがずれたら py_compile で検出(例: python -m py_compile tests\test_sources.py)。VSCodeのインデントは「スペース: 4」
- 運用ルール: 既存コードの置き換え指示は、名前(変数・関数)を Select-String で確認してから行う(_ISO と ISO_DATE の取り違えの教訓)
- 運用ルール: ファイルは保存してから git add / commit(未保存だと「変更なし」になる)
- 運用ルール: PowerShellで日本語ファイルを表示するときは Get-Content -Encoding UTF8(未指定だと文字化けして見える。ファイル自体はUTF-8)
- 運用ルール: 記録の取得日時(retrieved_at)はUTC。作業ログの日時はJST(UTC+9)

## 2. 決定事項
- 重点: 正確さ > 調査負担 ≒ スライド作成。将来、業務・私用へ転用できる題材非依存の設計
- 要件: 必須M-1〜M-11 / 推奨R-1,R-2 / 加点O-1〜O-4(O-3,O-1は余力次第。O-5,O-6は対象外)
- 削減優先順位(遅延時): O-3 → O-1 → O-2(必須・R-1・R-2・O-4は維持)
- LLM: Gemini(差し替え可能な抽象層)。モデルは gemini-3.1-flash-lite(3.5 Flash Liteは別課題で使用中)
  - 公式ドキュメントのサンプルには、新しいモデル名・API(interactions)が出ている → Phase 3の評価前に、モデル一覧・価格・APIを再確認する
- 価格(2026-12-12確認): 3.1 Flash-Lite 入力 0.25 / 出力 1.50 USD per 1M tokens(出力は思考トークン含む)
- 費用実績: 出典1ページの要約あたり約0.002〜0.004 USD。累計 0.090249 USD(12/13 10:36時点)
- Gemini課金: 案A(PJT05専用プロジェクト pjt05-lsa で課金有効化。12/12対応済・詳細未報告)
  - 予算の4層: ①コード予算ガード(LSA_BUDGET_USD=3、80%で停止) ②AI Studio月次支出上限 4USD
    ③Cloud Billing spend cap型予算 3USD(50/80/100%通知) ④プリペイド残高 5USD(自動チャージはオフ)
  - 別課題のプロジェクトは同じ課金アカウントにリンクしない
- 利用量の台帳: 既定 output/usage_ledger.jsonl。LSA_LEDGER_PATH で変更可(空なら既定。budget.py)
- 検索: 公式ドキュメント直接取得(基盤)+Tavily(補助、月1,000クレジット、basic=1/advanced=2)。
  コード上限 LSA_TAVILY_CREDITS=700/月、同一検索はキャッシュ、結果は許可ドメインのHTTPSのみ。Playwright/Computer Useは使わない
  - 検索結果は実行・設定ごとに変わる → 欠かせない出典は seed_urls(起点URL)に入れて決定的にする。検索は補助
  - Tavilyは版付きURL・他言語URL・関連の薄いページを返す → url_rewrites と exclude_url_patterns で整理
  - git-scm.com/book は章名が言語ごとに違うので、書き換えず他言語は除外する
  - Tavilyのplan_usageは反映に数十分〜1時間かかる。ローカル台帳を正とし、後で /usage と突合する(台帳 21/700)
- 回答一覧(2026-11-30更新)の要点:
  - 一般向けに契約できる有償サービスは、自己負担・自作コード制御なら可。費用と依存度も評価対象。必要性を示す。READMEに利用条件を記載
  - AI/ツール利用を制限するサイトの制限を迂回するツールは不可。判断が難しければComputer Useは使わない
  - フォールバックモードを実装し再現できれば、M-6を満たす
- 実行モード(実装済 2-6): online(検索+起点URL) / fallback(起点URLのみ、Tavily不要) / replay(保存済み出典記録のみ、ネットワーク・LLM・鍵不要。新規クローンで確認済)
- 題材設定: configs/topics/<題材ID>.toml(allowlist, primary_domains, seed_urls, queries, url_rewrites, exclude_url_patterns, archived_url_patterns, reference_files, slide_count, max_sources)
  題材は git_github と ai_agent。ファイル名=id。CLI: lsa research --topic <toml> --mode <online|fallback|replay> / lsa sources --topic <toml>(pip install -e . 済)
- 現在の出典(12/13): git_github 11件(GitHub Docs 6、git-scm 5) / ai_agent 11件(Anthropic 1、OpenAI 4、arXiv 3、Gemini 2、MCP 1)。一次情報の割合 ai_agent 100%
  ai_agent の鮮度: ok 1 / stale 2 / unknown 8 / archived 0。指示らしい文面の検出 2件(Gemini 2ページ、agent_directed_text)
- 調査パイプライン(research.py): URL正規化 → URL除外パターン → 取得 → 最終URLで重複除去 → 旧版除外(ルール) → 短すぎる本文除外 →
  LLMで要約・関連度(0〜5)・旧版判定(不正な出力は温度を上げて1回再試行) → LLMが旧版と判定したら除外 → 関連度3未満は除外 → 記録を保存
- 出典記録の保存先: data/records/<題材ID>/sources.jsonl(コミットする。メタデータと言い換えた要点のみ)
- 出典一覧: docs/results/<題材ID>/sources.md(lsa sources で生成、コミットする。集計: 出典数・一次情報の割合・鮮度の内訳・指示らしい文面の検出数。
  一覧の列: ID / タイトル / URL / 種別 / 鮮度 / 公開日 / 更新日 / 判定の基準日 / 取得日時(UTC) / 関連度 / 注意)
- スキップ理由: robots_disallowed / domain_not_allowed(リダイレクト先を「->」で併記) / http_xxx / bad_content_type / too_large /
  archived_version / duplicate_final_url / empty_text / llm_invalid_output(エラー文を併記) / low_relevance
- 取得できる型: text/html, application/xhtml+xml, text/plain, text/markdown。PDFは未対応(PDFのURLは題材設定で除外。参考資料PDFはPhase 3で pypdf を導入)
- Geminiのドキュメント: ai.google.dev/gemini-api/docs/<name>.md.txt を起点にすると、aistudio.google.com/docs/<name>.md へリダイレクトされ、整形済みMarkdownが取れる。
  aistudio.google.com/docs/<name>(拡張子なし)はJSで本文を作るため空になる → 検索結果は .md.txt に書き換える(url_rewrites)
- MCPのドキュメントは版付きURL(…/docs/2026-07-28/…)にリダイレクトされる。取得した版は記録に残る
- 公式でない情報源(フォーラムなど)は除外: community.openai.com
- 評価: 参考資料由来の主張+誤り注入、別モデルでラベル、LLM-as-a-Judge(人手なし)。ベースライン=単純な一括生成
- 目標水準(暫定。Phase 3で見直し): 誤り検出の再現率80%以上・誤検出率20%以下 / 事実主張の出典付与95%以上・一次情報70%以上 /
  自動修正後のはみ出し・重なり0件・テンプレ準拠100%・枚数30±3 / ベースライン比の勝率70%以上 /
  3回再生成でのばらつき(検出率±10pt、枚数±3) / 1題材あたり30分以内・LLM 150リクエスト以内・Tavily 100クレジット以内
- スライド生成: レイアウトから作り、素材集の図形を実行時に複製する部品方式。テンプレ由来の値は定数化しない。リポジトリに置くのは「役割と図形の対応表」のみ
- 出典記録(sources.py): SourceRecord(id, url, title, publisher, source_type, published_at, modified_at, modified_source,
  retrieved_at, version_hint, is_archived_version, key_points, injection_flags, content_sha256, content_date, relevance)
  - 要点はLLMで日本語に言い換え、原文30字以上の一致は破棄(M-8)。本文は保存せずSHA-256のみ。JSONLはID順で保存
  - 旧版判定は3層: ①URLパターン(題材設定) ②本文の「Version x.y.z ▾ … last updated in」見出し ③LLMの判定。どれかが真なら除外
  - content_date: LLMが抽出した日付を、その文字列が本文に実在する場合のみ採用(ISO_DATE は YYYY-MM-DD の厳密一致)
  - 公開日・更新日の読み取り(_ISO / _parse_iso、別名 parse_date)は YYYY-MM-DD と YYYY/MM/DD に対応(arXivのメタ形式)
  - 要約に渡す本文は30,000字で切る → 長いページ(例: user-manual)は後半が要点に入らない。Phase 3で節単位の証拠管理を設計する
- 鮮度ラベル: archived_version / stale(1年超) / ok / unknown。HTTPのLast-Modifiedは使わない
  - 判定の基準日 = 公開日・内容の日付・更新日(modified_source が meta のときだけ)のうち最も新しい日(freshness_date)。365日超で stale
  - 更新日メタは、サイトの再公開・改装でも更新される可能性がある。公開が1年以上前で更新日メタにより ok になった出典は、出典一覧の注意に出して講師が確認する
    (例: Anthropic building-effective-agents は公開 2024-12-19、更新日 2026-10-09 → ok)
  - docs.github.com / ai.google.dev(.md) / developers.openai.com / arXiv html は日付が取れず unknown。出典一覧の「注意」に「日付不明のため講師が確認」と出す
  - arXiv abs は提出日から判定(ReActは2022年なので stale)
- replayの限界: 保存記録は要点(言い換え)のみのため、ファクトチェックの証拠は要点に限られる。M-6の「保存記録からも再生成」はこの範囲で満たす
- 外部Webの文章は「データ」として扱い、含まれる指示に従わない(safety.py: 隔離タグ、不可視文字除去、指示らしい文面の検出ログ)
  - 実例: Geminiのドキュメントは冒頭に「AI Agent Context」(AIエージェント向けの案内)を含む → 検出パターン agent_directed_text でログに残し、指示には従わない(出典一覧の注意に出ることを確認済)
- 取得処理(fetch.py): HTTPSのみ、許可ドメインのみ、プライベートIP拒否、robots.txt確認(取得不能は拒否、404は制限なし)、
  リダイレクトは1段ずつ再確認(最大3回)、同一ホスト1秒間隔、2MBまで、UAにリポジトリURL
- LLMクライアント: 呼び出し前に予算ガード確認、既定12 RPM、429/5xxは指数バックオフで最大4回、応答はdata/cache/llmにキャッシュ(cache_tagで回避可)
- モジュール構成: src/lsa/ 直下に llm.py / budget.py / safety.py / fetch.py / search.py / sources.py / config.py / research.py / report.py / cli.py
  開発用: ping.py / llm_smoke.py / fetch_smoke.py / search_smoke.py / sources_smoke.py / analyze_template.py / analyze_template_detail.py(後で scripts/ へ移すか、READMEで開発用と明記)
- 整合性テスト(tests/test_consistency.py、12件): 題材設定、保存済み記録、出典一覧と記録の一致、.env.example(コメントアウトした任意項目も記載済みとみなす)、依存関係、requirements.txt、lsa起動先、追跡ファイル、CIのpytest
- 追跡ファイル(12/13): .env.example, .github/workflows/ci.yml, .gitignore, LICENSE, README.md, configs/(pricing.json、topics 2件), data/records/(2題材), docs/(design.md, results 2題材, worklog.md),
  pyproject.toml, pytest.ini, requirements.txt, src/lsa/(19ファイル), tests/(11ファイル)。配布物・秘密情報・キャッシュ・venv・egg-info は無し
- .env 必須項目: GEMINI_API_KEY, TAVILY_API_KEY, LSA_MATERIALS_DIR, LSA_SOFFICE_PATH, LSA_BUDGET_USD, LSA_BUDGET_STOP_RATIO, LSA_LLM_RPM, LSA_TAVILY_CREDITS。任意: LSA_LEDGER_PATH
- 設計書: docs/design.md(コミット済の草案。12/16までに確定)
- CI: GitHub Actions(.github/workflows/ci.yml、pytest)。直近の実行結果は要確認
- コミットは目的別、作業日は必ずpush

## 3. 要件トレーサビリティ
| 要件 | 内容 | Phase | 状態 |
|---|---|---|---|
| M-1 | 調査→構成→本文→ファクトチェック→pptx生成を一連で実行 | P2-P4 | 調査は実装・実行済(2-6)。構成以降は未 |
| M-2 | 2題材(Git/GitHub、AIエージェント)を同じ仕組みで | P2-P4 | 題材設定TOMLで2題材を同じ調査パイプラインで実行済(各11件) |
| M-3 | 一次情報優先の調査と出典記録(URL/タイトル/取得日時)、出典一覧の出力 | P2 | 実装済。公開日・更新日・判定の基準日の列を追加中(2-11a)。タイトル欠落(Gemini md)・arXivの日付の改善が残る |
| M-4 | 主張抽出→支持/不支持/確認不能の判定、確認要箇所の一覧 | P3 | 未(設計済) |
| M-5 | テンプレのレイアウトで、編集可能要素のpptx(約30枚/題材) | P4 | 未(解析済) |
| M-6 | READMEの手順で再生成、保存記録からも再生成(replay/fallback) | P2-P7 | replay/fallback実装・実行済。新規クローンで pytest 83件・replay 2題材を確認済(12/13)。README・Codespaces検証は未 |
| M-7 | 配布資料・生成pptxをコミットしない | P0- | 対策済(.gitignore+テスト+追跡ファイルのテスト)。追跡ファイル一覧で確認済 |
| M-8 | 転載しない、利用規約・robots.txt順守 | P2 | 実装済(robots・許可ドメイン・要点の直写し破棄)。docs.anthropic.comはrobotsで拒否され、尊重した |
| M-9 | 効果の確認(目標水準・実測・ベースライン比較) | P1,P3,P6 | 目標案あり |
| M-10 | 機密情報をコミットしない | P0- | 対策済(.env.exampleの鍵は空。追跡ファイルのテスト) |
| M-11 | README「最終課題での取り組み」節(5項目+所要時間・費用の目安) | P7 | 未 |
| R-1 | 画像化による見た目検査と自動修正 | P5 | 未 |
| R-2 | 講師向け確認レポート | P5 | 未 |
| O-4 / O-2 | 講師ノート / 図表の生成 | P4 | 未 |
| O-1 / O-3 | 部分更新 / コマンド実行検証 | P6(余力) | 未 |
| 提出 | 説明資料: 課題の捉え方、設計、全ページ画像(2題材)・修正前後、目標と結果、リスク対処、課題と改善案 | P7 | 未 |
| 評価観点 | CI/CDの導入、プロジェクトマネジメント、評価データ・モデルの選定理由 | 全期間 | CI稼働中(結果の再確認待ち)。整合性テストを追加 |
| 8章 | 外部情報の取り込みリスクへの配慮(指示に従わない) | P2-P3 | 隔離・検出ログを実装し、Gemini 2ページで検出を確認。Phase 3で、プロンプトインジェクション入りの入力でのテストを追加 |

## 4. フェーズ計画と進捗(前倒し案 v2)
- [x] P0 環境・リポジトリ(12/12完了)
- [ ] P1 要件・設計・目標水準(12/12〜12/16)
  - [x] 1-1 無料枠の上限記録 / 1-2 テンプレ解析 / 1-4a design.mdコミット / 1-5 CI導入 / 1-6 課金設定 / 1-7 予算ガード / 1-8 回答一覧の反映 / 1-9 価格転記
  - [ ] 1-3 目標水準(暫定採用。Phase 3で見直し)
  - [ ] 1-4b 設計書の確定(ラベル付けモデル案への合意。docs/design.md と実装・作業ログの突き合わせ。長いページの節単位の証拠管理も反映)
- [ ] P2 調査・出典記録・フォールバック(12/12〜12/16。12/31から前倒し)
  - [x] 2-1〜2-5 llm / safety / fetch / search / sources
  - [x] 2-6 config・題材設定TOML・research・cli・pyproject
  - [x] 2-6b〜2-6d URL正規化・重複除去・関連度・除外・出典一覧・.md.txt・再試行・スラッシュ日付・agent向け文面の検出
  - [x] 2-7 出典一覧の確認 / 2-9 GitHub整合性(origin/mainと一致、新規クローンで pytest・replay)
  - [x] 2-10 整合性テスト12件(pytest 95件成功、コミット済 e23e1d9/51e5d46、push済)
  - [ ] 2-11a 鮮度の表示(公開日・更新日・判定の基準日の列、公開が古いのに ok の注意)(実装指示済・期待テスト 97件)
  - [ ] 2-11b Markdownのタイトル補完(最初の見出し)、arXiv IDからの年月推定(sources.py / fetch.py の title・published_at の箇所を確認してから実装)
  - [ ] 2-8 Tavily /usage と台帳の突合(台帳 21/700)
  - [ ] 2-12 CIの実行結果(Actions)の確認、pyproject の dev 依存(pytest)の追加の検討
- [ ] P3 構成・本文・ファクトチェック・評価セット(12/17〜1/14に前倒し可)
  - [x] 3-0 参考資料PDFの診断: 01_Git・GitHub_講義資料.pdf 55ページ 12,277字 / 第3回 講義資料.pdf 71ページ 32,330字。どちらもテキスト層あり
  - 3-1 参考資料PDFの読み込み(src/lsa/refdoc.py: LSA_MATERIALS_DIR から題材設定の reference_files を読み、ページ単位で保持。data/cache/refdocs に保存しコミットしない。lsa refdoc で、ページ数・文字数・文字が少ないページ(図中心)を表示。本文は出力しない)
  - 3-1b 図が中心のページの扱い(文字が少ないページ。ページ画像をマルチモーダルで補う案は、費用と効果を見て判断)
  - 3-2 長いページの節単位の分割と証拠管理
  - 3-3 構成案(約30枚)の生成 → 3-4 スライド仕様(JSON、主張ごとの出典ID) → 3-5 ファクトチェック → 3-6 書き直し
  - 3-7 評価セット(主張抽出+誤り注入)と評価指標の実装
- [ ] P4 pptx生成・講師ノート・図表(1/15〜1/28)
- [ ] P5 R-1見た目検査・R-2講師レポート(1/29〜2/2)
- [ ] P6 評価実験・余力でO-1,O-3(2/3〜2/9)
- [ ] P7 README・説明資料・再生成テスト(Codespaces)・提出前チェック(2/10〜2/15)
- 予備: 2/16〜2/22。年末年始は稼働が落ちる可能性があるためP3の終盤で調整

## 5. テンプレート解析メモ(値はコミットしない)
- 16:9 / レイアウト6種 / サンプル9枚 / 全スライドにノートあり(O-4で利用可)
- 本文用はタイトル付き2種、章タイトル用1種、プレースホルダなし2種。スライド番号はph idx=12
- 素材集(スライド2,3)は自由配置の図形(色分けボックス、番号丸、表3x3、吹き出し、3列、リード文)。フォントはMeiryo
- 正式版(12月末配布予定)で再解析し、差分を確認

## 6. 実Web調査メモ(12/13)
- git-scm.com/docs/<cmd>(最新版): 見出しは「Latest version ▾ <cmd> last updated in x.y.z」。本文のリリース日一覧からページ固有の最終更新日が取れる。Last-Modifiedはビルド日時
- 旧版ページ(/docs/<name>/<version>): 見出しは「Version x.y.z ▾ …」。最新版にある --forked / --delete-merged / --omit-empty が無い(古い仕様)
- docs.github.com: 起点URLがリダイレクトされる(pull-requests/reference/...)。日付メタなし。about-git は基本コマンドと2つの協業モデル(共有リポジトリ、フォーク&プル)、forks は fork とブランチの違い・公開範囲を説明
- docs.github.com/en/enterprise-cloud@latest/contributing/...: GitHub Docs自身の貢献手順。教材の出典には不適 → /contributing/ を除外
- anthropic.com/engineering/building-effective-agents は /research/ へリダイレクト。公開 2024-12-19、更新日メタ 2026-10-09。docs.anthropic.com はrobots.txtで拒否
- ai.google.dev/gemini-api/docs/<name>.md.txt → aistudio.google.com/docs/<name>.md。冒頭に「AI Agent Context」。サンプルは client.interactions.create と新モデル名(gemini-4-hydrogen など)
- modelcontextprotocol.io: 「Version 2026-07-28 (latest)」。取得時に版付きURLへリダイレクト
- arxiv.org/abs: 提出日・最終改訂日が本文にある(ReAct: 2022-10 提出、2023-03 v3)。arxiv.org/html は日付が取れない(IDから年月は推定できる)
- openai.com のURLに ref / silentLogin パラメータが付くことがある。2024年の発表記事は stale。community.openai.com はフォーラム(非公式)
- user-manual は章立てが多く非常に長い(30,000字で切ると後半が漏れる)。developers.openai.com/api/docs/guides/structured-outputs は2MB超(too_large)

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
e23e1d9 整合性テスト・.env.example / 51e5d46 worklog(12/13 11:09、push済)
テスト: pytest 95件成功(12/13 11:09)
未コミット: 2-11a のパッチ一式、出典一覧の再生成、worklog(本更新)

## 8. 無料枠・費用メモ
- Gemini(3.1 Flash Lite、無料枠時): 15 RPM / 250K TPM / 500 RPD。現在は課金有効のプロジェクトで運用(上限は画面で再確認)
- Tavily: Researcher、月1,000クレジット(開発・評価で700程度を目安)。ローカル台帳 21/700(12/13)
- 1回の実行: LLM 150リクエスト以内、見積もり約70

## 9. 未解決・確認事項
- 課金設定の詳細(Tier表示、spend cap型予算の可否、プリペイド入金額)は報告なし。作業ログ上は「対応済」
- CI(Actions)の直近の結果(緑か赤か)
- docs/design.md と実装・作業ログの突き合わせ(design.md の中身待ち)
- Markdownのタイトル・arXivの日付(title / published_at を扱う箇所の Select-String 待ち)
- Tavily /usage の再確認(台帳と突合)
- ラベル付けに使う別モデルの選定(同一プロバイダの別モデル+誤り注入ラベル案への合意) / 目標水準の根拠調査
- PDF(論文・公式ガイド)の取得: Web上のPDFは当面除外(HTML版・abstractを使う)。参考資料PDFのみ pypdf で読む(pypdf 7.3.1 導入済)
- 関連度の閾値(3)の妥当性: rel=3 の出典あり(git-scmコマンド参照5件、structured-output、MCP)。Phase 3で、使う出典を関連度4以上に絞る方針を検討
- Python 3.14採用の影響: READMEに明記、Codespacesで再生成テスト
- 週稼働の実態 / テンプレ正式版との差異 / 回答一覧の再確認(各Phase冒頭)

## 10. 履歴
- 12/2 計画作成 / 12/12 P0完了(約4日遅れ)
- 12/12 テンプレ解析、2ファイル再確認、Gemini無料枠のオプトアウト懸念→案A決定、CI・予算ガード・llm.py完成
- 12/13 safety・fetch・search・sourcesを実装(2-2〜2-5)。実Webで誤検出・旧版混入・LLMの旧版誤判定を発見し対応
- 12/13 2-6(題材設定・調査パイプライン・CLI)、2-6b〜2-6d を実装。2題材とも11件で安定、pytest 83件
- 12/13 整合性確認: origin/mainと一致、追跡ファイルに問題なし、新規クローンで pytest 83件・replay 2題材。整合性テスト12件を追加(pytest 95件)
- 12/13 参考資料PDFの診断(55ページ/71ページ、テキスト層あり)
- 12/13 鮮度の判定は、公開日・内容の日付・更新日メタの最新日を基準にする仕様を確認。出典一覧に3列を追加する修正を指示(2-11a)