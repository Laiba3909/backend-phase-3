# @specs/features/ai-chatbot.md
"""
Task completion agent handles marking tasks as complete/incomplete via natural language.
"""

import re
from typing import Dict
from uuid import UUID

from sqlmodel import Session

from backend.mcp.tools import complete_task, list_tasks
from backend.models import ChatResponse


class TaskCompletionAgent:
    """Agent for completing/uncompleting tasks from natural language."""
    
    def __init__(self, user_id: UUID, session: Session):
        self.user_id = user_id
        self.session = session
    
    async def process(self, message: str, parameters: Dict) -> ChatResponse:
        """Process task completion request."""
        task_ref = parameters.get("task_reference")
        complete = "incomplete" not in message.lower() and "pending" not in message.lower()
        
        if not task_ref:
            # Try to extract task title
            task_title = self._extract_task_title(message)
            if task_title:
                tasks = list_tasks(self.session, self.user_id, limit=10)
                matching_tasks = [t for t in tasks if task_title.lower() in t.title.lower()]
                
                if len(matching_tasks) == 1:
                    task = matching_tasks[0]
                elif len(matching_tasks) > 1:
                    task_list = "\n".join([f"{i+1}. {t.title} ({t.status})" for i, t in enumerate(matching_tasks[:5])])
                    return ChatResponse(
                        response=f"I found multiple tasks matching '{task_title}':\n{task_list}\n\nPlease specify which task by number or task ID.",
                        session_id="",
                        metadata={"intent": "completion", "operation": "multiple_matches", "tasks": [str(t.id) for t in matching_tasks]}
                    )
                else:
                    return ChatResponse(
                        response=f"I couldn't find any task matching '{task_title}'.",
                        session_id="",
                        metadata={"intent": "completion", "operation": "task_not_found"}
                    )
            else:
                return ChatResponse(
                    response="Please specify which task you want to mark as complete/incomplete by ID, number, or title.",
                    session_id="",
                    metadata={"intent": "completion", "operation": "insufficient_info"}
                )
        else:
            task = self._find_task(task_ref)
        
        if not task:
            return ChatResponse(
                response="I couldn't find the task.",
                session_id="",
                metadata={"intent": "completion", "operation": "task_not_found"}
            )
        
        # Check current status
        current_status = task.status
        target_status = "completed" if complete else "pending"
        
        if current_status == target_status:
            status_word = "completed" if complete else "incomplete"
            return ChatResponse(
                response=f"Task '{task.title}' is already {status_word}.",
                session_id="",
                metadata={
                    "intent": "completion",
                    "operation": "no_change",
                    "task_id": str(task.id),
                    "current_status": current_status
                }
            )
        
        # Mark task as complete/incomplete
        updated_task = complete_task(self.session, self.user_id, task.id, complete)
        
        status_word = "completed" if complete else "marked as pending"
        return ChatResponse(
            response=f"Task '{updated_task.title}' has been {status_word}.",
            session_id="",
            metadata={
                "intent": "completion",
                "operation": "task_updated",
                "task_id": str(updated_task.id),
                "new_status": updated_task.status
            }
        )
    
    def _find_task(self, task_ref: str):
        """Find task by reference (ID or number)."""
        # Try to parse as UUID
        try:
            from uuid import UUID as UUIDType
            task_id = UUIDType(task_ref.strip("#"))
            from sqlmodel import select
            from backend.models import Task
            return self.session.exec(select(Task).where(Task.id == task_id, Task.user_id == self.user_id)).first()
        except:
            pass
        
        # Try to parse as task number (e.g., "task 1")
        if task_ref.isdigit():
            tasks = list_tasks(self.session, self.user_id, limit=100)
            try:
                idx = int(task_ref) - 1
                if 0 <= idx < len(tasks):
                    return tasks[idx]
            except:
                pass
        
        return None
    
    def _extract_task_title(self, message: str) -> str:
        """Extract task title from completion message."""
        patterns = [
            r"(?:complete|finish|mark done)\s+(?:task\s+)?['\"](.+?)['\"]",
            r"task\s+['\"](.+?)['\"]\s+(?:is done|is finished|completed)",
            r"mark\s+['\"](.+?)['\"]\s+as\s+(?:done|complete|finished)"
        ]
        
        for pattern in patterns:
            match = re.search(pattern, message, re.IGNORECASE)
            if match:
                return match.group(1).strip()
        
        # If no quotes, try to extract after keywords
        message_lower = message.lower()
        for keyword in ["complete", "finish", "mark", "done"]:
            if keyword in message_lower:
                parts = message_lower.split(keyword, 1)
                if len(parts) > 1:
                    # Get the next few words as title
                    words = parts[1].strip().split()[:5]  # First 5 words
                    return " ".join(words).strip(".,!?")
        
        return ""