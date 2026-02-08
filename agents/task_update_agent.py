# @specs/features/ai-chatbot.md
"""
Task update agent handles modifying existing tasks via natural language.
"""

import re
from typing import Dict, Optional
from uuid import UUID

from sqlmodel import Session

from backend.mcp.tools import update_task, list_tasks
from backend.models import ChatResponse, TaskUpdate


class TaskUpdateAgent:
    """Agent for updating tasks from natural language."""
    
    def __init__(self, user_id: UUID, session: Session):
        self.user_id = user_id
        self.session = session
    
    async def process(self, message: str, parameters: Dict) -> ChatResponse:
        """Process task update request."""
        # Parse task reference and updates
        task_ref = parameters.get("task_reference")
        updates = self._parse_updates(message)
        
        if not task_ref and not updates:
            return ChatResponse(
                response="I need to know which task to update and what changes to make.",
                session_id="",
                metadata={"intent": "update", "operation": "insufficient_info"}
            )
        
        # Find task
        task = self._find_task(task_ref) if task_ref else None
        
        if not task_ref:
            # Try to find task by title
            task_title = self._extract_task_title(message)
            if task_title:
                tasks = list_tasks(self.session, self.user_id, limit=10)
                matching_tasks = [t for t in tasks if task_title.lower() in t.title.lower()]
                if len(matching_tasks) == 1:
                    task = matching_tasks[0]
                elif len(matching_tasks) > 1:
                    task_list = "\n".join([f"{i+1}. {t.title}" for i, t in enumerate(matching_tasks[:5])])
                    return ChatResponse(
                        response=f"I found multiple tasks matching '{task_title}':\n{task_list}\n\nPlease specify which task you want to update by number or task ID.",
                        session_id="",
                        metadata={"intent": "update", "operation": "multiple_matches", "tasks": [str(t.id) for t in matching_tasks]}
                    )
        
        if not task:
            return ChatResponse(
                response="I couldn't find the task you want to update. Please specify the task ID or title.",
                session_id="",
                metadata={"intent": "update", "operation": "task_not_found"}
            )
        
        # Apply updates
        task_update = TaskUpdate(**updates)
        updated_task = update_task(
            session=self.session,
            user_id=self.user_id,
            task_id=task.id,
            updates=task_update
        )
        
        response_parts = [f"I've updated task '{updated_task.title}'."]
        if "title" in updates:
            response_parts.append(f"New title: {updated_task.title}")
        if "description" in updates:
            response_parts.append(f"New description: {updated_task.description}")
        if "status" in updates:
            response_parts.append(f"Status: {updated_task.status}")
        if "due_date" in updates:
            response_parts.append(f"Due date: {updated_task.due_date}")
        
        return ChatResponse(
            response=" ".join(response_parts),
            session_id="",
            metadata={
                "intent": "update",
                "operation": "task_updated",
                "task_id": str(updated_task.id),
                "updates": updates
            }
        )
    
    def _find_task(self, task_ref: str):
        """Find task by reference (ID or number)."""
        # Try to parse as UUID
        try:
            from uuid import UUID
            task_id = UUID(task_ref.strip("#"))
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
    
    def _extract_task_title(self, message: str) -> Optional[str]:
        """Extract task title from update message."""
        # Simple extraction - in production, use NLP
        patterns = [
            r"update\s+(?:task\s+)?['\"](.+?)['\"]",
            r"change\s+(?:task\s+)?['\"](.+?)['\"]",
            r"modify\s+(?:task\s+)?['\"](.+?)['\"]"
        ]
        
        for pattern in patterns:
            match = re.search(pattern, message, re.IGNORECASE)
            if match:
                return match.group(1).strip()
        
        return None
    
    def _parse_updates(self, message: str) -> Dict:
        """Parse update details from message."""
        updates = {}
        message_lower = message.lower()
        
        # Parse title update
        title_patterns = [
            r"(?:change|update|set)\s+(?:title|name)\s+(?:to\s+)?['\"](.+?)['\"]",
            r"title\s+(?:should be|is|to)\s+['\"](.+?)['\"]"
        ]
        
        for pattern in title_patterns:
            match = re.search(pattern, message_lower)
            if match:
                updates["title"] = match.group(1).strip()
                break
        
        # Parse description update
        desc_patterns = [
            r"(?:change|update|set)\s+(?:description|desc)\s+(?:to\s+)?['\"](.+?)['\"]",
            r"description\s+(?:should be|is|to)\s+['\"](.+?)['\"]"
        ]
        
        for pattern in desc_patterns:
            match = re.search(pattern, message_lower)
            if match:
                updates["description"] = match.group(1).strip()
                break
        
        # Parse status update
        if any(word in message_lower for word in ["complete", "done", "finished"]):
            updates["status"] = "completed"
        elif "pending" in message_lower or "incomplete" in message_lower:
            updates["status"] = "pending"
        
        # Parse due date update
        date_patterns = [
            r"due\s+(?:on\s+)?(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})",
            r"due\s+(?:on\s+)?(tomorrow|today|next week|next month)",
            r"set\s+due\s+date\s+(?:to\s+)?(.+)"
        ]
        
        for pattern in date_patterns:
            match = re.search(pattern, message_lower)
            if match:
                date_str = match.group(1)
                # Simple date parsing - in production, use proper date parsing
                updates["due_date"] = date_str
                break
        
        return updates