# 参照表の利用条件 / Lookup table terms

参照表の数値データはMITライセンスの対象外です。

The MIT License excludes the numerical lookup table data.

## 日本語

株式会社HydraVisionは、日本生気象学会から、図3の数値を参照表として組み込み、参照表を含むソースコードと配布物を無償公開する許諾を得ています。本プロジェクトは同学会の監修・推奨を受けたものではありません。

対象は `custom_components/indoor_wbgt/engine.py` の `TABLE` に収録した340点です。公開版をそのままHome Assistantにインストールし、ご自身の環境でWBGT推定値を表示する通常利用については、日本生気象学会への個別の問い合わせや許諾は必要ありません。

出典：日本生気象学会『日常生活における熱中症予防指針 Ver.4（2022年）』15ページ、図3「室内用のWBGT簡易推定図」。図版は転載せず、数値を参照表として収録しています。参照表データはソフトウェアのライセンス対象外です。参照表の再利用については、日本生気象学会事務局（jsb_office@seikishou.jp）にお問い合わせください。参照表の改変・再配布・商用利用には、表のみを取り出す場合も含め、同学会の個別許諾が必要です。

## English

The Japanese Society of Biometeorology has granted HydraVision permission to incorporate the values from Fig. 3 into this software and distribute the source code and software, including the table, free of charge. The Society has neither supervised nor endorsed this project.

These terms cover the 340 values in `TABLE` in `custom_components/indoor_wbgt/engine.py`. You do not need to contact the Society or obtain individual permission to install the published version as provided in Home Assistant and display estimated WBGT values in your own environment.

Source: Japanese Society of Biometeorology, *Guidelines for the Prevention of Heat Illness in Daily Life*, Ver. 4 (2022), p. 15, Fig. 3 (indoor WBGT estimation chart). The numerical values have been transcribed into a lookup table; the original figure is not reproduced. The lookup table data are not covered by the software’s open-source license. For reuse of the data, please contact the Japanese Society of Biometeorology office (jsb_office@seikishou.jp). Modification, redistribution, or commercial use requires permission from the Society on a case-by-case basis, including when the table is extracted from the software.

[原典（日本語PDF） / Original guidelines in Japanese](https://seikishou.jp/cms/wp-content/uploads/20220523-v4.pdf#page=15)
