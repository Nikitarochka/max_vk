from __future__ import annotations

from typing import List

from sqlmodel import Session, select

from ..models import ImpactLog, Task, User
from ..schemas import ImpactStory, PulseResponse, PulseSummary, PulseTaskPayload, TaskRead, UserRead


def _score_task(user: User, task: Task) -> tuple[float, str]:
    score = 0.0
    reasons: List[str] = []
    if task.location_city.lower() == user.city.lower():
        score += 30
        reasons.append("рядом с вами")
    if task.mode in user.preferred_modes:
        score += 25
        reasons.append("удобный формат")
    if set(task.tags).intersection(set(user.focus_tags)):
        score += 25
        matched = ", ".join(sorted(set(task.tags).intersection(set(user.focus_tags))))
        reasons.append(f"совпадение по интересу: {matched}")
    if task.duration_minutes <= user.availability_minutes:
        score += 10
        reasons.append("поместится в свободное окно")
    urgency = 1 - (task.capacity_progress / max(task.capacity_total, 1))
    urgency_boost = round(20 * urgency, 1)
    score += urgency_boost
    reasons.append("нужна помощь сейчас")
    return score, "; ".join(reasons)


def build_pulse(session: Session, user: User) -> PulseResponse:
    tasks = session.exec(select(Task)).all()
    scored: List[tuple[float, str, Task]] = []
    for task in tasks:
        score, reason = _score_task(user, task)
        scored.append((score, reason, task))
    scored.sort(key=lambda tup: tup[0], reverse=True)
    top = scored[:5]
    payload = [
        PulseTaskPayload(
            task=TaskRead.model_validate(task),
            affinity_score=round(score, 2),
            reason=reason,
        )
        for score, reason, task in top
    ]
    summary = PulseSummary(
        actions_due_this_week=len(top),
        minutes_commitment=sum(task.duration_minutes for _, _, task in top),
        potential_points=sum(task.impact_score for _, _, task in top),
    )
    quick_actions = [
        "отправить цифровое письмо поддержки",
        "создать команду и пригласить друзей",
        "поделиться историей фонда в сторис",
    ]
    return PulseResponse(
        user=UserRead.model_validate(user),
        recommended=payload,
        quick_actions=quick_actions,
        summary=summary,
    )


def impact_feed(session: Session) -> List[ImpactStory]:
    logs = session.exec(select(ImpactLog).order_by(ImpactLog.created_at.desc()).limit(10)).all()
    stories = [
        ImpactStory(
            title=log.headline,
            excerpt=log.narrative,
            fund_name="Сообщество MAX",
        )
        for log in logs
    ]
    if not stories:
        stories.append(
            ImpactStory(
                title="3 тепловых набора доставлены пожилым",
                excerpt="Команда #теплокруг закрыла заявку фонда \"Тёплый дом\" за один вечер.",
                fund_name="Тёплый дом",
            )
        )
    return stories
