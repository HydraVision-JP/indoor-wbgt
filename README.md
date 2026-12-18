# Indoor WBGT Monitor

**v1.0.0 · Home Assistant** · [Optional dashboard card / 専用カード（任意）](https://github.com/HydraVision-JP/indoor-wbgt-card)

Product support / 製品のお問い合わせ　[info@hydravision.jp](mailto:info@hydravision.jp)

At 31 °C, increasing relative humidity from 25% to 70% raises the estimated WBGT from 22 to 28. Indoor WBGT Monitor uses the two sensors you already have in Home Assistant to show how conditions change in each room.

室温が同じ31℃でも、相対湿度が25%から70%に上がると、推定WBGTは22（注意）から28（厳重警戒）に変わります。Home Assistantの温湿度センサーを使って、部屋ごとの違いを確認できます。

Simulated readings on the optional card · 専用カードの表示例（模擬データ）

<img src="https://github.com/HydraVision-JP/indoor-wbgt-card/releases/download/v1.0.0/en-living-room.png" width="320" alt="Living room with a current estimate of 26 and a 24-hour peak of 27"> <img src="https://github.com/HydraVision-JP/indoor-wbgt-card/releases/download/v1.0.0/ja-living-room.png" width="320" alt="リビングの推定WBGTは26、過去24時間の最高値は27">

HydraVision's own code is licensed under the MIT License. The 340 values in `engine.py` → `TABLE` are excluded. Keep `LICENSE` and [TABLE_TERMS.md](TABLE_TERMS.md) with the integration.

自社開発コードにはMITライセンスを適用します。`engine.py` の `TABLE` 340点は対象外です。導入時は `LICENSE` と [TABLE_TERMS.md](TABLE_TERMS.md) を含む統合フォルダー全体をコピーしてください。

The integration calculates WBGT locally and creates three entities per room for data status, guideline category and the estimated index. It needs no additional cloud account. The dashboard card is optional. There are no built-in alarms or appliance controls.

## Setup

Download the [integration ZIP](https://github.com/HydraVision-JP/indoor-wbgt/releases) and extract it.

1. Back up Home Assistant. For a manual installation, copy `custom_components/indoor_wbgt` into the configuration directory under `custom_components`. Restart Home Assistant.
2. In Settings → Devices & services → Add integration, choose **Indoor WBGT Monitor**. Enter a room name, select distinct temperature (°C or °F) and relative humidity (%) sensors and optionally a connectivity binary sensor (on means connected).
3. Confirm the room conditions only if they apply. Check the maximum report age (default 900 seconds) against both reporting intervals. Repeat for additional rooms.
4. After startup or reload, wait for both inputs to report again. If the estimate stays unavailable, inspect data status, units, connectivity and each input’s last report. A Home Assistant report time does not establish when a device took a reading.

## Interpretation

Use only in uniform indoor conditions with weak airflow and no direct sunlight or strong radiant heat. The supported range is 21–40 °C and 20–100% RH. The implementation rounds each input up to the next grid point (1 °C and 5 percentage points), without interpolation. The integer index stays on its Celsius basis. With fresh inputs outside the table range, the estimate is `unknown`. Missing inputs can produce `unavailable`. Check the data status before using an estimate in an automation. Do not substitute zero or a historical value.

This is an estimate, not a measured WBGT or a guarantee of safety. The four categories follow Japanese guidance. Even the lowest category means caution. No endorsement is implied.

## 日本語

室内の温度と相対湿度から暑さ指数をローカルで推定し、部屋ごとにデータ状態、学会WBGT区分、推定WBGTを表示します。警報と機器制御は含みません。専用カードは任意です。

[統合のZIP](https://github.com/HydraVision-JP/indoor-wbgt/releases)をダウンロードして展開します。

1. HAをバックアップし、手動導入では設定ディレクトリの `custom_components` に `indoor_wbgt` フォルダーをコピーして再起動します。
2. 設定 → デバイスとサービス → 統合を追加で Indoor WBGT Monitor を選択します。部屋名、温度（℃または℉）、相対湿度（％）を指定します。接続センサーは任意です。オンを接続と扱います。
3. 日射や強い放射熱がなく、気流が弱く温湿度が均一な室内でのみ適用を確認します。報告許容時間（初期値900秒）を両センサーの周期と照らし合わせます。
4. 起動・再読み込み後は両入力の再報告を待ちます。推定できない場合はデータ状態、単位、接続、両入力のHA報告時刻を確認します。機器での観測時刻とは異なる場合があります。

温度21〜40℃、湿度20〜100％の範囲で、温度1℃、湿度5ポイント刻みの表の上側へ切り上げ、補間せず整数で表示します。推定不能時にゼロや過去値を現在値として扱わないでください。実測器の代用にはなりません。日本の指針に基づく区分で、最低区分も「注意」です。学会の監修や推奨を示すものではありません。

Device activity and input freshness are independent. One recent input can indicate activity for a shared device. Both inputs must be fresh for a current estimate. An overdue report does not prove sensor failure.

同じ機器で片方の報告だけが新しい場合は稼働中と表示できます。現在の推定には両入力の鮮度が必要です。長時間未更新だけで故障とは断定できません。

## Change sensors / 入力センサーの変更

In Settings → Devices & services → Indoor WBGT Monitor, open the room’s menu and choose **Reconfigure**. Change temperature, humidity or the optional connection sensor. Clear the connection field to stop using it. Review how Home Assistant groups the inputs before saving. The output entities keep their IDs. Reports from both new inputs are required after a change.

設定 → デバイスとサービス → Indoor WBGT Monitor → 対象の部屋の「⋮」→「再構成」。温度・湿度・接続を選択し、同一機器かどうかを確認して保存します。任意の接続センサーは空欄で解除できます。既存の出力IDは維持されます。変更後は両入力の再報告が必要です。変更前後で異なるセンサーのデータが同じ履歴に残るため、変更日時を記録してください。

## 更新と自動化 / Updates and automations

更新前に設定と旧版を退避し、統合フォルダーを新版に入れ替えて再起動します。両センサーの再報告後に部屋名と出力を確認してください。入力が新鮮でも範囲外なら推定WBGTは `unknown`、入力取得不可なら `unavailable` になります。推定値を数値条件に使う自動化では、データ状態が `valid` かつ推定値が数値であることを確認してください。

Back up the configuration and previous version, replace the integration folder and restart. After both inputs report, check the room and outputs. For numeric WBGT triggers, require a `valid` data status and a numeric estimate.

## Home Assistant automations

Use each room’s **WBGT guideline** sensor with or without the card. For example, have a speaker announce a Severe warning in the living room and send a phone alert to family members at Danger.

This example posts the time and category in **Home Assistant’s notification panel**. It does not send a phone push notification. A transition from Severe warning (`severe_warning`) to Danger (`danger`) updates the same notification. A jump straight to Danger also triggers it. A drop from Danger to Severe warning does not.

1. In Developer Tools → States, copy the entity ID of the room’s **WBGT guideline** sensor.
2. Create an empty automation, choose **Edit in YAML** from the menu and paste the example. Replace **both** occurrences of `sensor.living_room_wbgt_guideline`, adjust the room name and save. Use a different `notification_id` for each room.

```yaml
alias: Living room WBGT notification
triggers:
  - trigger: state
    entity_id: sensor.living_room_wbgt_guideline
    not_from: "danger"
    to: "severe_warning"
  - trigger: state
    entity_id: sensor.living_room_wbgt_guideline
    to: "danger"
actions:
  - action: persistent_notification.create
    data:
      notification_id: living_room_wbgt
      title: "Living room estimated WBGT"
      message: >-
        At {{ now().strftime('%H:%M') }}, the category changed to {{ 'Danger' if trigger.to_state.state == 'danger' else 'Severe warning' }}.
mode: queued
```

The notification records an event. It stays until dismissed even if the category drops. Check the sensor for the current category. Not assessed sends no notification. When readings resume, entering Severe warning or Danger triggers a new notification.

## オートメーションとの連携

専用カードがなくても、部屋ごとの「学会WBGT区分」を使えます。例えば、厳重警戒でリビングのスピーカーに読み上げさせ、危険で家族のスマートフォンに知らせる、といった使い分けができます。

次の例では **Home Assistantの通知欄** に時刻と区分を表示します。スマートフォンへのプッシュ送信は行いません。厳重警戒（`severe_warning`）から危険（`danger`）に上がると同じ通知を更新し、直接危険になった場合も通知します。危険から厳重警戒に下がったときは通知しません。

1. 「開発者ツール」→「状態」で、対象の部屋の「学会WBGT区分」のエンティティIDをコピーします。
2. 空のオートメーションを作り、メニューの「YAMLで編集」に以下を貼り付けます。`sensor.living_room_wbgt_guideline` を**2か所とも**置き換え、部屋名を変更して保存します。複数の部屋に使う場合は `notification_id` も部屋別にします。

```yaml
alias: リビングの暑さ指数を通知
triggers:
  - trigger: state
    entity_id: sensor.living_room_wbgt_guideline
    not_from: "danger"
    to: "severe_warning"
  - trigger: state
    entity_id: sensor.living_room_wbgt_guideline
    to: "danger"
actions:
  - action: persistent_notification.create
    data:
      notification_id: living_room_wbgt
      title: "リビングの推定WBGT"
      message: >-
        {{ now().strftime('%H:%M') }} に「{{ '危険' if trigger.to_state.state == 'danger' else '厳重警戒' }}」になりました。
mode: queued
```

通知は変化した時点の記録で、区分が下がっても手動で消すまで残ります。現在の区分はセンサーで確認してください。「判定不能」では通知せず、復帰後に厳重警戒・危険になると再び通知します。

## Removal / 削除

Check automations that use the outputs. Remove the room’s cards, then remove its entry in Settings → Devices & services → Indoor WBGT Monitor. Only remove the integration folder and restart Home Assistant after removing every room.

出力を使う自動化を確認し、対象の部屋のカードを削除します。「設定 → デバイスとサービス → Indoor WBGT Monitor」でその部屋の登録を削除します。統合フォルダーを削除して再起動するのは、すべての部屋の登録を削除した場合だけです。

## 参照表 / Lookup table

[同梱用の利用条件 / Lookup table terms](TABLE_TERMS.md)

### 日本語

株式会社HydraVisionは、日本生気象学会から、図3の数値を参照表として組み込み、参照表を含むソースコードと配布物を無償公開する許諾を得ています。本プロジェクトは同学会の監修・推奨を受けたものではありません。

対象は `custom_components/indoor_wbgt/engine.py` の `TABLE` に収録した340点です。公開版をそのままHome Assistantにインストールし、ご自身の環境でWBGT推定値を表示する通常利用については、日本生気象学会への個別の問い合わせや許諾は必要ありません。

出典：日本生気象学会『日常生活における熱中症予防指針 Ver.4（2022年）』15ページ、図3「室内用のWBGT簡易推定図」。図版は転載せず、数値を参照表として収録しています。参照表データはソフトウェアのライセンス対象外です。参照表の再利用については、日本生気象学会事務局（jsb_office@seikishou.jp）にお問い合わせください。参照表の改変・再配布・商用利用には、表のみを取り出す場合も含め、同学会の個別許諾が必要です。

### English

The Japanese Society of Biometeorology has granted HydraVision permission to incorporate the values from Fig. 3 into this software and distribute the source code and software, including the table, free of charge. The Society has neither supervised nor endorsed this project.

These terms cover the 340 values in `TABLE` in `custom_components/indoor_wbgt/engine.py`. You do not need to contact the Society or obtain individual permission to install the published version as provided in Home Assistant and display estimated WBGT values in your own environment.

Source: Japanese Society of Biometeorology, *Guidelines for the Prevention of Heat Illness in Daily Life*, Ver. 4 (2022), p. 15, Fig. 3 (indoor WBGT estimation chart). The numerical values have been transcribed into a lookup table; the original figure is not reproduced. The lookup table data are not covered by the software’s open-source license. For reuse of the data, please contact the Japanese Society of Biometeorology office (jsb_office@seikishou.jp). Modification, redistribution, or commercial use requires permission from the Society on a case-by-case basis, including when the table is extracted from the software.

[原典（日本語PDF） / Original guidelines in Japanese](https://seikishou.jp/cms/wp-content/uploads/20220523-v4.pdf#page=15)
