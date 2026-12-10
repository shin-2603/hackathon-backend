import joblib
import numpy as np
import pandas as pd
from scipy.sparse import hstack

# 1. 保存した本番モデルの読み込み
prod_artifact = joblib.load("merrec_prod_model.joblib")


def predict_price_prod(input_data, artifact):
    """
    input_data: dict（1件）または list[dict] / pd.DataFrame（複数件）
    戻り値: 予測価格の numpy 配列（USD等の元スケール）
    """
    if isinstance(input_data, dict):
        df = pd.DataFrame([input_data])
    elif isinstance(input_data, list):
        df = pd.DataFrame(input_data)
    else:
        df = input_data.copy().reset_index(drop=True)

    cat_cols = artifact["cat_cols"]
    num_cols = artifact["num_cols"]
    folds = artifact["folds"]

    # ※もし学習時に name1 を「brand_name + name」等で作成していた場合は、
    #   入力に "name1" が無いときに同じルールで生成してください。
    if "name1" not in df.columns:
        df["name1"] = df.get("name", pd.Series([""] * len(df)))
    df["name1"] = df["name1"].fillna("").astype(str)

    for col in cat_cols:
        if col not in df.columns:
            df[col] = "Unknown"
        df[col] = df[col].fillna("Unknown").astype(str)

    for col in num_cols:
        if col not in df.columns:
            df[col] = 0
        df[col] = df[col].fillna(0).astype(int)

    pred_log_total = np.zeros(len(df), dtype=np.float64)

    for fold_obj in folds:
        # 1) カテゴリ列を学習時と同じカテゴリ定義に揃える
        X_tab = df[cat_cols + num_cols].copy()
        for col in cat_cols:
            X_tab[col] = pd.Categorical(
                X_tab[col],
                categories=fold_obj["cat_categories"][col],
            )

        # 2) Ridge 特徴量の生成（学習済みの vec_word, vec_char, full_ridge を使用）
        vec_word, vec_char, full_ridge = fold_obj["ridge_bundle"]
        X_tfidf = hstack([
            vec_word.transform(df["name1"]),
            vec_char.transform(df["name1"]),
        ]).tocsr()
        ridge_feat = full_ridge.predict(X_tfidf).astype(np.float32)

        # 3) SVD 特徴量の生成
        svd_mat = fold_obj["name_pipeline"].transform(df["name1"])
        svd_cols = [f"name_svd_{i}" for i in range(svd_mat.shape[1])]

        # 4) 学習時と同じ列順で結合して予測
        X_pred = pd.concat([
            X_tab,
            pd.DataFrame(svd_mat, columns=svd_cols),
            pd.Series(ridge_feat, name="name_ridge_pred"),
        ], axis=1)

        pred_log_total += fold_obj["model"].predict(X_pred) / len(folds)

    return np.expm1(np.clip(pred_log_total, 0, None))


