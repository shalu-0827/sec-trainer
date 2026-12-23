# 实训成绩评估：把"已掌握知识点 / 答题记录 / 错题"折算成可解释的综合评分与实训报告。
# 三个维度对应指导书要求：完成度、操作准确性、漏洞挖掘能力。
from datetime import datetime

# 三个维度的权重（合计 1.0）
WEIGHTS = {"accuracy": 0.4, "completion": 0.3, "discovery": 0.3}

# 归一化用的目标值：掌握 10 个知识点 / 覆盖 3 个场景算满
MASTERED_GOAL = 10
SCENE_GOAL = 3

# 进阶/深入题视为"漏洞识别深度"的证据；样本不足 3 题时按 3 题算，避免 1/1 虚高
ADVANCED_LABELS = {"进阶", "深入"}
ADVANCED_MIN_SAMPLE = 3

# 综合分 → 等级
LEVELS = [(90, "优秀"), (75, "良好"), (60, "合格"), (0, "待加强")]


def _clamp01(value: float) -> float:
    return max(0.0, min(1.0, value))


def _level(total: float) -> str:
    for threshold, label in LEVELS:
        if total >= threshold:
            return label
    return "待加强"


# 漏洞挖掘能力 = 深度（进阶/深入题正确率）60% + 广度（覆盖场景数）40%
def _discovery(stats: dict) -> tuple[float, float, int, int]:
    by_diff = stats.get("by_difficulty", [])
    advanced_total = sum(
        row["total"] for row in by_diff if row.get("difficulty") in ADVANCED_LABELS
    )
    advanced_correct = sum(
        row["correct"] for row in by_diff if row.get("difficulty") in ADVANCED_LABELS
    )
    depth = (
        _clamp01(advanced_correct / max(advanced_total, ADVANCED_MIN_SAMPLE))
        if advanced_total
        else 0.0
    )
    scenes = stats.get("scenes", len(stats.get("by_scene", [])))
    breadth = _clamp01(scenes / SCENE_GOAL)
    return 0.6 * depth + 0.4 * breadth, breadth, advanced_total, advanced_correct


# 根据用户的掌握情况与答题统计，生成综合成绩与实训报告
def build_report(user: dict, mastered: list[str], stats: dict, wrong_count: int) -> dict:
    mastered_count = len(mastered)
    total_attempts = stats.get("total", 0)
    accuracy = _clamp01(stats.get("accuracy", 0.0))

    completion = _clamp01(mastered_count / MASTERED_GOAL)
    discovery, breadth, advanced_total, advanced_correct = _discovery(stats)
    total_score = round(
        (accuracy * WEIGHTS["accuracy"] + completion * WEIGHTS["completion"] + discovery * WEIGHTS["discovery"])
        * 100,
        1,
    )

    strengths: list[str] = []
    weaknesses: list[str] = []
    suggestions: list[str] = []

    if total_attempts > 0 and accuracy >= 0.8:
        strengths.append("答题准确率较高，攻防知识点掌握扎实")
    if mastered_count >= MASTERED_GOAL:
        strengths.append("已掌握的前置知识点数量充足，知识覆盖度好")
    if total_attempts > 0 and discovery >= 0.7:
        strengths.append("能在多个场景中识别进阶漏洞，漏洞挖掘能力较强")

    by_scene = stats.get("by_scene", [])
    if by_scene:
        best = max(by_scene, key=lambda item: item["accuracy"])
        worst = min(by_scene, key=lambda item: item["accuracy"])
        if best["accuracy"] >= 0.8 and best["total"] > 0:
            strengths.append(f"「{best['scene']}」场景表现突出")
        if worst["accuracy"] < 0.6 and worst["total"] > 0:
            weaknesses.append(f"「{worst['scene']}」场景正确率偏低，漏洞识别能力有待加强")

    if total_attempts == 0:
        weaknesses.append("尚无习题作答记录，缺少操作准确性与漏洞挖掘能力数据")
        suggestions.append("先生成习题并进行练习，积累答题数据后再评估")
    if mastered_count == 0:
        weaknesses.append("尚未标记任何已掌握知识点，无法进行学习路径剪枝")
        suggestions.append("在知识点详情中标记已掌握，系统才能准确推荐实训步骤")
    if wrong_count > 0:
        weaknesses.append(f"错题本中还有 {wrong_count} 道题未消化")
        suggestions.append("复习错题本并重做错题，巩固薄弱知识点")
    if total_attempts > 0 and accuracy < 0.6:
        suggestions.append("针对正确率低的场景，回到图谱补齐前置知识后再练习")

    scenes_practiced = stats.get("scenes", len(by_scene))
    if total_attempts > 0 and scenes_practiced < SCENE_GOAL:
        weaknesses.append(f"只覆盖了 {scenes_practiced} 个场景，漏洞挖掘广度不足")
        suggestions.append("换一个实训场景练习，积累跨场景的漏洞识别经验")
    if total_attempts > 0 and advanced_total == 0:
        weaknesses.append("还没有进阶/深入题目的作答记录，漏洞挖掘能力缺少深度证据")
        suggestions.append("完成每个场景的进阶题，报告才能评估漏洞挖掘深度")
    elif advanced_total > 0 and advanced_correct / advanced_total < 0.6:
        weaknesses.append("进阶/深入题目正确率偏低，漏洞识别深度不足")
        suggestions.append("复盘进阶错题，回到对应的前置知识点补基础")

    if not weaknesses:
        strengths.append("三个维度表现均衡，整体情况优秀")

    return {
        "user": {"id": user["id"], "username": user["username"], "role": user["role"]},
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "scores": {
            "total": total_score,
            "level": _level(total_score),
            "completion": round(completion * 100, 1),
            "accuracy": round(accuracy * 100, 1),
            "discovery": round(discovery * 100, 1),
            "coverage": round(breadth * 100, 1),
        },
        "mastered": {"count": mastered_count, "items": mastered},
        "exercise": {
            "total": total_attempts,
            "correct": stats.get("correct", 0),
            "accuracy": round(accuracy * 100, 1),
            "wrong": wrong_count,
            "scenes": scenes_practiced,
            "advanced": {
                "total": advanced_total,
                "correct": advanced_correct,
                "accuracy": round(advanced_correct / advanced_total * 100, 1)
                if advanced_total
                else 0.0,
            },
            "by_scene": by_scene,
            "by_difficulty": stats.get("by_difficulty", []),
        },
        "strengths": strengths,
        "weaknesses": weaknesses,
        "suggestions": suggestions,
    }
