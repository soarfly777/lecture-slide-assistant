# ファクトチェック結果: GitとGitHubの使い方

- 出力日: 2026-12-23
- 判定モデル: gemini-3.6-flash
- 本ファイルは、主張の短い文・判定・出典のみを含み、根拠の抜粋やスライド本文は含まない
- 主張 35 件: 支持 35 / 不支持 0 / 確認不能 0(確認要箇所 4 件)

## 確認が必要な箇所

| スライド | 主張 | 判定 | 理由 | 出典 |
|---|---|---|---|---|
| 8 | Gitは分散型バージョン管理システムである | 支持 | 出典の鮮度: unknown | https://docs.github.com/en/get-started/using-git/about-git |
| 13 | コミットは特定の時点でのファイル状態を記録したスナップショットである | 支持 | 出典の鮮度: unknown | 講義資料 p18<br>https://docs.github.com/en/get-started/using-git/about-git |
| 17 | フォークは他人のプロジェクトを自分のアカウントにコピーする機能である | 支持 | 出典の鮮度: unknown | https://docs.github.com/en/get-started/using-git/about-git |
| 25 | プルリクエストはメインへの反映前にレビューを受ける仕組み | 支持 | 出典の鮮度: unknown | https://docs.github.com/en/pull-requests/get-started/pull-request-quickstart |

## すべての主張の判定

| スライド | 主張 | 判定 | 出典 |
|---|---|---|---|
| 3 | 講義目標はGit/GitHub、Linux、Dockerの基礎習得である | 支持 | 講義資料 p2 |
| 3 | 講義時間は座学30分、演習30分である | 支持 | 講義資料 p2 |
| 4 | add、commit、pushの役割を理解し、ブランチ運用を習得する | 支持 | 講義資料 p5 |
| 5 | git addは作業ディレクトリの変更をインデックスに追加する | 支持 | https://git-scm.com/docs/git-add |
| 5 | git commitはインデックスの変更をリポジトリに記録する | 支持 | 講義資料 p15<br>https://git-scm.com/docs/git-commit |
| 7 | ファイル名による管理は最新版の特定や変更追跡が困難である | 支持 | 講義資料 p9 |
| 8 | Gitは分散型バージョン管理システムである | 支持 | https://docs.github.com/en/get-started/using-git/about-git |
| 9 | Gitの操作フローはワークツリー、ステージング、ローカルリポジトリ、リモートリポジトリで構成される | 支持 | 講義資料 p12 |
| 10 | git commitコマンドはステージングエリアの変更を記録する | 支持 | 講義資料 p15<br>https://git-scm.com/docs/git-commit |
| 11 | git commit -aは追跡対象の変更を自動でステージングしてコミットする | 支持 | https://git-scm.com/docs/git-commit |
| 11 | git commit --amendは直前のコミットを修正する | 支持 | https://git-scm.com/docs/git-commit |
| 13 | コミットは特定の時点でのファイル状態を記録したスナップショットである | 支持 | 講義資料 p18<br>https://docs.github.com/en/get-started/using-git/about-git |
| 14 | コミットメッセージには、変更内容を簡潔にまとめたタイトルと、詳細な説明を記述することが推奨される | 支持 | https://git-scm.com/docs/git-commit |
| 15 | git commitを実行すると、インデックスにステージングされた変更のみがコミットされる | 支持 | https://git-scm.com/docs/git-add |
| 16 | git logでは過去のコミット履歴、コミットハッシュ、メッセージを確認できる | 支持 | 講義資料 p21 |
| 17 | フォークは他人のプロジェクトを自分のアカウントにコピーする機能である | 支持 | https://docs.github.com/en/get-started/using-git/about-git |
| 19 | Gitは手元のバージョン管理、GitHubはクラウドストレージである | 支持 | 講義資料 p25 |
| 19 | Gitはローカルとリモートの2階層構造である | 支持 | 講義資料 p26<br>講義資料 p27 |
| 20 | pushはローカルのコミットをリモートへ送る操作 | 支持 | 講義資料 p28 |
| 20 | pullはリモートの最新履歴をローカルに取り込む操作 | 支持 | 講義資料 p29 |
| 21 | ブランチを活用することで作業を独立して進められる | 支持 | 講義資料 p33 |
| 21 | git switchコマンドでブランチを切り替える | 支持 | 講義資料 p34 |
| 22 | git mergeでブランチを統合する | 支持 | 講義資料 p37 |
| 23 | 同じ行を異なる内容で編集するとコンフリクトが発生する | 支持 | 講義資料 p39 |
| 24 | コンフリクト解消にはgit addとgit commitを使用する | 支持 | 講義資料 p40 |
| 25 | プルリクエストはメインへの反映前にレビューを受ける仕組み | 支持 | https://docs.github.com/en/pull-requests/get-started/pull-request-quickstart |
| 26 | pwdコマンドで現在地を確認する | 支持 | 講義資料 p46 |
| 26 | lsコマンドでファイル一覧を表示する | 支持 | 講義資料 p47 |
| 26 | cdコマンドでディレクトリを移動する | 支持 | 講義資料 p48 |
| 27 | mkdirコマンドでディレクトリを作成する | 支持 | 講義資料 p49 |
| 27 | catコマンドでファイルの中身を表示する | 支持 | 講義資料 p50 |
| 27 | nanoコマンドでファイルを編集する | 支持 | 講義資料 p51 |
| 28 | cpコマンドでファイルを複製する | 支持 | 講義資料 p52 |
| 28 | mvコマンドでファイルを移動または改名する | 支持 | 講義資料 p53 |
| 29 | rmコマンドでファイルを削除する | 支持 | 講義資料 p54 |
