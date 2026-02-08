# @specs/features/ai-chatbot.md
"""
Task listing agent handles querying and filtering tasks via natural language.
"""

import re
from typing import Dict
from uuid import UUID

from sqlmodel import Session

from backend.mcp.tools import list_tasks
from backend.models import ChatResponse


class TaskListingAgent:
    """Agent for listing tasks from natural language."""
    
    def __init__(self, user_id: UUID, session: Session):
        self.user_id = user_id
        self.session = session
    
    async def process(self, message: str, parameters: Dict) -> ChatResponse:
        """Process task listing request."""
        # Parse filters from message
        filters = self._parse_filters(message)
        
        # Get tasks
        tasks = list_tasks(
            session=self.session,
            user_id=self.user_id,
            status=filters.get("status"),
            limit=filters.get("limit", 10)
        )
        
        if not tasks:
            status_filter = f" {filters.get('status', '').upper()}" if filters.get("status") else ""
            return ChatResponse(
                response=f"You have no{status_filter} tasks.",
                session_id="",
                metadata={
                    "intent": "listing",
                    "operation": "no_tasks",
                    "filters": filters,
                    "count": 0
                }
            )
        
        # Format response
        total_tasks = len(tasks)
        shown_tasks = min(total_tasks, filters.get("limit", 10))
        
        response_parts = [f"You have {total_tasks} task{'s' if total_tasks != 1 else ''}."]
        
        if filters.get("status"):
            status_word = "completed" if filters["status"] == "completed" else "pending"
            response_parts[0] = f"You have {total_tasks} {status_word} task{'s' if total_tasks != 1 else ''}."
        
        if total_tasks > shown_tasks:
            response_parts.append(f"Showing {shown_tasks} most recent:")
        
        # List tasks
        for i, task in enumerate(tasks[:shown_tasks]):
            status_emoji = "✅" if task.status == "completed" else "⏳"
            due_info = f" (Due: {task.due_date})" if task.due_date else ""
            priority_info = f" [Priority: {task.priority}]" if task.priority != 3 else ""
            response_parts.append(f"{i+1}. {status_emoji} {task.title}{due_info}{priority_info}")
        
        if total_tasks > shown_tasks:
            response_parts.append(f"\n... and {total_tasks - shown_tasks} more.")
        
        response = "\n".join(response_parts)
        
        return ChatResponse(
            response=response,
            session_id="",
            metadata={
                "intent": "listing",
                "operation": "tasks_listed",
                "count": total_tasks,
                "shown": shown_tasks,
                "filters": filters
            }
        )
    
    def _parse_filters(self, message: str) -> Dict:
        """Parse filters from listing message."""
        filters = {}
        message_lower = message.lower()
        
        # Parse status filter
        if "completed" in message_lower or "done" in message_lower or "finished" in message_lower:
            filters["status"] = "completed"
        elif "pending" in message_lower or "incomplete" in message_lower or "todo" in message_lower:
            filters["status"] = "pending"
        
        # Parse limit
        limit_patterns = [
            r"(\d+)\s+tasks",
            r"show\s+me\s+(\d+)",
            r"list\s+(\d+)"
        ]
        
        for pattern in limit_patterns:
            match = re.search(pattern, message_lower)
            if match:
                try:
                    limit = int(match.group(1))
                    filters["limit"] = min(limit, 50)  # Cap at 50
                    break
                except:
                    pass
        
        # Parse due date filters
        if "today" in message_lower:
            filters["due_today"] = True
        elif "tomorrow" in message_lower:
            filters["due_tomorrow"] = True
        elif "overdue" in message_lower:
            filters["overdue"] = True
        
        # Parse priority
        if "high priority" in message_lower or "priority 1" in message_lower:
            filters["priority"] = 1
        elif "low priority" in message_lower or "priority 5" in message_lower:
            filters["priority"] = 5
        
        return filters