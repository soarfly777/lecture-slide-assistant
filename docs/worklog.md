# PJT05 作業ログ(講義資料作成支援ツール)
最終更新: 2026-12-23 10:45


## 1. 基本情報
- 案件: AIE2026 最終課題 PJT05(発注書 第1.0版 2026-11-23)。個人で取り組む
- リポジトリ: [https://github.com/soarfly777/lecture-slide-assistant](https://github.com/soarfly777/lecture-slide-assistant) (Public / Apache-2.0)
- 場所: C:\Users\inaba\Downloads\AIE\lecture-slide-assistant(配布物は ..\lsa_materials、Git管理外)
- 実行は必ずリポジトリ直下で行う(pytest.ini、.env、output/ の相対パスのため)
- 環境: Windows / VSCode / Python 3.14(venv) / LibreOffice導入済
- 期限: 提出受付 2027-01-25(月)〜 / 締切 2027-03-01(月)12:00。内部完了(必須+推奨+O-2+O-4)は 2/15(月)、コード凍結 2/22、提出目標 2/28
- 提出物: ①説明資料PDF(1ファイル、zip不可、動作がスクリーンショットで分かること) ②GitHubリポジトリURL(Public)
- 稼働: 標準 6h/週。計画上は 6〜10h/週(合計約87h。残業は約21h、週あたり+2h)
- 運用ルール(貼り付けの崩れ検出): 貼った後に pytest、py_compile、
  Select-String -Path src\lsa\*.py,tests\*.py -Pattern '\)\[\d\]', '"\[\d\]' を実行(正常な行は4行: analyze_template_detail 61 / fetch 305 / test_smoke 16-17)
- 運用ルール: インデントずれは py_compile で検出。VSCodeのインデントは「スペース: 4」。テストの追記は、直前のテストの末尾との間に空行2行、def は行頭から
- 運用ルール: 既存コードの置き換え指示は、名前(変数・関数・クラス)を Select-String で確認してから行う。内容を見ていない既存ファイルの全体置き換えは、先に全文を貼ってもらう
- 運用ルール: cli.py のようにコマンドを追加するファイルは全体置き換え。サブコマンドを追加したら lsa -h で確認(tests/test_cli.py が登録漏れを検出)
- 運用ルール: ファイルは保存してから git add / commit(未保存だと「変更なし」になる)。新規ファイルは git status の `??` が残っていないか毎回確認する
- 運用ルール: PowerShellで日本語ファイルを表示するときは Get-Content -Encoding UTF8
- 運用ルール: 記録の取得日時(retrieved_at)・取得ログの時刻はUTC。作業ログの日時はJST(UTC+9)
- 運用ルール: コミットは「意味のある変更1つ」ごと、作業した日は必ず push(全体概要 16ページ。履歴も評価の参考にされる)
- 運用ルール: 題材設定(allowlist・除外パターン・seed_urls)を変えたら、保存済みの出典記録・取得ログ・出典一覧・根拠の索引を再生成してから pytest を通し、コミットする(tests/test_consistency.py が設定と保存記録の食い違いを検出する)。再生成の手順: 記録(sources.jsonl・fetch_log.jsonl)を削除 → lsa research(2題材)→ lsa sources(2題材)→ lsa evidence(2題材)→ pytest
- 運用ルール: 新しい情報源を追加するときは、判断基準(利用条件・取得方法・出典と帰属の3点。docs/source_policy.md)を確認して表に記録してから allowlist に入れる
- 運用ルール: 生成物の本体(構成案・スライド仕様・pptx)は output/ に置き、コミットしない。配布資料の内容に基づく生成物は、チャットにも貼らない(指標・件数のみ共有する)。コミットするのは指標のみ(docs/results/)
- 運用ルール: 回答一覧(スプレッドシート)は各フェーズの冒頭で確認(12/20・12/22 に利用者が確認し、画像で共有。AIは自動取得できない)
- 運用ルール: worklog は毎回全文を渡して docs/worklog.md を丸ごと置き換える。長くなったら整理する(詳細な履歴は git log)


## 2. 決定事項
- 重点: 正確さ > 調査負担 ≒ スライド作成。将来、業務・私用へ転用できる題材非依存の設計
- 要件(12/19): 必須M-1〜M-11 / 推奨R-1,R-2 / 加点O-1〜O-4を目標。O-5,O-6は対象外。各機能の設計は docs/design.md 11章
  - 削減順(時間が足りない場合): O-1 → O-3 → R-1の画像入力LLM補正 → O-2を表と単純な図に限定 → 書き直しの繰り返し
  - O-3: Windowsではネットワークを遮断できないため、通信を伴うサブコマンド(clone / fetch / pull / push など)は実行せず -h で確認のみ
- LLM: Gemini(差し替え可能な抽象層)。生成は gemini-3.1-flash-lite(3.5 Flash Liteは別課題で使用中)。Bedrockは本案件で使用禁止(発注書 5・6章)
  - 標準のGemini API(Generate Content)を使う。確認済(12/19): llm.py:66 の generate_content のみ
  - 公式ドキュメントのサンプルに新しいAPI(interactions)とモデル名(gemini-4-hydrogen、gemini-3.6-flash)が出ている → Phase 3の開始時に、モデル一覧・価格・APIを再確認する
- ラベル付け・判定モデル(確定、12/13): 生成と同じ提供元(Google)の別モデル+誤り注入ラベルを基本。候補: gemini-3.6-flash(価格・利用可否はPhase 3開始時に確認)。限界は説明資料に記載
- 評価方法(人手のラベルなし。設計書 10章): ①誤り注入 ②題材1のコマンド・オプションの機械検証(git <コマンド> -h 等) ③2モデルのラベル一致率(不一致は「確認不能」として除外し件数を報告) ④LLM-as-a-JudgeはAB/BA・3回以上で一貫性と位置バイアスを測る
  - 人との一致(κ)は測れない。限界(同一提供元のモデル、注入誤りの検出しやすさ)は説明資料に明記。発注書4章の例は「自分で正誤を付けた評価セット」。人手なしを選んだ理由と限界を書く
- 目標水準(数値と根拠は docs/evidence/targets.md、設計書 10.1 に確定表):
  - 誤り検出: 再現率80%以上・誤検出率20%以下(下限は再現率70%)。判定モデル間 κ 0.6以上、位置バイアス 0.10未満
  - 出典: 付与率95%以上、出典が主張を支持する割合80%以上(下限70%)、一次情報70%以上。日付不明・1年超の出典は100%を確認要箇所に出す
  - 仕上がり: 自動修正後のはみ出し・重なり0件、テンプレ準拠100%、枚数30±3、1枚あたり文字数は参考資料のページ平均以下(Git 約221字、AIエージェント約455字)
  - 使いやすさ: PPTEval型(5段階)で Content・Design 3.3以上、Coherence 4.0以上、ベースライン比の勝率70%以上
  - 再現性: 3回再生成で検出率 ±10pt、枚数 ±3 / コスト: 1題材あたり30分以内、LLM 1.0 USD以下・150リクエスト以内、Tavily 100クレジット以内
  - 外部の根拠が弱い項目: 再現性、所要時間、1枚あたり文字数(利用場面から設定し、実測で妥当性を説明)
- 価格(2026-12-12確認): 3.1 Flash-Lite 入力 0.25 / 出力 1.50 USD per 1M tokens(出力は思考トークン含む)。費用実績: 累計 0.156458 USD(12/20 21:4x。構成案の実行後に更新)
- Gemini課金: 案A(PJT05専用プロジェクト pjt05-lsa)
  - 予算の4層: ①コード予算ガード(LSA_BUDGET_USD=3、80%で停止) ②AI Studio月次支出上限 4USD ③Cloud Billing spend cap型予算 3USD(50/80/100%通知) ④プリペイド残高 5USD(自動チャージはオフ。残高0で同じ請求先の全プロジェクトが停止)
  - 別課題のプロジェクトは同じ課金アカウントにリンクしない。第5週に予算(3USD)を見直す
- 学習利用・ログ(12/19 完了): 有償サービスのプロンプト・応答は製品改善に使われない(Gemini API追加利用規約)。pjt05-lsa の Billing Tier は有償、鍵の末尾4文字は一致。Storage(ログ保存)は無効化(利用者の報告)。データセットは作らない、Contributor Tier はオフ
  - 証跡: 鍵を隠したスクリーンショット(Billing Tier、Logs設定)→ README「利用条件」と説明資料の付録。保存先の報告は保留(説明資料の作成前までに用意)
  - 発注書10章: 配布資料についてAPIのオプトアウトに努める(努力義務)。上記が対応。参考資料をLLMに送る処理(構成案以降)はこの設定の後に行う
- 利用量の台帳: 既定 output/usage_ledger.jsonl。LSA_LEDGER_PATH で変更可(budget.py)
- 検索: 公式ドキュメント直接取得(基盤)+Tavily(補助、月1,000クレジット、basic=1/advanced=2)。コード上限 LSA_TAVILY_CREDITS=700/月、同一検索はキャッシュ、結果は許可ドメインのHTTPSのみ。Playwright/Computer Useは使わない
  - 欠かせない出典は seed_urls に入れて決定的にする。Tavilyの版付き・他言語・関連の薄いURLは url_rewrites と exclude_url_patterns で整理
  - Tavilyの使用量: ダッシュボード 35/1,000(12/20 21:5x)、台帳 33/700(差は約2。ダッシュボードを正とする)。再生成のたびに約3クレジット
- 回答一覧の要点(12/20・12/22 確認):
  - 12/07: 題材1の参考資料は「01_Git・GitHub_講義資料.pdf」、題材2は「第3回 講義資料.pdf」(Quriから取得して利用)。reference_files の設定と一致
  - 12/20: M-8 の「情報源が認める方法」は、対象サイトの利用規約と robots.txt が何を認めているかで決まる。運営・発注者は個別サイトの許可・不許可を判断しない(利用者が自分で確認して判断)。制限の不正な迂回は不可。判断が難しい場合は、その方法での取得を控える
  - 12/21(anthropic.com の公開ブログについての回答): 取得を認めているか自分で判断できない場合は、その方法での自動取得をしない。M-8 の「転載しない」と「情報源が認める方法で取得する」は別の条件で、取得頻度が低いこと・1ページ程度・本文を保存しないことは後者の根拠にならない。情報源と取得方法は、利用規約で認められていると自分で確認できるものを選ぶ。利用した情報源と利用条件は README に記載する(発注書 5章・10章、11/26 の回答)
  - 11/30 まで: 一般向けに契約できる有償サービスは、自己負担・自作コード制御なら可(費用と依存度も評価対象、必要性を示す、READMEに利用条件) / AI・ツール利用を制限するサイトの制限を迂回するツールは不可(判断が難しければComputer Useは使わない) / フォールバックモードを実装し再現できればM-6を満たす
- 情報源の判断基準(12/22 明文化。docs/source_policy.md): 取得してよいのは、①利用条件 ②取得方法(利用規約と robots.txt(Disallow・Crawl-delay を含む)が自動取得を認める。迂回しない) ③出典と帰属の記録 を自分で確認し、説明できる情報源だけ。確認できない・判断が難しい場合は取得しない
- 情報源の方針(12/20 決定・実施済): openai.com 系、anthropic.com、git-scm.com の書籍(/book)は取得しない。取得しない情報源の内容は、スライドの根拠にしない。参考資料(講義資料)に同じ内容があれば参考資料を根拠にし、根拠が取れない主張は「確認できない」として講師の確認に回す。ローカルのキャッシュ(data/cache/web、data/cache/llm)も再生成の前に削除した(12/20)
- 再点検の結果(12/22・12/23): arxiv.org は robots.txt の Crawl-delay 15 に合わせて間隔を15秒に変更(5973aed)。docs.github.com は利用者の判断(12/23)で取得を継続(A。規約の解釈が制限的だと明確になったら github/docs リポジトリ(CC BY)に切り替える)。git-scm.com /docs はリファレンスマニュアルが GPL で確認済み。ai.google.dev、modelcontextprotocol.io は問題なし
- 題材設定(12/20 コミット済 359e4ab・f9e0277)
  - ai_agent: allowlist・primary_domains は arxiv.org / ai.google.dev / aistudio.google.com / modelcontextprotocol.io。exclude_url_patterns に community.openai.com・openai.com・anthropic.com・ar5iv・pdf。seed_urls は Gemini 2件、MCP 1件、arXiv 5件。max_sources 12
  - git_github: exclude_url_patterns は '/contributing/'、'^https://git-scm\.com/book/'、'^https://git-scm\.com/docs/[^/]+\.html$'。seed_urls は git-scm /docs 8件と docs.github.com 4件。max_sources 14
- 実行モード(実装済): online(検索+起点URL) / fallback(起点URLのみ。Tavily不要) / replay(保存済み出典記録のみ。鍵・ネットワーク不要、新規クローンで確認済)
- コマンド(実装済): lsa research --topic <toml> --mode <online|fallback|replay> / lsa sources --topic <toml> / lsa refdoc --topic <toml>(本文は出力しない) / lsa evidence --topic <toml> [--dry-run] / lsa outline --topic <toml> [--show] [--cache-tag <tag>](12/23 作成、コミット待ち)。全工程の lsa run はPhase 4で追加
- 現在の出典(12/20、コミット済 16fb4b1・b2008ac): ai_agent 12件(arXiv 9、Gemini 2、MCP 1) / git_github 14件(GitHub Docs 5、git-scm /docs 9)。一次情報 100%。openai.com・anthropic.com・書籍・ar5iv・.html の記録は 0件。取得ログはすべて recorded / robots allowed
  - ai_agent の arXiv: 2210.03629(ReAct)、2304.03442(Generative Agents)、2310.08560(MemGPT)、2602.02704(InfMem)、2604.14228、2605.16233、2608.30177、2609.11060、2611.00779。鮮度 ok 5〜6 / stale 3 / unknown 3〜4、指示らしい文面の検出 2件(Gemini 2ページ)
  - git-scm /docs はすべて関連度3(閾値ぎりぎり)。Phase 3で、使う出典を関連度4以上に絞る方針を検討
- 調査パイプライン(research.py): URL正規化 → URL除外 → 取得 → 最終URLで重複除去 → 旧版除外(ルール) → 短すぎる本文除外 → LLMで要約・関連度(0〜5)・旧版判定(不正出力は温度を上げて1回再試行) → LLM旧版は除外 → 関連度3未満は除外 → 記録保存 → 取得ログ保存
- 出典記録: data/records/<題材ID>/sources.jsonl(コミットする。メタデータと言い換えた要点のみ。本文は保存せずSHA-256のみ)。出典ID は "S" + URL(#以降と末尾の / を除く)の SHA-1 の先頭8桁。content_sha256 は取得本文のSHA-256。フィールドとスキップ理由は設計書 5章
  - 要点は日本語に言い換え、原文30字以上の一致は破棄(M-8)。旧版判定は3層(URLパターン / 本文の「Version x.y.z ▾ … last updated in」/ LLM)。content_date はLLM抽出の日付が本文に実在する場合のみ採用。arXivはURLのIDから年月を推定
  - 要約に渡す本文は30,000字で切る → 長いページの後半は要約に反映されない(節単位の根拠IDで補う)
- 取得ログ: data/records/<題材ID>/fetch_log.jsonl(コミットする。直近の実行の結果を上書き)。出典一覧: docs/results/<題材ID>/sources.md(lsa sources で生成、コミットする)
- 鮮度ラベル: archived_version / stale(1年超) / ok / unknown。HTTPのLast-Modifiedは使わない。基準日 = 公開日・内容の日付・更新日(modified_source が meta のときだけ)のうち最も新しい日。365日超で stale
  - docs.github.com / ai.google.dev(.md) / MCP は日付が取れず unknown のことがある → 注意に「日付不明のため講師が確認」。arXiv abs は提出日から判定(ReAct、Generative Agents、MemGPT は stale)
- 情報源の利用方針: docs/source_policy.md(4be80ae、12/23)。判断基準、運営の回答(12/07・12/20・12/21)、ドメイン別の表
- 取得できる型: text/html, application/xhtml+xml, text/plain, text/markdown。PDFは未対応(Web上のPDFのURLは題材設定で除外)。参考資料PDFは pypdf で読む
- Geminiのドキュメント: ai.google.dev/gemini-api/docs/<name>.md.txt を起点にすると aistudio.google.com/docs/<name>.md へリダイレクトされ整形済みMarkdownが取れる(拡張子なしはJSで本文を作るため空)。冒頭の「AI Agent Context」は指示らしい文面として検出し、従わない。MCPのドキュメントは版付きURLにリダイレクトされ、取得した版は記録に残る
- 参考資料の扱い(実装済 1326ddd): LSA_MATERIALS_DIR(リポジトリ外)から読み、ページ単位でテキスト化し data/cache/refdocs(<ファイルのSHA-256>.json)にキャッシュ(コミットしない)。実装: src/lsa/refdoc.py(RefPage(doc, page, text)、load_reference_pages、summarize)、tests/test_refdoc.py(5件)、tests/test_cli.py(3件)
  診断(12/19): 01_Git・GitHub_講義資料.pdf 55ページ・12,164字(約221字/ページ)・文字が少ないページ 1,4,7,13,23,31,35,42,44 / 第3回 講義資料.pdf 71ページ・32,291字(約455字/ページ)・文字が少ないページ 5,18,22,37,49(図・表紙・章扉が中心。3-1bの候補)
- スライド生成: レイアウトから作り、素材集の図形を実行時に複製する部品方式。テンプレ由来の値は定数化しない。リポジトリに置くのは「役割と図形の対応表」のみ
- 外部Webの文章は「データ」として扱い、含まれる指示に従わない(safety.py: strip_hidden_chars、scan_injection、wrap_untrusted(text, source_id, max_chars=12000)、UNTRUSTED_SYSTEM_NOTICE)
- 取得処理(fetch.py、class Fetcher): HTTPSのみ、許可ドメインのみ、プライベートIP拒否、robots.txt確認(取得不能は拒否、404は制限なし)、リダイレクトは1段ずつ再確認(最大3回)、2MBまで、UAにリポジトリURL。間隔: _throttle(host)(242行付近)で、arxiv.org(サブドメインを含む)は15秒(robots.txt の Crawl-delay)、他は min_interval(既定1秒)の大きい方。tests/test_fetch_interval.py(4件)
  - Web本文のキャッシュ: data/cache/web/<normalize_url(URL)のSHA-256>.json。内容は FetchedPage(url, final_url, title, text, published_at, modified_at, retrieved_at, injection_flags, modified_source)
- キャッシュ(data/cache/、コミットしない): llm / search / web / refdocs。取得処理を変えたとき、または取得しない方針の情報源を外したときは web と llm を消して再取得(search は残す)
- LLMクライアント(llm.py): LLMClient.generate(prompt, *, system=None, json_mode=False, temperature=0.2, cache_tag="default") -> LLMResult(text, input_tokens, output_tokens, cached)。Backend(Protocol).generate(*, model, prompt, system, json_mode, temperature)。LLMClient(backend, model, price, guard, cache_dir, rpm=12, max_retries=4, clock, sleep)。呼び出し前に予算ガード確認、既定12 RPM、429/5xxは指数バックオフで最大4回、応答はdata/cache/llmにキャッシュ(キーは model・prompt・system・json_mode・temperature・cache_tag)。テスト用のフェイク: tests/test_sources.py の FakeBackend と make_llm(BudgetGuard(limit_usd=100.0, ledger_path=...)、Price(1.0, 2.0)、rpm=600)
- LLMの出力の検証の書き方(sources.py): _parse_json(コードフェンスの除去、list 1件の展開) → _validate(型の検査)。不正は ValueError。呼び出し側は温度を上げて1回再試行
- cli.py: cmd_research / cmd_sources / cmd_refdoc / cmd_evidence / cmd_outline と main(argparse のサブコマンド)。サブコマンドの追加は全体置き換え
- モジュール構成は設計書 4章。実装済: config / llm / budget / safety / fetch / search / sources / research / report / refdoc / cli / evidence。作成済み(コミット待ち): outline。予定: write / factcheck / build_pptx / render / visual_check(標準ライブラリ inspect と同名を避ける) / review_report(R-2) / sandbox(O-3と機械検証) / update(O-1)
- パッケージ設定(pyproject.toml): setuptools、requires-python >=3.11、dependencies = google-genai / tavily-python / python-pptx / python-dotenv / requests / pypdf、scripts: lsa = lsa.cli:main、dev = ["pytest"]。R-1の画像化で追加の依存が必要なら第8週に追記
- 整合性テスト(tests/test_consistency.py。13件。設定と保存記録の整合も検査)。CI: GitHub Actions(.github/workflows/ci.yml、pytest)。緑(12/23 確認)
- .env 必須項目: GEMINI_API_KEY, TAVILY_API_KEY, LSA_MATERIALS_DIR, LSA_SOFFICE_PATH, LSA_BUDGET_USD, LSA_BUDGET_STOP_RATIO, LSA_LLM_RPM, LSA_TAVILY_CREDITS。任意: LSA_LEDGER_PATH
- 設計書: docs/design.md v1.0.2(252903b、12/23)。12章構成。構成案(outline)の仕様は、実行結果を見てから v1.0.3 で5章に反映する予定
- 3-2 根拠ID・節分割(LLMなし、費用0。12/23 完了、コミット済 0e16877・9f13cb1)
  - 根拠の種類: ① ref:<題材ID>:p<ページ>(参考資料のページ。複数なら ref:<題材ID>:d<資料番号>:p<ページ>。文字のないページは対象外) ② <出典ID>#s<番号>(Web出典の節。見出し行(#)と最大1,500字で分割) ③ <出典ID>#k<番号>(保存済みの要点。replay でも使える)
  - 索引: data/evidence/<題材ID>/index.jsonl(コミット済。ID・種類・出典・位置・文字数・SHA-256のみ)。git_github 370件(ref 55 / section 231 / point 84)、ai_agent 750件(ref 71 / section 607 / point 72)。Webキャッシュがない環境(新規クローン)では lsa evidence --dry-run のみ(索引を上書きしない)
- 3-3 構成案(outline.py。12/23 作成、実行結果の報告待ち)
  - 生成: 参考資料のページ(ID付き、1ページ最大2,500字)と出典の要点(#k。wrap_untrusted で隔離)を入れたプロンプトで、LLM を1回呼ぶ(json_mode、温度 0.2。再試行は 0.3、cache_tag に -retry)。最大2回
  - 出力(Outline): slides[no, role(cover/chapter/body/summary), title, purpose, key_message, evidence_ids, volatility(high/low)]。no は連番に振り直し。索引にない根拠IDは除外して件数を記録
  - 機械検証(check_outline): 枚数が目標±3、1枚目が cover、最後が summary、body に有効な根拠IDが1つ以上、タイトルの重複なし(メッセージにはスライド番号のみ。タイトルを含めない)、除外したIDの件数。問題があれば、問題点を足して1回だけ再試行
  - 指標(compute_metrics): 枚数、役割の内訳、参考資料ページの利用率、要点の利用数、high の枚数、除外ID数
  - 出力先: 本体は output/outline_<題材ID>.json(コミットしない)。指標は docs/results/<題材ID>/outline_metrics.md(コミットする。タイトルを含めない)。--show で手元に一覧を表示(貼り付け不要)
  - テスト: tests/test_outline.py(15件。フェイクLLM。再試行、隔離、指標にタイトルが入らないこと)


## 3. 要件トレーサビリティ
| 要件 | 内容 | Phase | 状態 |
|---|---|---|---|
| M-1 | 調査→構成→本文→ファクトチェック→pptx生成を一連で実行 | P2-P4 | 調査・参考資料の読み込み・根拠ID(3-2)は実装済。構成案(3-3)は作成済(実行結果の報告待ち)。本文以降は未(設計書で設計済) |
| M-2 | 2題材を同じ仕組みで | P2-P4 | 題材設定TOMLで2題材を同じ調査パイプライン・参考資料の読み込み・根拠の索引・構成案で実行(予定) |
| M-3 | 一次情報優先の調査と出典記録、出典一覧の出力 | P2 | 実装済。日付不明(unknown)は講師確認として注意に出す |
| M-4 | 主張抽出→支持/不支持/確認不能の判定、確認要箇所の一覧 | P3 | 未(設計済。根拠IDと候補の絞り込みの土台は3-2で実装済) |
| M-5 | テンプレのレイアウトで、編集可能要素のpptx(約30枚/題材) | P4 | 未(解析済) |
| M-6 | READMEの手順で再生成、保存記録からも再生成 | P2-P7 | replay/fallback実装・実行済(新規クローンで確認済 12/13)。README・Codespaces検証は未 |
| M-7 | 配布資料・生成pptxをコミットしない | P0- | 対策済(.gitignore+テスト+追跡ファイルのテスト)。根拠の索引にも本文を入れない。構成案の本体(output/)もコミットしない |
| M-8 | 転載しない、利用規約・robots.txt順守、情報源が認める方法で取得 | P2 | 完了(判断基準の明文化 12/22、全ドメインの再点検 12/23、arxiv.org の15秒、docs.github.com は利用者の判断で継続)。取得しない: openai.com 系・anthropic.com・書籍。README に利用した情報源と条件を記載(P7) |
| M-9 | 効果の確認(目標水準・実測・ベースライン比較) | P1,P3,P6 | 目標水準・根拠・評価方法は設計書で確定。実行IDの集計(2-14)が必要 |
| M-10 | 機密情報をコミットしない | P0- | 対策済(.env.exampleの鍵は空。追跡ファイルのテスト)。証跡画像は鍵が写っていないことを確認してから扱う |
| M-11 | README「最終課題での取り組み」節(①内容 ②機能 ③再生成手順 ④情報源・外部サービスと利用条件 ⑤評価してほしい点) | P7 | 未(毎週少しずつ)。④の学習利用・ログ設定と情報源の利用条件は事実が確定 |
| R-1 | 画像化による見た目検査と自動修正 | P5 | 未(設計済。第8週) |
| R-2 | 講師向け確認レポート | P5 | 未(設計済。第7週) |
| O-1 | 部分的な更新 | P6 | 未(設計済。第9〜10週) |
| O-2 | 図表の生成 | P4 | 未(設計済。第7週) |
| O-3 | コマンド・コードの実行による検証 | P6 | 未(設計済。基盤は第5週、完成は第9週) |
| O-4 | 講師ノートの生成 | P3-P4 | 未(設計済。第3週) |
| 提出 | 説明資料①〜⑥(課題の捉え方・設計・2題材の全ページ画像(修正前後)・目標水準と結果・誤りが残るリスクへの対処・工夫と課題)。リポジトリに出典一覧とファクトチェック結果(確認要箇所の一覧を含む) | P7 | 未(毎週少しずつ)。取得しなかった情報源と理由は②・⑤に記載 |
| 評価観点 | 要件定義・設計 / 開発・実装・検証 / 成果の報告 | 全期間 | CI緑、整合性テスト、設計書、方針文書、目標水準の根拠。作業ログ・コミット履歴が過程の記録 |
| 8章 | 外部情報の取り込みリスク(指示に従わない)、著作権・利用規約への配慮 | P2-P3 | 隔離・検出ログ・方針文書を実装。構成案でも外部由来の要点を隔離し、テストで確認。Phase 3でプロンプトインジェクション入りの入力のテストを追加 |


## 4. フェーズ計画と進捗(再計画 12/19 22:34。計画約87h、内部完了 2/15、コード凍結 2/22)
| 週 | 期間 | 時間 | 内容 |
|---|---|---|---|
| 1 | 12/19〜12/25 | 6h | P1・P2・P2b・P2c・3-2 は完了(12/23)。3-3(構成案)を前倒しで実装(コミット待ち)。残りは実行結果の確認と、3-4 の設計メモ |
| 2 | 12/26〜1/1 | 6h | 3-3 の仕上げ(構成案の品質確認とプロンプトの調整)、3-4 スライド仕様の設計・実装の着手 |
| 3 | 1/2〜1/8 | 8h | 3-4 スライド仕様(本文、主張ごとの根拠ID、講師ノート=O-4) |
| 4 | 1/9〜1/15 | 8h | 3-5 ファクトチェック、3-6 書き直し |
| 5 | 1/16〜1/22 | 8h | 3-7 評価セット(誤り注入、2モデルのラベル)と指標、機械検証ランナー(O-3共通)、正式テンプレートの再解析、LLM予算の見直し |
| 6 | 1/23〜1/29 | 9h | pptx生成のコア(表紙・章・本文・表)、ベースライン生成。1/25に提出ページの案内を確認 |
| 7 | 1/30〜2/5 | 10h | O-2 図表の生成、R-2 講師向け確認レポート |
| 8 | 2/6〜2/12 | 10h | R-1、lsa run、3回再生成での評価、2-14 実行IDの集計 |
| 節目 | 2/15(月) | - | 内部完了(必須+推奨+O-2+O-4)。評価実験の結
