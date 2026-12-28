# platform / iOS

iOS アプリならフレームワーク（SwiftUI・Compose Multiplatform の iOS ターゲットなど）に依らず同じになる構成: 受け口への届かせ方・Debug ビルドだけに入れる仕組み・Release の検査。画面側の作り方はフレームワークのファイル（`references/catalog.md` §1）。

検証状況: SwiftUI（`references/frameworks/swiftui.md`）と Compose Multiplatform の iOS ターゲット（`references/frameworks/cmp.md`）で、下の構成を iOS 26.2 シミュレータ・Xcode 26.2 で確かめた。実機（LAN 越し・ATS）・`.ipa`（archive）での検査・UIKit だけのアプリは未検証。

ひな形: `assets/templates/platforms/ios/config/`（`Feedback.Debug.xcconfig`・`Info.plist.feedback-fragment.xml`。**target に入れない**。プロジェクトの `Config/` などに置く）

## 1. 受け口に届かせる

端末からリポジトリには書けないので、開発機の HTTP の受け口（`references/platforms/receiver-node.md`）に 1 件ごとに `POST /__feedback` する。

| つなぎ方 | 受け口の URL（端末から） | 確かめたこと |
|---|---|---|
| シミュレータ | `http://127.0.0.1:7373/__feedback`（`localhost` も可） | ATS の例外なしで届いた |
| 同じ LAN の実機 | `http://<開発機の LAN の IP>:7373/__feedback`（受け口は作業中だけ LAN に出し、トークンを必須にする。`references/concepts/architecture.md` §6） | 未検証。Debug の xcconfig の `FEEDBACK_ENDPOINT` を LAN の IP にする。ATS の例外（`NSAllowsLocalNetworking` など）とローカルネットワークの許可（`NSLocalNetworkUsageDescription`）が要るかは確かめていない。要るなら §2 の Info.plist の断片にだけ置く |

シミュレータで別の送信先を試すときは `SIMCTL_CHILD_FEEDBACK_ENDPOINT=http://localhost:7374/__feedback xcrun simctl launch <udid> <bundle id>`（Info.plist より優先）。

## 2. Debug ビルドだけに入れる

- **コードは `#if DEBUG`**。Release でも呼ばれる入口（部品に名前を付ける修飾など）は Release で no-op にする（`-> Self` で返すと、名前の文字列もシンボルも残らなかった。`-> some View` で `self` を返す形では、Release のシンボル表に名前が残った）。呼ぶ側の設定も `#if DEBUG` で囲む。
- **送信先は Debug の構成だけ**:
  1. `config/` の 2 枚を、target の外（例: `Config/`）に置く。Xcode 16 以降の同期フォルダ（`PBXFileSystemSynchronizedRootGroup`）にひな形のフォルダを丸ごと入れると、断片の xml がリソースとして Release の `.app` に入った。
  2. Debug の xcconfig を用意する。新しいプロジェクトには無いので、`Config/Debug.xcconfig` を作って `#include "Feedback.Debug.xcconfig"` と `FEEDBACK_ENDPOINT = http:/$()/127.0.0.1:7373/__feedback` の 2 行を書き（xcconfig は `//` がコメントになる）、project か target の **Debug の構成ファイル**（Build Settings の Based on Configuration File。pbxproj では `baseConfigurationReference`）に指定する。Release には何も指定しない。
  3. target の Build Settings で `INFOPLIST_PREPROCESS = YES`（Debug・Release の両方。Release で `#ifdef` の行を消すため）。
  4. Info.plist の `<dict>` に断片の `#ifdef FEEDBACK_MODE … #endif` を足す。`GENERATE_INFOPLIST_FILE = YES` と併用でき、生成分と合わさる。Info.plist が無い target は、空の Info.plist を **target の外**（`Config/Info.plist`）に作って `INFOPLIST_FILE` に指定する（同期フォルダの中に置くと「Multiple commands produce」になる）。断片のコメントは ASCII のままにする（全角の文字があるとプリプロセッサが警告を出す）。
- 開発機への http を許す設定（ATS の例外・`NSLocalNetworkUsageDescription`・`NSBonjourServices`）を置くなら、断片の `#ifdef FEEDBACK_MODE` の中だけ。
- **確かめる**: `xcodebuild -scheme <S> -configuration Release -sdk iphonesimulator -derivedDataPath build CODE_SIGNING_ALLOWED=NO build` のあと `bash "${CLAUDE_SKILL_DIR}/scripts/check-ios-release.sh" build/Build/Products/Release-iphonesimulator/<App>.app "<部品の名前>"`。`check-no-feedback-in-prod.sh` に加えて、Info.plist のキー（`FeedbackEndpoint`・ATS の例外・`NSLocalNetworkUsageDescription`・`NSBonjourServices`）と、実行ファイルの型名・`fbTarget`（大文字小文字を区別しない）を見る。Debug の `.app` に掛けると見つかる（検査が効いていることの確認）。
  - 検査に渡す部品の名前は、画面に表示される文字と違うものを選ぶ（例: 画面に「タップ回数」と出ているなら `"ホーム/タップ回数"` のように道筋ごと）。表示の文字は Release にも当然あるので、そのまま渡すと見つかってしまう。
  - Debug ビルドの実体は `<App>.debug.dylib`（Xcode 26 の既定）。Debug の `.app` を grep するときは dylib も見る。
- ストア審査と個人情報（画面・ログに個人データが写る）に注意する。

## 3. 既存の基盤を探す

| 基盤 | 探すもの | 使い方 |
|---|---|---|
| デバッグ基盤 | シェイクで出る debug 画面・FLEX などの debug ライブラリ・`#if DEBUG` の設定画面 | その項目からモードに入る（`references/concepts/policies.md` §2） |
| ログ基盤 | `os_log` / `OSLog`・CocoaLumberjack | `OSLogStore`（iOS 15+）・ファイルの末尾を `getRecentLogs` で読む |

## 4. この環境の注意

- 自動操作: Maestro の `tapOn: { point: "x,y" }` か `tapOn: "<表示の文字>"` でタップし、`assertVisible` で確かめた。日本語の `inputText` も通った。
