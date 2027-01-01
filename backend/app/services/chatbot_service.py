import json
import logging
import re
from datetime import date
from typing import List, Tuple

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.config import get_settings
from app.models.task import Task, TaskStatus
from app.schemas.chatbot import ChatbotQueryResponse
from app.schemas.task import TaskResponse

logger = logging.getLogger(__name__)
settings = get_settings()


def _serialize_tasks_context(tasks: List[Task], today: date) -> str:
    """Convert live PostgreSQL tasks into compact JSON context for the LLM."""
    items = []
    for t in tasks:
        items.append(
            {
                "id": t.id,
                "title": t.title,
                "description": t.description or "",
                "status": t.status,
                "deadline": t.deadline.isoformat() if t.deadline else None,
                "assignee": t.assignee.name if t.assignee else "Unassigned",
            }
        )
    summary = {
        "today": today.isoformat(),
        "total_tasks": len(tasks),
        "todo_count": sum(1 for t in tasks if t.status == TaskStatus.TODO.value),
        "in_progress_count": sum(1 for t in tasks if t.status == TaskStatus.IN_PROGRESS.value),
        "done_count": sum(1 for t in tasks if t.status == TaskStatus.DONE.value),
        "due_today_count": sum(1 for t in tasks if t.deadline == today),
        "tasks": items,
    }
    return json.dumps(summary, ensure_ascii=False, indent=2)


def _find_matched_tasks(question: str, tasks: List[Task], today: date) -> List[Task]:
    """Identify relevant tasks from the user's question for structured display."""
    q = question.lower()

    if any(kw in q for kw in ["belum selesai", "unfinished", "pending", "open", "todo", "in progress"]):
        return [t for t in tasks if t.status != TaskStatus.DONE.value]

    if any(kw in q for kw in ["hari ini", "today", "sekarang"]):
        return [t for t in tasks if t.deadline == today]

    if any(kw in q for kw in ["sudah selesai", "completed", "done", "selesai"]):
        return [t for t in tasks if t.status == TaskStatus.DONE.value]

    # Try matching specific task title tokens
    cleaned = re.sub(r"[^\w\s]", " ", q)
    stop_words = {
        "siapa", "assignee", "dari", "task", "tugas", "yang", "apa", "saja",
        "berapa", "jumlah", "tampilkan", "semua", "statusnya", "deadlinenya",
        "who", "is", "the", "of", "for", "show", "all", "tasks",
    }
    keywords = [w for w in cleaned.split() if len(w) >= 3 and w not in stop_words]
    if keywords:
        matched = [
            t for t in tasks
            if any(kw in t.title.lower() or (t.description and kw in t.description.lower()) for kw in keywords)
        ]
        if matched:
            return matched

    return []


def _rule_based_answer(question: str, tasks: List[Task], today: date) -> Tuple[str, List[Task]]:
    """Deterministic fallback responder using live PostgreSQL task data."""
    q = question.lower()
    matched = _find_matched_tasks(question, tasks, today)

    if any(kw in q for kw in ["berapa", "jumlah", "count", "how many"]) and any(
        kw in q for kw in ["selesai", "done", "completed"]
    ):
        done_tasks = [t for t in tasks if t.status == TaskStatus.DONE.value]
        return (
            f"Saat ini terdapat {len(done_tasks)} task yang sudah selesai (status Done) dari total {len(tasks)} task.",
            done_tasks,
        )

    if any(kw in q for kw in ["belum selesai", "unfinished", "belum done"]):
        unfinished = [t for t in tasks if t.status != TaskStatus.DONE.value]
        if not unfinished:
            return ("Semua task saat ini sudah selesai (Done).", [])
        lines = [
            f"- [{t.status}] {t.title} (Assignee: {t.assignee.name if t.assignee else 'Unassigned'}, Deadline: {t.deadline.isoformat() if t.deadline else '-'})"
            for t in unfinished
        ]
        return (
            f"Berikut {len(unfinished)} task yang statusnya belum selesai:\n" + "\n".join(lines),
            unfinished,
        )

    if any(kw in q for kw in ["hari ini", "today"]):
        due_today = [t for t in tasks if t.deadline == today]
        if not due_today:
            return (f"Tidak ada task dengan deadline hari ini ({today.isoformat()}).", [])
        lines = [
            f"- {t.title} [{t.status}] — Assignee: {t.assignee.name if t.assignee else 'Unassigned'}"
            for t in due_today
        ]
        return (
            f"Terdapat {len(due_today)} task dengan deadline hari ini ({today.isoformat()}):\n" + "\n".join(lines),
            due_today,
        )

    if any(kw in q for kw in ["siapa", "assignee", "penanggung jawab", "who"]):
        if matched:
            lines = [
                f"- \"{t.title}\" dikerjakan oleh {t.assignee.name if t.assignee else 'Belum ada assignee'} (Status: {t.status})."
                for t in matched
            ]
            return ("\n".join(lines), matched)
        return (
            "Task yang Anda maksud tidak ditemukan. Coba sebutkan sebagian judul task secara lebih spesifik.",
            [],
        )

    if matched:
        lines = [
            f"- {t.title} [{t.status}] — Assignee: {t.assignee.name if t.assignee else 'Unassigned'}, Deadline: {t.deadline.isoformat() if t.deadline else '-'}"
            for t in matched
        ]
        return ("Berikut task yang relevan dengan pertanyaan Anda:\n" + "\n".join(lines), matched)

    done_count = sum(1 for t in tasks if t.status == TaskStatus.DONE.value)
    in_progress_count = sum(1 for t in tasks if t.status == TaskStatus.IN_PROGRESS.value)
    todo_count = sum(1 for t in tasks if t.status == TaskStatus.TODO.value)
    return (
        f"Ringkasan task saat ini: Total {len(tasks)} task "
        f"({todo_count} Todo, {in_progress_count} In Progress, {done_count} Done). "
        "Anda dapat menanyakan task yang belum selesai, jumlah task selesai, deadline hari ini, atau assignee dari task tertentu.",
        [],
    )


async def _ask_gemini(system_prompt: str, question: str) -> str:
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{settings.GEMINI_MODEL}:generateContent"
    )
    payload = {
        "system_instruction": {"parts": [{"text": system_prompt}]},
        "contents": [{"role": "user", "parts": [{"text": question}]}],
        "generationConfig": {"temperature": 0.2, "maxOutputTokens": 512},
    }
    async with httpx.AsyncClient(timeout=20.0) as client:
        resp = await client.post(
            url,
            params={"key": settings.GEMINI_API_KEY},
            json=payload,
        )
        resp.raise_for_status()
        data = resp.json()
    candidates = data.get("candidates", [])
    if not candidates:
        raise ValueError("Gemini returned no candidates")
    parts = candidates[0].get("content", {}).get("parts", [])
    return "".join(part.get("text", "") for part in parts).strip()


async def _ask_openai(system_prompt: str, question: str) -> str:
    url = "https://api.openai.com/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {settings.OPENAI_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": settings.OPENAI_MODEL,
        "temperature": 0.2,
        "max_tokens": 512,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": question},
        ],
    }
    async with httpx.AsyncClient(timeout=20.0) as client:
        resp = await client.post(url, headers=headers, json=payload)
        resp.raise_for_status()
        data = resp.json()
    return data["choices"][0]["message"]["content"].strip()


async def answer_task_question(db: Session, question: str) -> ChatbotQueryResponse:
    """Query live PostgreSQL tasks and answer the user's question via LLM or fallback."""
    tasks = list(
        db.scalars(select(Task).options(joinedload(Task.assignee)).order_by(Task.id.asc())).all()
    )
    today = date.today()
    matched_tasks = _find_matched_tasks(question, tasks, today)
    context_json = _serialize_tasks_context(tasks, today)

    system_prompt = (
        "Kamu adalah asisten AI untuk aplikasi Moonlay Task Management. "
        "Jawab pertanyaan user secara singkat, akurat, dan ramah dalam bahasa yang sama dengan pertanyaan (umumnya Bahasa Indonesia) "
        "HANYA berdasarkan data JSON task PostgreSQL berikut. Jangan mengarang data yang tidak ada.\n\n"
        f"DATA TASK LIVE:\n{context_json}"
    )

    provider_pref = settings.LLM_PROVIDER.lower().strip()
    use_gemini = bool(settings.GEMINI_API_KEY) and provider_pref in {"auto", "gemini"}
    use_openai = bool(settings.OPENAI_API_KEY) and provider_pref in {"auto", "openai"}

    if provider_pref == "openai" and use_openai:
        try:
            answer = await _ask_openai(system_prompt, question)
            return ChatbotQueryResponse(
                answer=answer,
                provider=f"openai ({settings.OPENAI_MODEL})",
                matched_tasks=[TaskResponse.model_validate(t) for t in matched_tasks],
            )
        except Exception as exc:
            logger.warning("OpenAI request failed, falling back to rule-based: %s", exc)

    if use_gemini:
        try:
            answer = await _ask_gemini(system_prompt, question)
            return ChatbotQueryResponse(
                answer=answer,
                provider=f"gemini ({settings.GEMINI_MODEL})",
                matched_tasks=[TaskResponse.model_validate(t) for t in matched_tasks],
            )
        except Exception as exc:
            logger.warning("Gemini request failed, falling back: %s", exc)

    if use_openai:
        try:
            answer = await _ask_openai(system_prompt, question)
            return ChatbotQueryResponse(
                answer=answer,
                provider=f"openai ({settings.OPENAI_MODEL})",
                matched_tasks=[TaskResponse.model_validate(t) for t in matched_tasks],
            )
        except Exception as exc:
            logger.warning("OpenAI request failed, falling back to rule-based: %s", exc)

    answer, fallback_tasks = _rule_based_answer(question, tasks, today)
    return ChatbotQueryResponse(
        answer=answer,
        provider="rule-based-fallback",
        matched_tasks=[TaskResponse.model_validate(t) for t in fallback_tasks],
    )
