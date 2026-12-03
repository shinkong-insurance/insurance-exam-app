# 壽險題庫詳解（2026-12）

- 自撰詳解放在 `tools/explanations/*.json`（每筆 `id`／`answer`／`text`），執行
  `python3 tools/apply_explanations.py` 合併進兩份題庫：
  `assets/json/questions.json`（原始碼）與 `assets/assets/json/questions.json`（網站實際讀取）。
- 合併前會核對題庫正解，對不上就停止；兩份題庫內容不一致也會停止。
- gh-pages 的 service worker 是自我註銷版本，不做快取，所以只更新 JSON 就能生效，
  不必重新建置 Flutter。若日後從 main 重新 build，build 前要先跑一次本腳本。
- 法規數字（稅法扣除額、免稅額等）以題庫答案為準；會隨物價調整的金額在詳解中加註「🕒」。
