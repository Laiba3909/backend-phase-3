# @specs/features/ai-chatbot.md
"""
Task creation agent handles adding new tasks via natural language.
"""

import re
from datetime import datetime, date
from typing import Dict, Optional
from uuid import UUID

from sqlmodel import Session

from backend.mcp.tools import add_task
from backend.models import ChatResponse, TaskCreate


class TaskCreationAgent:
    """Agent for creating tasks from natural language."""
    
    def __init__(self, user_id: UUID, session: Session):
        self.user_id = user_id
        self.session = session
    
    async def process(self, message: str, parameters: Dict) -> ChatResponse:
        """Process task creation request."""
        # Parse task details from message
        task_details = self._parse_task_details(message)
        
        if not task_details.get("title"):
            return ChatResponse(
                response="I couldn't understand what task you want to create. Please specify a task title.",
                session_id="",
                metadata={"intent": "creation", "operation": "parse_error"}
            )
        
        # Create task using MCP tool
        task = add_task(
            session=self.session,
            user_id=self.user_id,
            title=task_details["title"],
            description=task_details.get("description"),
            due_date=task_details.get("due_date")
        )
        
        return ChatResponse(
            response=f"I've created a new task: '{task.title}'" + 
                    (f" due on {task.due_date}" if task.due_date else "") +
                    (f" with description: {task.description}" if task.description else ""),
            session_id="",
            metadata={
                "intent": "creation",
                "operation": "task_created",
                "task_id": str(task.id),
                "task_title": task.title
            }
        )
    
    def _parse_task_details(self, message: str) -> Dict:
        """Parse task details from natural language message."""
        details = {"title": "", "description": "", "due_date": None}
        
        # Simple parsing - in production, use NLP library
        message_lower = message.lower()
        
        # Remove common prefixes
        patterns_to_remove = [
            r"^(add|create|make|new)\s+(a\s+)?(task|todo)\s+(to\s+)?",
            r"^(i\s+need\s+to|remind\s+me\s+to)\s+",
            r"^please\s+",
            r"^can\s+you\s+"
        ]
        
        for pattern in patterns_to_remove:
            message_lower = re.sub(pattern, "", message_lower)
        
        # Extract due date
        date_patterns = [
            r"(?:due\s+)?(?:on\s+)?(tomorrow|today|next week|next month)",
            r"(?:by\s+)?(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})",
            r"(?:on\s+)?(january|february|march|april|may|june|july|august|september|october|november|december)\s+\d{1,2}"
        ]
        
        for pattern in date_patterns:
            match = re.search(pattern, message_lower)
            if match:
                due_date_str = match.group(0)
                details["due_date"] = self._parse_date(due_date_str)
                message_lower = re.sub(pattern, "", message_lower)
                break
        
        # Extract description (after keywords like "to", "for", "about")
        desc_keywords = ["to", "for", "about", "with", ":"]
        for keyword in desc_keywords:
            if keyword in message_lower:
                parts = message_lower.split(keyword, 1)
                if len(parts) > 1:
                    details["title"] = parts[0].strip()
                    details["description"] = parts[1].strip()
                    break
        
        # If no description found, use entire message as title
        if not details["title"]:
            details["title"] = message_lower.strip().capitalize()
        
        # Clean up
        details["title"] = details["title"].strip(".,!?")
        if details["description"]:
            details["description"] = details["description"].strip(".,!?")
        
        return details
    
    def _parse_date(self, date_str: str) -> Optional[date]:
        """Parse natural language date string to date object."""
        from datetime import timedelta
        
        date_str = date_str.lower().strip()
        today = datetime.now().date()
        
        if "tomorrow" in date_str:
            return today + timedelta(days=1)
        elif "today" in date_str:
            return today
        elif "next week" in date_str:
            return today + timedelta(days=7)
        elif "next month" in date_str:
            # Simple approximation
            return today + timedelta(days=30)
        
        # Try to parse specific date formats
        try:
            # Try various date formats
            formats = ["%m/%d/%Y", "%m-%d-%Y", "%Y-%m-%d", "%B %d"]
            for fmt in formats:
                try:
                    parsed = datetime.strptime(date_str, fmt).date()
                    # If year not specified, use current year
                    if parsed.year == 1900:  # Default year in strptime
                        parsed = parsed.replace(year=today.year)
                    return parsed
                except ValueError:
                    continue
        except:
            pass
        
        return None