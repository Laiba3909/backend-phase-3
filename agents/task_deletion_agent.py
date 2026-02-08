# @specs/features/ai-chatbot.md
"""
Task deletion agent handles removing tasks via natural language.
"""

import re
from typing import Dict
from uuid import UUID

from sqlmodel import Session

from backend.mcp.tools import delete_task, list_tasks
from backend.models import ChatResponse


class TaskDeletionAgent:
    """Agent for deleting tasks from natural language."""
    
    def __init__(self, user_id: UUID, session: Session):
        self.user_id = user_id
        self.session = session
    
    async def process(self, message: str, parameters: Dict) -> ChatResponse:
        """Process task deletion request."""
        task_ref = parameters.get("task_reference")
        
        if not task_ref:
            # Try to extract task title
            task_title = self._extract_task_title(message)
            if task_title:
                tasks = list_tasks(self.session, self.user_id, limit=10)
                matching_tasks = [t for t in tasks if task_title.lower() in t.title.lower()]
                
                if len(matching_tasks) == 1:
                    task = matching_tasks[0]
                elif len(matching_tasks) > 1:
                    task_list = "\n".join([f"{i+1}. {t.title}" for i, t in enumerate(matching_tasks[:5])])
                    return ChatResponse(
                        response=f"I found multiple tasks matching '{task_title}':\n{task_list}\n\nPlease specify which task you want to delete by number or task ID.",
                        session_id="",
                        metadata={"intent": "deletion", "operation": "multiple_matches", "tasks": [str(t.id) for t in matching_tasks]}
                    )
                else:
                    return ChatResponse(
                        response=f"I couldn't find any task matching '{task_title}'.",
                        session_id="",
                        metadata={"intent": "deletion", "operation": "task_not_found"}
                    )
            else:
                return ChatResponse(
                    response="Please specify which task you want to delete by ID, number, or title.",
                    session_id="",
                    metadata={"intent": "deletion", "operation": "insufficient_info"}
                )
        else:
            task = self._find_task(task_ref)
        
        if not task:
            return ChatResponse(
                response="I couldn't find the task you want to delete.",
                session_id="",
                metadata={"intent": "deletion", "operation": "task_not_found"}
            )
        
        # Confirm deletion if not explicitly confirmed
        if not self._is_confirmed(message):
            return ChatResponse(
                response=f"Are you sure you want to delete task '{task.title}'? Please confirm by saying 'yes' or 'confirm'.",
                session_id="",
                metadata={
                    "intent": "deletion",
                    "operation": "confirmation_required",
                    "task_id": str(task.id),
                    "task_title": task.title
                }
            )
        
        # Delete task
        success = delete_task(self.session, self.user_id, task.id)
        
        if success:
            return ChatResponse(
                response=f"Task '{task.title}' has been deleted.",
                session_id="",
                metadata={
                    "intent": "deletion",
                    "operation": "task_deleted",
                    "task_id": str(task.id),
                    "task_title": task.title
                }
            )
        else:
            return ChatResponse(
                response=f"Failed to delete task '{task.title}'.",
                session_id="",
                metadata={
                    "intent": "deletion",
                    "operation": "delete_failed",
                    "task_id": str(task.id)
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
        """Extract task title from deletion message."""
        patterns = [
            r"delete\s+(?:task\s+)?['\"](.+?)['\"]",
            r"remove\s+(?:task\s+)?['\"](.+?)['\"]",
            r"cancel\s+(?:task\s+)?['\"](.+?)['\"]"
        ]
        
        for pattern in patterns:
            match = re.search(pattern, message, re.IGNORECASE)
            if match:
                return match.group(1).strip()
        
        # If no quotes, try to extract after keywords
        message_lower = message.lower()
        for keyword in ["delete", "remove", "cancel"]:
            if keyword in message_lower:
                parts = message_lower.split(keyword, 1)
                if len(parts) > 1:
                    # Get the next few words as title
                    words = parts[1].strip().split()[:5]  # First 5 words
                    return " ".join(words).strip(".,!?")
        
        return ""
    
    def _is_confirmed(self, message: str) -> bool:
        """Check if the message contains confirmation."""
        confirm_words = ["yes", "confirm", "sure", "do it", "proceed", "delete it"]
        message_lower = message.lower()
        
        return any(word in message_lower for word in confirm_words)