# app/ml/recommender.py
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime
import math
from typing import Literal

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.models.item import Item
from app.models.user_action import UserAction

# 行動ログ集約パラメータ
MAX_VIEW_WEIGHT_PER_ITEM = 3.0
ACTION_DECAY_LAMBDA = 0.05      # 半減期 約14日
FRESHNESS_DECAY_LAMBDA = 0.10   # 半減期 約7日

# スコア合成比率（データ傾向に合わせて調整可能）
WEIGHT_CONTENT = 0.70
WEIGHT_PRICE = 0.15
WEIGHT_FRESH_POP = 0.15
SEEN_ITEM_PENALTY = 0.70        # 既閲覧商品の減衰係数


@dataclass(frozen=True)
class ScoredItem:
    item: Item
    score: float


def build_item_text(item: Item) -> str:
    parts: list[str] = []

    category = getattr(item, "category", None)
    if category:
        parts.extend([f"cat_{category}", f"cat_{category}"])

    title = getattr(item, "title", None)
    if title:
        parts.extend([title, title])

    brand = getattr(item, "brand", None)
    if brand:
        parts.extend([f"brand_{brand}", f"brand_{brand}"])

    size = getattr(item, "size", None)
    if size:
        parts.append(f"size_{size}")

    color = getattr(item, "color", None)
    if color:
        parts.append(f"color_{color}")

    description = getattr(item, "description", None)
    if description:
        parts.append(description[:300])

    return " ".join(parts)


def _days_since(now: datetime, target: datetime | None) -> float:
    if target is None:
        return 0.0
    delta_seconds = (now - target).total_seconds()
    return max(delta_seconds / 86400.0, 0.0)


def _compute_fresh_pop_scores(
    candidates: list[Item],
    recent_view_counts: dict[int, int],
    now: datetime,
) -> np.ndarray:
    raw_pop = np.array(
        [math.log1p(recent_view_counts.get(item.id, 0)) for item in candidates],
        dtype=np.float64,
    )
    max_pop = float(raw_pop.max()) if raw_pop.size > 0 else 0.0
    pop_norm = raw_pop / max_pop if max_pop > 0.0 else np.zeros_like(raw_pop)

    freshness = np.array(
        [math.exp(-FRESHNESS_DECAY_LAMBDA * _days_since(now, item.created_at)) for item in candidates],
        dtype=np.float64,
    )
    return 0.60 * pop_norm + 0.40 * freshness


def _aggregate_user_actions(
    user_actions: list[UserAction],
    now: datetime,
) -> tuple[dict[int, tuple[Item, float]], set[int]]:
    view_weights: dict[int, float] = defaultdict(float)
    purchase_weights: dict[int, float] = defaultdict(float)
    latest_time: dict[int, datetime] = {}
    items_by_id: dict[int, Item] = {}
    viewed_item_ids: set[int] = set()

    for action in user_actions:
        if action.item is None:
            continue
        item_id = action.item_id
        items_by_id[item_id] = action.item

        if action.action_type == "purchase":
            purchase_weights[item_id] += float(action.weight)
        else:
            view_weights[item_id] += float(action.weight)
            viewed_item_ids.add(item_id)

        if item_id not in latest_time or action.created_at > latest_time[item_id]:
            latest_time[item_id] = action.created_at

    effective_actions: dict[int, tuple[Item, float]] = {}
    for item_id, item in items_by_id.items():
        capped_view = min(view_weights[item_id], MAX_VIEW_WEIGHT_PER_ITEM)
        total_weight = capped_view + purchase_weights[item_id]
        if total_weight <= 0.0:
            continue
        age_days = _days_since(now, latest_time.get(item_id))
        decayed_weight = total_weight * math.exp(-ACTION_DECAY_LAMBDA * age_days)
        effective_actions[item_id] = (item, decayed_weight)

    return effective_actions, viewed_item_ids


def _rank_fallback(
    candidates: list[Item],
    fresh_pop_scores: np.ndarray,
    limit: int,
) -> list[ScoredItem]:
    indexed = sorted(
        zip(candidates, fresh_pop_scores.tolist()),
        key=lambda pair: (pair[1], pair[0].created_at, pair[0].id),
        reverse=True,
    )
    return [
        ScoredItem(item=item, score=round(float(score), 4))
        for item, score in indexed[:limit]
    ]


def recommend_for_user(
    candidates: list[Item],
    user_actions: list[UserAction],
    recent_view_counts: dict[int, int],
    now: datetime,
    limit: int,
) -> tuple[list[ScoredItem], Literal["personalized", "fallback_popular"]]:
    if not candidates:
        return [], "fallback_popular"

    fresh_pop_scores = _compute_fresh_pop_scores(candidates, recent_view_counts, now)

    effective_actions, viewed_item_ids = _aggregate_user_actions(user_actions, now)
    if not effective_actions:
        return _rank_fallback(candidates, fresh_pop_scores, limit), "fallback_popular"

    # 候補商品 + 行動対象商品を重複なくまとめて TF-IDF 化
    unique_items: dict[int, Item] = {item.id: item for item in candidates}
    for item_id, (item, _) in effective_actions.items():
        unique_items[item_id] = item

    ordered_ids = list(unique_items.keys())
    id_to_idx = {item_id: idx for idx, item_id in enumerate(ordered_ids)}
    corpus = [build_item_text(unique_items[item_id]) for item_id in ordered_ids]

    vectorizer = TfidfVectorizer(
        analyzer="char_wb",
        ngram_range=(2, 4),
        max_features=5000,
    )
    try:
        tfidf_matrix = vectorizer.fit_transform(corpus)
    except ValueError:
        return _rank_fallback(candidates, fresh_pop_scores, limit), "fallback_popular"

    # ユーザー嗜好ベクトル（重み付き平均）
    action_indices: list[int] = []
    action_weights: list[float] = []
    action_log_prices: list[float] = []
    for item_id, (item, weight) in effective_actions.items():
        action_indices.append(id_to_idx[item_id])
        action_weights.append(weight)
        action_log_prices.append(math.log1p(max(item.price, 0)))

    weights_arr = np.array(action_weights, dtype=np.float64)
    weight_sum = float(weights_arr.sum())
    if weight_sum <= 0.0:
        return _rank_fallback(candidates, fresh_pop_scores, limit), "fallback_popular"

    weights_norm = weights_arr / weight_sum
    action_matrix = tfidf_matrix[action_indices]
    user_profile = np.asarray(weights_norm @ action_matrix).reshape(1, -1)

    candidate_indices = [id_to_idx[item.id] for item in candidates]
    candidate_matrix = tfidf_matrix[candidate_indices]
    content_scores = cosine_similarity(user_profile, candidate_matrix).ravel()

    # 対数価格帯の適合スコア
    mean_log_price = float(np.dot(weights_norm, np.array(action_log_prices, dtype=np.float64)))
    price_scores = np.array(
        [math.exp(-abs(math.log1p(max(item.price, 0)) - mean_log_price)) for item in candidates],
        dtype=np.float64,
    )

    # 最終スコア合成 + 既閲覧減衰
    final_scores = (
        WEIGHT_CONTENT * content_scores
        + WEIGHT_PRICE * price_scores
        + WEIGHT_FRESH_POP * fresh_pop_scores
    )
    for idx, item in enumerate(candidates):
        if item.id in viewed_item_ids:
            final_scores[idx] *= SEEN_ITEM_PENALTY

    indexed = sorted(
        zip(candidates, final_scores.tolist()),
        key=lambda pair: (pair[1], pair[0].created_at, pair[0].id),
        reverse=True,
    )
    ranked = [
        ScoredItem(item=item, score=round(float(score), 4))
        for item, score in indexed[:limit]
    ]
    return ranked, "personalized"