# PJT05 作業ログ(講義資料作成支援ツール)
最終更新: 2026-12-13 09:15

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
  Select-String -Path src\lsa\*.py,tests\*.py -Pattern '\)\[\d\]', '"\[\d\]' で確認(正常な行: analyze_template_detail 61 / fetch 280 / test_smoke 16-17)
- 運用ルール: 貼り付けでインデントがずれたら py_compile で検出(例: python -m py_compile tests\test_sources.py)

## 2. 決定事項
- 重点: 正確さ > 調査負担 ≒ スライド作成。将来、業務・私用へ転用できる題材非依存の設計
- 要件: 必須M-1〜M-11 / 推奨R-1,R-2 / 加点O-1〜O-4(O-3,O-1は余力次第。O-5,O-6は対象外)
- 削減優先順位(遅延時): O-3 → O-1 → O-2(必須・R-1・R-2・O-4は維持)
- LLM: Gemini(差し替え可能な抽象層)。モデルは gemini-3.1-flash-lite(3.5 Flash Liteは別課題で使用中)
- 価格(2026-12-12確認): 3.1 Flash-Lite 入力 0.25 / 出力 1.50 USD per 1M tokens(出力は思考トークン含む)
- 費用実績: 出典1ページの要約あたり約0.002〜0.004 USD。累計 0.007910 USD(12/13 09:15)
- Gemini課金: 案A(PJT05専用プロジェクト pjt05-lsa で課金有効化。12/12対応済・詳細未報告)
  - 予算の4層: ①コード予算ガード(LSA_BUDGET_USD=3、80%で停止) ②AI Studio月次支出上限 4USD
    ③Cloud Billing spend cap型予算 3USD(50/80/100%通知) ④プリペイド残高 5USD(自動チャージはオフ)
  - 別課題のプロジェクトは同じ課金アカウントにリンクしない
- 検索: 公式ドキュメント直接取得(基盤)+Tavily(補助、月1,000クレジット、basic=1/advanced=2)。
  コード上限 LSA_TAVILY_CREDITS=700/月、同一検索はキャッシュ、結果は許可ドメインのHTTPSのみ。Playwright/Computer Useは使わない
  - Tavilyは版付きURL(例 /docs/git-branch/2.36.0)ばかり返すことがある → url_rewrites で最新版URLに書き換え+重複排除(確認済: 2件の最新版URLになる)
  - Tavilyのplan_usageは反映に数十分〜1時間かかる(12/13確認)。ローカル台帳を正とし、後で /usage と突合する
- 回答一覧(2026-11-30更新)の要点:
  - 一般向けに契約できる有償サービスは、自己負担・自作コード制御なら可。費用と依存度も評価対象。必要性を示す。READMEに利用条件を記載
  - AI/ツール利用を制限するサイトの制限を迂回するツールは不可。判断が難しければComputer Useは使わない
  - フォールバックモードを実装し再現できれば、M-6を満たす
- 実行モード(実装済 2-6): online(検索+起点URL) / fallback(起点URLのみ、Tavily不要) / replay(保存済み出典記録のみ、ネットワーク・LLM不要)
- 題材設定: configs/topics/<題材ID>.toml(allowlist, primary_domains, seed_urls, queries, url_rewrites, archived_url_patterns, reference_files, slide_count, max_sources)
  題材は git_github と ai_agent。ファイル名=id。CLI: lsa research --topic <toml> --mode <online|fallback|replay>(pip install -e . が必要)
- 出典記録の保存先: data/records/<題材ID>/sources.jsonl(コミットする。メタデータと言い換えた要点のみ)
- 調査のスキップ理由: robots_disallowed / domain_not_allowed / http_xxx / archived_version / empty_text / llm_invalid_output
- 評価: 参考資料由来の主張+誤り注入、別モデルでラベル、LLM-as-a-Judge(人手なし)。ベースライン=単純な一括生成
- 目標水準(暫定。Phase 3で見直し): 誤り検出の再現率80%以上・誤検出率20%以下 / 事実主張の出典付与95%以上・一次情報70%以上 /
  自動修正後のはみ出し・重なり0件・テンプレ準拠100%・枚数30±3 / ベースライン比の勝率70%以上 /
  3回再生成でのばらつき(検出率±10pt、枚数±3) / 1題材あたり30分以内・LLM 150リクエスト以内・Tavily 100クレジット以内
- スライド生成: レイアウトから作り、素材集の図形を実行時に複製する部品方式。テンプレ由来の値は定数化しない。リポジトリに置くのは「役割と図形の対応表」のみ
- 出典記録(sources.py): SourceRecord(id, url, title, publisher, source_type, published_at, modified_at, modified_source,
  retrieved_at, version_hint, is_archived_version, key_points, injection_flags, content_sha256, content_date)
  - 要点はLLMで日本語に言い換え、原文30字以上の一致は破棄(M-8)。本文は保存せずSHA-256のみ。JSONLはID順で保存
  - 旧版判定は3層: ①URLパターン(題材設定) ②本文の「Version x.y.z ▾ … last updated in」見出し ③LLMの判定。①②が真なら真(LLM単独は誤判定した)
  - content_date: LLMが抽出した日付を、その文字列が本文に実在する場合のみ採用。最新版 git-branch で 2026-09-28 を確認
  - 要約に渡す本文は30,000字で切る → 長いページ(例: user-manual)は後半が要点に入らない。Phase 3で節単位の証拠管理を設計する
- 鮮度ラベル: archived_version / stale(1年超) / ok / unknown。日付は published_at・content_date・modified_at(meta由来のみ)。HTTPのLast-Modifiedは使わない
- replayの限界: 保存記録は要点(言い換え)のみのため、ファクトチェックの証拠は要点に限られる。M-6の「保存記録からも再生成」はこの範囲で満たす
- 外部Webの文章は「データ」として扱い、含まれる指示に従わない(safety.py: 隔離タグ、不可視文字除去、指示らしい文面の検出ログ)
- LLMクライアント: 呼び出し前に予算ガード確認、既定12 RPM、429/5xxは指数バックオフで最大4回、応答はdata/cache/llmにキャッシュ(cache_tagで回避可)
- 取得処理(fetch.py): HTTPSのみ、許可ドメインのみ、プライベートIP拒否、robots.txt確認(取得不能は拒否、404は制限なし)、
  リダイレクトは1段ずつ再確認(最大3回)、同一ホスト1秒間隔、HTML/text-plainのみ・2MBまで、UAにリポジトリURL、PDFは未対応
- モジュール構成: src/lsa/ 直下に llm.py / budget.py / safety.py / fetch.py / search.py / sources.py / config.py / research.py / cli.py
- .env 必須項目: GEMINI_API_KEY, TAVILY_API_KEY, LSA_MATERIALS_DIR, LSA_SOFFICE_PATH, LSA_BUDGET_USD, LSA_BUDGET_STOP_RATIO, LSA_LLM_RPM, LSA_TAVILY_CREDITS
- 設計書: docs/design.md(コミット済の草案。12/16までに確定)
- CI: GitHub Actions(pytest、成功確認済)。コミットは目的別、作業日は必ずpush

## 3. 要件トレーサビリティ
| 要件 | 内容 | Phase | 状態 |
|---|---|---|---|
| M-1 | 調査→構成→本文→ファクトチェック→pptx生成を一連で実行 | P2-P4 | 調査は実装(2-6)。構成以降は未 |
| M-2 | 2題材(Git/GitHub、AIエージェント)を同じ仕組みで | P2-P4 | 題材設定TOMLで2題材を同じ調査パイプラインに対応(実行結果待ち) |
| M-3 | 一次情報優先の調査と出典記録(URL/タイトル/取得日時) | P2 | 実装済(取得・検索・出典記録・鮮度)。2題材の実行結果待ち |
| M-4 | 主張抽出→支持/不支持/確認不能の判定、確認要箇所の一覧 | P3 | 未(設計済) |
| M-5 | テンプレのレイアウトで、編集可能要素のpptx(約30枚/題材) | P4 | 未(解析済) |
| M-6 | READMEの手順で再生成、保存記録からも再生成(replay/fallback) | P2-P7 | replay/fallbackを実装。README・Codespaces検証は未 |
| M-7 | 配布資料・生成pptxをコミットしない | P0- | 対策済(.gitignore+テスト) |
| M-8 | 転載しない、利用規約・robots.txt順守 | P2 | 実装済(robots・許可ドメイン・要点の直写し破棄) |
| M-9 | 効果の確認(目標水準・実測・ベースライン比較) | P1,P3,P6 | 目標案あり |
| M-10 | 機密情報をコミットしない | P0- | 対策済 |
| M-11 | README「最終課題での取り組み」節(5項目+所要時間・費用の目安) | P7 | 未 |
| R-1 | 画像化による見た目検査と自動修正 | P5 | 未 |
| R-2 | 講師向け確認レポート | P5 | 未 |
| O-4 / O-2 | 講師ノート / 図表の生成 | P4 | 未 |
| O-1 / O-3 | 部分更新 / コマンド実行検証 | P6(余力) | 未 |
| 提出 | 説明資料: 課題の捉え方、設計、全ページ画像(2題材)・修正前後、目標と結果、リスク対処、課題と改善案 | P7 | 未 |
| 評価観点 | CI/CDの導入、プロジェクトマネジメント、評価データ・モデルの選定理由 | 全期間 | CI稼働中 |

## 4. フェーズ計画と進捗(前倒し案 v2)
- [x] P0 環境・リポジトリ(12/12完了)
- [ ] P1 要件・設計・目標水準(12/12〜12/16)
  - [x] 1-1 無料枠の上限記録 / 1-2 テンプレ解析 / 1-4a design.mdコミット / 1-5 CI導入 / 1-6 課金設定 / 1-7 予算ガード / 1-8 回答一覧の反映 / 1-9 価格転記
  - [ ] 1-3 目標水準(暫定採用。Phase 3で見直し)
  - [ ] 1-4b 設計書の確定(ラベル付けモデル案への合意。異論なければ12/16に確定。長いページの節単位の証拠管理も反映)
- [ ] P2 調査・出典記録・フォールバック(12/12〜12/31)
  - [x] 2-1 llm.py / [x] 2-2 safety.py / [x] 2-3 fetch.py / [x] 2-4 search.py(URL書き換え) / [x] 2-5 sources.py(旧版ルール判定・content_date)
    いずれもテスト(51件成功)・実環境確認済(12/13 09:15)
  - [ ] 2-6 config.py・題材設定TOML・research.py・cli.py・pyproject(実装指示済・実行結果待ち。期待テスト数 65件)
  - [ ] 2-7 出典一覧の出力(docs/results/、メタデータのみ)と、題材2件の実行結果のコミット
  - [ ] 2-8 Tavily /usage と台帳の突合(反映遅延のため1時間以上後に確認)
- [ ] P3 構成・本文・ファクトチェック・評価セット(1/1〜1/14)(長いページの節分割、参考資料PDFの読み込み、評価セット作成)
- [ ] P4 pptx生成・講師ノート・図表(1/15〜1/28)
- [ ] P5 R-1見た目検査・R-2講師レポート(1/29〜2/2)
- [ ] P6 評価実験・余力でO-1,O-3(2/3〜2/9)
- [ ] P7 README・説明資料・再生成テスト(Codespaces)・提出前チェック(2/10〜2/15)
- 予備: 2/16〜2/22。年末年始は稼働が落ちる可能性があるためP2の終盤で調整

## 5. テンプレート解析メモ(値はコミットしない)
- 16:9 / レイアウト6種 / サンプル9枚 / 全スライドにノートあり(O-4で利用可)
- 本文用はタイトル付き2種、章タイトル用1種、プレースホルダなし2種。スライド番号はph idx=12
- 素材集(スライド2,3)は自由配置の図形(色分けボックス、番号丸、表3x3、吹き出し、3列、リード文)。フォントはMeiryo
- 正式版(12月末配布予定)で再解析し、差分を確認

## 6. 実Web調査メモ(12/13)
- git-scm.com/docs/git-branch(最新版): 見出しは「Latest version ▾ … last updated in 2.56.0」。本文にリリース日一覧(2.56.0 2026-09-28)。metaの公開日なし。Last-Modifiedはビルド日時
- 旧版ページ(/docs/<name>/<version>): 見出しは「Version x.y.z ▾ …」。最新版にある --forked / --delete-merged / --omit-empty が無い(古い仕様)
- user-manual は章立てが多く非常に長い(30,000字で切ると後半が漏れる)
- Tavilyの検索は版付きURLのみを返すことがある(include_domains指定時)
- docs.github.com/en/get-started/using-git/about-git: metaの公開日・更新日なし

## 7. コミット履歴(push済)
2706341 Initial / 9fe77d7 gitignore・env / 3ce21d2 deps / e3b4d78 worklog / 45cf6d8 ping / 5d39428 worklog /
0a8d803 template解析 / d046c73 worklog / f75019f smoke tests / 17f728f pytest設定 / d6f60b5 予算ガード /
ed68e2e 価格表・予算設定 / 96f4290 CI / a807451 詳細テンプレ解析 / d51bcd1 worklog / 4b8e162 design.md /
9507fd3 worklog / 7ffd3fa llm.py / ba3be41 llm_smoke・RPM設定 / 8bfee81 予算ガードのエラーメッセージ / d4084c6 worklog /
(safety・fetch・修正パッチのコミット群 〜815e3ac) / 6badd4f search.py / 90894ab search_smoke・Tavily設定 / 8ee629a worklog
テスト: pytest 51件成功(12/13 09:15)
未コミット(実装・指示済): search URL書き換え、sources旧版ルール判定、worklog、2-6一式(config・research・cli・題材TOML・pyproject・テスト)

## 8. 無料枠・費用メモ
- Gemini(3.1 Flash Lite、無料枠時): 15 RPM / 250K TPM / 500 RPD。現在は課金有効のプロジェクトで運用(上限は画面で再確認)
- Tavily: Researcher、月1,000クレジット(開発・評価で700程度を目安)。ローカル台帳 local_used=3(12/13 09:15時点)
- 1回の実行: LLM 150リクエスト以内、見積もり約70

## 9. 未解決・確認事項
- 課金設定の詳細(Tier表示、spend cap型予算の可否、プリペイド入金額)は報告なし。作業ログ上は「対応済」
- 2-6の実行結果(2題材の online / replay / fallback、スキップ理由、起点URLの404など)
- Tavily /usage の再確認(台帳と突合。開始時点2+台帳3=5の見込み)
- ラベル付けに使う別モデルの選定(同一プロバイダの別モデル+誤り注入ラベル案への合意) / 目標水準の根拠調査
- PDF(arXiv論文など)の取得方針(今回はHTMLのみ。arxivはabstractページを使用)
- docs.github.com など日付メタがないサイトの鮮度判定(content_dateが取れなければ unknown のまま確認要箇所に出す方針)
- Python 3.14採用の影響: READMEに明記、Codespacesで再生成テスト
- 週稼働の実態 / テンプレ正式版との差異 / 回答一覧の再確認(各Phase冒頭)

## 10. 履歴
- 12/2 計画作成 / 12/12 P0完了(約4日遅れ)
- 12/12 テンプレ解析、2ファイル再確認、Gemini無料枠のオプトアウト懸念→案A決定、CI・予算ガード・llm.py完成
- 12/13 safety.py・fetch.py・search.py・sources.pyを実装(2-2〜2-5)
- 12/13 実Webで、hidden_chars誤検出、Last-Modified=ビルド日時、Tavilyの版付きURL、LLMの旧版誤判定を発見し対応(pytest 51件成功)
- 12/13 チャットコードの添字崩れ・インデントずれを pytest / py_compile で検出し修正。確認コマンドを運用ルール化
- 12/13 2-6(題材設定・調査パイプライン・CLI)の実装指示