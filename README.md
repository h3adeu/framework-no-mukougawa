# フレームワークの向こう側 — サンプルコード

**書籍「フレームワークの向こう側」**（Vol.1〜Vol.3）で登場するサンプルコードを、
読者が手元でそのまま実行・検証できる形にまとめたリポジトリです。

Django や FastAPI でアプリは作れるが内部の流れは曖昧——そんな開発者に向けて、
HTTP・ソケット・WSGI・ASGI・並行処理・本番デプロイまでを、**最小限の実装を積み重ねて**
解き明かします。ここに置いてあるのは、その積み重ねの一つひとつです。

| 巻 | テーマ | ソースの場所 |
|----|--------|-------------|
| **Vol.1** HTTP/WSGI/ASGI 基礎 | TCP ソケットから WSGI/ASGI サーバを自作する | `src/docs/` |
| **Vol.2** Django/FastAPI の内部構造 | フレームワークの中身を自作ミニ実装で再現する | `src/docs-framework/` |
| **Vol.3** Web システム設計と運用 | 本番サーバ構成・並行処理・デプロイ | `src/docs-system/` |

> サンプルは書籍の本文が引用しているものと同一です。**第三者フレームワーク（Django・FastAPI 等）を
> インストールしなくても動く**よう、Vol.2 の内部構造は「実物を使わない自作ミニ実装」で再現しています。

## 必要な環境

| ツール | バージョン | 用途 |
|--------|-----------|------|
| [uv](https://docs.astral.sh/uv/) | 最新版 | Python パッケージ管理・実行 |
| Python | 3.12 以上 | 全サンプル（uv が自動で用意します） |

`uv` さえ入っていれば、Python 本体やライブラリは `uv` が自動で揃えます。

```bash
# uv の導入（未インストールの場合）
curl -LsSf https://astral.sh/uv/install.sh | sh
```

## セットアップ

```bash
# 1. クローン
git clone https://github.com/<your-account>/framework-no-mukougawa.git
cd framework-no-mukougawa

# 2. 依存関係の取得（.venv を作成し、テスト用の pytest も含めて同期）
uv sync
```

以降のコマンドはすべて `uv run` 経由で実行します（`.venv` を明示的に有効化する必要はありません）。

## サンプルの実行

### Vol.1 — 自作 HTTP/WSGI サーバ

`src/docs/part1/` に、素の TCP ソケットから段階的に育てていくサーバ群があります。
起動したら別ターミナルから `curl http://127.0.0.1:8000/` で確認してください（`Ctrl+C` で停止）。

```bash
# 最小の TCP サーバ
uv run python src/docs/part1/minimal_server.py

# 段階的に機能を足した HTTP サーバ（v1 → v4）
uv run python src/docs/part1/server_v1.py
uv run python src/docs/part1/server_v4.py

# 最小の WSGI アプリを wsgiref で動かす
uv run python src/docs/part1/run_hello.py

# environ（WSGI がアプリに渡す環境）をそのまま表示する
uv run python src/docs/part1/run_environ_dump.py
```

### Vol.2 — フレームワーク内部の自作ミニ実装

`src/docs-framework/part2/` の各ファイルは、Django / Starlette / FastAPI の中核部分を
最小コードで再現した「自作ミニ実装」です。単体で起動するタイプではなく、**テストで振る舞いを
確認**する形になっています（下記「テスト」参照）。中身を読みながら、対応するテストを動かすと理解が進みます。

```bash
# 例: Django の URL ルーティング相当（d3）のミニ実装を検証する
uv run pytest tests/samples/test_d3_mini_router.py -v

# 例: FastAPI の依存性解決（s5）のミニ実装を検証する
uv run pytest tests/samples/test_s5_mini_solver.py -v
```

### Vol.3 — 本番サーバ構成（任意）

`src/docs-system/` には Gunicorn の設定例などがあります。実際に本番サーバを起動して
試す場合は、追加の依存（Gunicorn / Uvicorn）を入れます。

```bash
# 本番サーバ系の依存を追加
uv sync --extra servers

# Gunicorn を設定ファイル付きで起動する例（アプリは各自の ASGI/WSGI アプリを指定）
uv run gunicorn -c src/docs-system/part3/gunicorn.conf.py <your_app>:application
```

## テスト

サンプルの振る舞いは、コードを一切改変しない **characterization test**（外側から挙動を固定する
テスト）で検証しています。全テストの実行:

```bash
uv run pytest
```

特定の巻・ファイルだけ実行する例:

```bash
# 詳細表示
uv run pytest -v

# Vol.1 のサーバスクリプト統合テストだけ
uv run pytest tests/samples/test_server_scripts.py -v

# 1 ファイルだけ
uv run pytest tests/samples/test_d1_mini_handler.py
```

> テストの一部は `127.0.0.1:8000` でサーバを起動して TCP 応答を確認します。
> 同ポートを使う別プロセスが動いていないことを確認してから実行してください。

## ディレクトリ構成

```text
framework-no-mukougawa/
├── src/
│   ├── docs/              # Vol.1: HTTP/ソケット/WSGI/ASGI 基礎
│   │   ├── part1/         #   本編サンプル（自作サーバ群）
│   │   └── appendix/      #   付録サンプル
│   ├── docs-framework/    # Vol.2: フレームワーク内部の自作ミニ実装
│   │   └── part2/         #   Django(d*) / Starlette・FastAPI(s*) / 境界(b*)
│   └── docs-system/       # Vol.3: 本番サーバ・運用
│       ├── part3/
│       └── appendix/
├── tests/
│   └── samples/           # 各サンプルの characterization test（+ conftest.py）
├── pyproject.toml         # 依存関係（uv）
└── README.md
```

## ライセンス

このリポジトリのサンプルコードは [MIT License](LICENSE) で公開しています。
学習・改変・再利用は自由です。書籍本文の著作権はこれに含まれません。
