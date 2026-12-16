# VoxMate

**日本語** | [English](README.en.md)

ローカル音声認識・決定論的ファストパス・差し替え可能な AI エージェント（`agy` / `claude`）・VOICEVOX 音声合成を統合した、**クロスプラットフォーム＆マルチデバイス対応のパーソナル音声アシスタント** です。

PC・スマホ・Echo Show 5 で画面とアラームを同期しながら、時計・タイマー・SwitchBot 操作は 0 秒台で即答し、カレンダー・メール確認や複雑な会話は AI エージェントへ引き継ぎます。

## デモ・スクリーンショット

> [!NOTE]
> 表情・腕ポーズの変化、音素リップシンク、メッセージ送信、タイマー動作をまとめたデモです。

![VoxMate デモ](docs/screenshots/demo.gif)

| PC（ワイド画面） | Echo Show 5（`788×394`） |
| :---: | :---: |
| ![PC](docs/screenshots/pc.png) | ![Echo Show 5](docs/screenshots/echoshow.png) |

| スマートフォン（縦画面） | 設定パネル（音量分離・モデル選択） |
| :---: | :---: |
| ![Mobile](docs/screenshots/mobile.png) | ![設定画面](docs/screenshots/settings.png) |

## 対応キャラクター一覧（12キャラクター・23スタイル）

設定パネルからワンタップでキャラクター・口調を切り替えられます（選択に応じて AI の口調・テーマカラー・立ち絵も連動します）。

| アイコン | キャラクター | 対応スタイル | アイコン | キャラクター | 対応スタイル |
| :---: | :--- | :--- | :---: | :--- | :--- |
| <img src="docs/screenshots/icons/zundamon.png" width="32" alt="ずんだもん" /> | **ずんだもん** | ノーマル / あまあま / ツンツン | <img src="docs/screenshots/icons/goki.png" width="32" alt="後鬼" /> | **後鬼** | 人間ver. / ぬいぐるみver. |
| <img src="docs/screenshots/icons/metan.png" width="32" alt="四国めたん" /> | **四国めたん** | ノーマル / あまあま / ツンツン | <img src="docs/screenshots/icons/usagi.png" width="32" alt="中国うさぎ" /> | **中国うさぎ** | ノーマル / おどろき |
| <img src="docs/screenshots/icons/tsumugi.png" width="32" alt="春日部つむぎ" /> | **春日部つむぎ** | ノーマル | <img src="docs/screenshots/icons/zunko.png" width="32" alt="東北ずん子" /> | **東北ずん子** | ノーマル |
| <img src="docs/screenshots/icons/hau.png" width="32" alt="雨晴はう" /> | **雨晴はう** | ノーマル | <img src="docs/screenshots/icons/itako.png" width="32" alt="東北イタコ" /> | **東北イタコ** | ノーマル |
| <img src="docs/screenshots/icons/sora.png" width="32" alt="九州そら" /> | **九州そら** | ノーマル / あまあま / ツンツン | <img src="docs/screenshots/icons/ankomon.png" width="32" alt="あんこもん" /> | **あんこもん** | ノーマル / つよつよ / けだるげ |
| <img src="docs/screenshots/icons/whitecul.png" width="32" alt="WhiteCUL" /> | **WhiteCUL** | ノーマル / たのしい | <img src="docs/screenshots/icons/kobako.png" width="32" alt="ブイブイ・コバコ" /> | **ブイブイ・コバコ** | ノーマル |

## 主な機能

- **生きている相棒表現（豊かな表情・音素リップシンク）**:
  - LLM が文ごとの感情（`happy` / `shy` / `surprised` / `angry` / `sad` / `pale` / `playful` 等）を自動指定し、全12キャラクターの表情・腕ポーズ・控えめなモーションが文脈に合わせて連動
  - VOICEVOX の音素タイムラインに同期した「あ・い・う・え・お」＆全感情リップシンク、まばたき・傾聴仕草、キャラ固有ギミック（耳垂れ・後ろのおばけ連動等）を搭載
  - キャラ名での呼びかけに反応するウェイクワード＆ハイブリッド待機モードに対応
- **マルチデバイス対応 UI**:
  - **PC**: 統合入力バー（`Enter` で改行、`Cmd/Ctrl + Enter` で送信、紙飛行機送信アイコン）＋ 右側フルハイト立ち絵
  - **Echo Show 5**: コンパクトなフローティングマイク・キャンセルボタン、大型アラーム停止モーダル
  - **スマートフォン**: 背景立ち絵＋モバイル最適レイアウト
- **決定論的ファストパス (`fast_path.py`)**:
  - 現在時刻・日付、タイマー/アラーム登録・一覧・キャンセル、SwitchBot 単純 ON/OFF を LLM を通さず 0 秒台で即実行・音声返答
- **目覚まし対応アラーム ＆ 音量分離**:
  - **会話音量**（普段の会話・操作音・`reminder`）と **アラーム音量**（目覚まし・`alarm`）を独立して設定可能（スライダー操作時の試し鳴らし付き）
  - アラーム発火時は画面中央に大型「停止」モーダルを表示し、1 台で止めると接続中の全端末で連動停止
- **差し替え可能な AI バックエンド (`backends/`)**:
  - 環境変数 `VOXMATE_BACKEND` で `agy`（Antigravity CLI 常駐セッション）、`claude`（Claude Code CLI）、または `gemini`（公式 Gemini Developer API / `GEMINI_API_KEY`）を選択可能
- **ワークスペース分離 (`VOXMATE_WORKDIR`)**:
  - `VOXMATE.md`・`MEMORY.md`・`SOUL.md` を指定ワークスペースから自動読み込みするため、個人環境を別リポジトリに安全に分離可能
- **カレンダー・メール・スマートホーム連携（拡張テンプレート同梱）**:
  - SwitchBot（`sb` CLI による家電・プラグ操作）、Google カレンダー（予定の確認・登録）、メール検索・要約（送信禁止のプロンプトガード付き）のテンプレートを `examples/` に同梱しており、各自の CLI 環境に合わせてすぐ秘書機能を追加可能

## 構成

- **STT**: macOS Apple Silicon は `mlx-whisper`、Linux / Windows は `faster-whisper` を自動選択（`uv sync` で環境に応じて自動インストール） + Silero VAD。`VOXMATE_STT=amivoice` で AmiVoice API（`stt_amivoice.py`）へ切替可能
- **Fast-Path**: `fast_path.py`（時計・タイマー・SwitchBot キャッシュ照合）
- **LLM バックエンド**: `agy` / `claude` / `gemini` / 実験的な `muse`
- **TTS**: VOICEVOX Engine (`http://127.0.0.1:50021`) + Web Audio API ゲイン制御・音素同期リップシンク

---

## セットアップ手順

### 1. 前提環境

- macOS (Apple Silicon) / Linux / Windows
- Python 3.12+ / [`uv`](https://docs.astral.sh/uv/)
- `ffmpeg` / `jq`（`tools/sb`・`tools/timer` 利用時）
- AI バックエンド CLI（`agy` または `claude`）

### 2. クローンと依存パッケージの同期

```bash
git clone https://github.com/Naruto-Takahashi/voxmate.git
cd voxmate
uv sync
```

### 3. VOICEVOX Engine と立ち絵素材の配置

> [!IMPORTANT]
> 本リポジトリには、再配布不可の立ち絵素材および大容量の VOICEVOX Engine 本体は含まれていません。
> なお、立ち絵画像を配置しなくてもプレースホルダー表示（キャラクターカラーのアイコン枠）へ自動フォールバックするため、**VOICEVOX Engine を用意するだけで動作します**。

1. **VOICEVOX Engine のダウンロードと配置**:
   - **macOS (arm64)**:
     1. [VOICEVOX Engine Releases](https://github.com/VOICEVOX/voicevox_engine/releases) から `voicevox_engine-macos-arm64-*.tar.gz`（または `.zip`）をダウンロード
     2. 解凍したディレクトリの中身（`run` 実行ファイル等）を `voicevox/macos-arm64/` に配置（`./start.sh` が自動起動します）
   - **Linux / Windows**:
     - Docker 版または各 OS 版 VOICEVOX Engine を起動して `http://127.0.0.1:50021` で待ち受けさせます
     - Docker 例: `docker run --rm -p 50021:50021 voicevox/voicevox_engine:cpu-latest`
2. **立ち絵素材の配置（任意）**:
   - スクリーンショットのような立ち絵を表示したい場合は、配布元（[坂本アヒル氏 立ち絵素材配布ページ](https://tachie.net/u/3)）の利用規約に従って素材を入手し、`static/portraits/` に PNG を配置してください
   - 命名規則: `<asset>_{idle,speak,blink,happy,think,icon}.png`（例: `zundamon_idle.png`, `zundamon_icon.png`）

> [!TIP]
> `static/portraits/` が空の場合でも、右ペインにはキャラクターカラーの音声プレースホルダー、設定一覧にはイニシャルアイコンが表示され、リンク切れにならず利用できます。

### Muse バックエンド

`VOXMATE_BACKEND=muse` は公式 Gadget SDK を通じて Muse とテキストで会話します。録音は VoxMate が文字起こしし、返答は VOICEVOX が読み上げます。リアルタイム音声通話ではありません。

この連携は試験段階です。**新規ペアリングは VoxMate 単体では行えません。** Mac の Bluetooth（CoreBluetooth）は広告にメーカーデータを載せられず、iPhone の Muse アプリがファームウェア更新を要求して拒否するためです（実機で確認済み。詳しい原因は未特定で、メーカーデータ欠落が有力な仮説です）。次のいずれかでペアリングしてから、その情報を取り込みます。

- 公式 SDK が動く Linux 機（Raspberry Pi など）、Android の muse-echo、ESP32 ファームウェア

Muse アプリと [SDK トークン](https://gadgets.muse.ai/settings/sdk-tokens) を用意し、SDK の利用条件は [公式の手順](https://github.com/facebookincubator/muse-gadget-sdk/tree/66dd8c418700cb7f8a6503d8fd2e17be2524b841/linux) を確認してください。公式の通常サービスは端末操作を公開するため、次の会話専用サービスを使用してください。

```bash
bash tools/setup-muse.sh
# ペアリング済みの状態ディレクトリ（identity.json / pairing.json / sdk_token）を取り込む
~/.local/share/voxmate/muse-sdk/venv/bin/python tools/import_muse_pairing.py /path/to/state
# 別の端末で会話専用サービスを起動
~/.local/share/voxmate/muse-sdk/venv/bin/python backends/muse_service.py
# VoxMate を起動
VOXMATE_BACKEND=muse ./start.sh
```

`tools/experimental/` には Mac の Bluetooth で直接ペアリングを試した実験コードがありますが、動作しません。

状態ディレクトリは `~/.local/share/voxmate/muse`、ソケットはその中の `service.sock` です。変更する場合は両プロセスに同じ `MUSEGADGET_STATE_DIR` または `MUSEGADGET_SOCKET` を設定してください。認証情報を Git や他人に共有しないでください。同じペアリング情報を複数の稼働中サービスで共有すると更新が競合する可能性があります。
取り込みツールは、すでにペアリング済みの場合は既存データを上書きしません（上書きするなら `--force`）。

Muse 側の会話履歴は VoxMate のリセット操作では消去されません。Muse の返答は全体を受け取ってから読み上げます。モデル切替、ワークスペースの指示やキャラクター口調の適用、Muse からの端末操作はこの接続では対応していません。

### Echo Show 5 用の専用アプリ（任意）

`android/` は、`http://localhost:8000` を全画面で表示するだけの小さな WebView アプリです（Android 8 以降、権限はマイクのみ）。ブラウザのタブやアドレスバーがなく、画面を常時点灯にし、マイク許可は初回の 1 回で済みます。ページは Mac から `adb reverse` で配信されるため、`start.sh` の `adb reverse` が動いている必要があります。

```bash
cd android
JAVA_HOME=<JDK 17 以上> ANDROID_HOME=$HOME/Android/Sdk ./gradlew assembleRelease
adb install -r app/build/outputs/apk/release/app-release.apk
adb shell pm grant app.voxmate.echo android.permission.RECORD_AUDIO   # 任意: 許可ダイアログを省く
adb shell am start -n app.voxmate.echo/.MainActivity
```

署名は debug 鍵で、配布用ではありません。サーバーが未起動でも 3 秒おきに再読み込みします。

### 4. AI バックエンドの選択と起動

デフォルトは Antigravity CLI（`agy`）です。Claude Code を使う場合は `VOXMATE_BACKEND=claude`、公式 Gemini API（`GEMINI_API_KEY`）を使う場合は `VOXMATE_BACKEND=gemini` を指定して起動します。

```bash
# macOS（VOICEVOX Engine + VoxMate を一括起動）
./start.sh

# Claude Code を使う場合（macOS）
VOXMATE_BACKEND=claude ./start.sh

# 公式 Gemini API を使う場合（macOS）
GEMINI_API_KEY="your_api_key" VOXMATE_BACKEND=gemini ./start.sh

# Linux / Windows（外部で VOICEVOX Engine を起動済みの状態でサーバーを起動）
uv run python -m uvicorn server:app --host 127.0.0.1 --port 8000
```

起動後、ブラウザで `http://127.0.0.1:8000` にアクセスしてください。

#### Echo Show 5 / スマートフォンからの接続

- **Echo Show 5（USB デバッグ / adb）**: `start.sh` が `adb reverse tcp:8000 tcp:8000` を自動維持するため、Silk ブラウザから `http://localhost:8000` を開けます。
- **スマートフォン・他端末**: Tailscale Serve 等で `http://127.0.0.1:8000` を HTTPS 公開してアクセスするとマイク入力が利用できます。

> [!WARNING]
> 本アプリケーションにはログイン認証機能がありません。`--host 0.0.0.0` で公衆ネットワークや信頼できない LAN に直接公開せず、`127.0.0.1` + Tailscale Serve や `adb reverse` などプライベートな経路でのみ利用してください。

---

## オプション機能のセットアップ

### SwitchBot 連携 (`tools/sb`)

1. `.env`（または `SWITCHBOT_ENV_FILE` で指定したファイル）に SwitchBot API v1.1 の認証情報を記載します（`.env` は Git 管理外にしてください）。

```bash
SWITCHBOT_TOKEN="your_token"
SWITCHBOT_SECRET="your_secret"
```

2. デバイス一覧を取得してキャッシュを作成します。これにより音声・ファストパスから名前で操作できるようになります。

```bash
./tools/sb devices --refresh
```

### Muse Space をホームに表示（`/connect`）

Muse バックエンドでは、自分の Muse Space の情報をホーム右側のカードとして表示できます。追加と解除は PC のブラウザで `/connect` を開いて行い、Echo 側では「設定 → Muse連携」で表示するカードを切り替えます。

1. `/connect` で対象の Space と表示したい内容を入力し、生成された依頼文を Muse に送ります。Muse が Space にサーバーアクション `voxmateCard`（操作ボタンを使う場合は `voxmateRun` も）を追加します。
2. Muse が返した接続情報を貼り付けて接続テストを行い、Echo の実寸プレビューを確認して登録します。操作ボタンは個別に許可したものだけが表示されます。

接続設定は `space-settings.json` に保存され、Echo と PC で共有されます。書き込み API は同じオリジンからの要求だけを受け付けます。Echo に案内する URL は Tailscale Serve の公開先から自動で求め、`VOXMATE_CONNECT_URL` で上書きできます。

### ワークスペース・秘書機能の拡張 (`VOXMATE.md`)

`VOXMATE_WORKDIR`（デフォルト: `./chat_workspace`）内に `VOXMATE.md` や `MEMORY.md` を置くと、音声会話のシステムプロンプトへ自動的に組み込まれます。

- 汎用プロンプトのテンプレート: [`examples/VOXMATE.md`](examples/VOXMATE.md)
- カレンダー・メール・タイマー・SwitchBot 連携スキル例: [`examples/secretary-ops-template.md`](examples/secretary-ops-template.md)

### 環境変数一覧

| 変数名 | デフォルト値 | 説明 |
| :--- | :--- | :--- |
| `VOXMATE_BACKEND` | `agy` | AI バックエンド（`agy` / `claude` / `gemini` / `muse`） |
| `MUSEGADGET_STATE_DIR` | `~/.local/share/voxmate/muse` | Muse のペアリング情報とソケットの保存先 |
| `MUSEGADGET_SOCKET` | 上記の `service.sock` | Muse 会話サービスのソケット |
| `VOXMATE_MUSE_SESSION` | （空：メインチャット） | 指定した名前のサイドチャットへ送る。名前は決まった UUID に変換される（UUID を直接指定も可）。未作成なら最初のメッセージで作られる |
| `VOXMATE_CONNECT_URL` | （自動：Tailscale Serve の公開先） | Echo の「Muse連携」に案内する接続ページのベース URL（例: `https://host.example.ts.net`） |
| `VOXMATE_WORKDIR` | `./chat_workspace` | エージェントの作業ディレクトリ（`VOXMATE.md` 等を配置） |
| `AGY_MODEL` | `gemini-4-carbon-low` | `agy` 利用時の初期モデル |
| `CLAUDE_MODEL` | `""` | `claude` 利用時のモデル指定 |
| `VOICEVOX_URL` | `http://127.0.0.1:50021` | VOICEVOX Engine の URL |
| `VOICEVOX_SPEAKER` | `23` | デフォルトキャラクター ID（`23` は WhiteCUL、`3` はずんだもん） |
| `SWITCHBOT_ENV_FILE` | `.env` | SwitchBot 認証情報ファイルパス |
| `SWITCHBOT_CACHE_FILE` | `.cache/switchbot-devices.json` | SwitchBot デバイスキャッシュパス |

---

## クレジット・権利表記

- **立ち絵イラスト（スクリーンショット内）**: 坂本アヒル 氏（[立ち絵素材配布ページ](https://tachie.net/u/3) ほか VOICEVOX キャラクター立ち絵素材）
  - 各キャラクターの立ち絵素材は、配布元の利用規約に基づき本リポジトリには含めていません。
- **音声合成**: [VOICEVOX](https://voicevox.hiroshiba.jp/)
  - ずんだもん、四国めたん、春日部つむぎ、雨晴はう、九州そら、WhiteCUL、後鬼、中国うさぎ、東北ずん子、東北イタコ、あんこもん、ブイブイ・コバコ（各キャラクターの利用規約に準拠します）。

## ライセンス

- 本リポジトリのソースコードは [MIT License](LICENSE) のもとで公開しています（外部の音声・立ち絵素材の権利は各権利者に帰属します）。
