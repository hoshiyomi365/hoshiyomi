# 12星座ランキングの運用

- 順位は `tools/build_ranking.py` が天体の位置から計算する。文章は `tools/ranking_text.py`。
- `.github/workflows/site.yml` が毎日 0:05 と 6:05（日本時間）にページを作り直して公開する。main への push でも公開する。
- `data/ranking.json` に14日分の順位と本文が入る。更新が遅れたときは、ページがここから今日の分を表示する。
- `post.html`・`ig.html`・監視レポートのX投稿文も同じ `data/ranking.json` を読む。順位の計算を別の場所に書かない。
- テスト: `python3 -m unittest discover -s tools`。天体位置をJPLの値と比べる: `python3 tools/check_astro.py`
- 公開リポジトリに60日間動きがないと、GitHubは定期実行を止める。監視レポートが「自動更新が止まっています」と知らせたら、`gh workflow enable site.yml` と `gh workflow run site.yml` を実行する。

## 初回の公開手順
1. `tools/build_ranking.py` の `METHOD_START` と `privacy.html` の改定日を公開日に直し、`build_ranking.py` を実行してテストを通す。
2. この作業ブランチをコミットし、main へ push する。
3. GitHub Pages の公開元を「ブランチ」から「GitHub Actions」へ切り替え、`gh workflow run site.yml` を実行する。
4. 本番で、ランキングの日付、`data/ranking.json`、`post.html`、`ig.html`、`ads.txt`、独自ドメインを確認する。
5. 監視レポート側のブランチ `hoshiyomi-ranking` を取り込む（4の確認後）。
6. 月間運勢の生成ジョブを止める（毎月25日。動くとトップページなどに月間運勢へのリンクが戻る）。
7. Search Console でサイトマップとランキングページの再クロールを依頼する。

戻し方: Pages の公開元をブランチに戻し、main の変更を `git revert` する。
