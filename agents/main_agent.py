# @specs/features/ai-chatbot.md
"""
Main agent that routes messages to appropriate subagents based on intent.
Coordinates between different specialized agents for task operations.
"""

import re
from typing import Dict, Optional, Tuple
from uuid import UUID

from sqlmodel import Session

from backend.agents.task_creation_agent import TaskCreationAgent
from backend.agents.task_update_agent import TaskUpdateAgent
from backend.agents.task_deletion_agent import TaskDeletionAgent
from backend.agents.task_completion_agent import TaskCompletionAgent
from backend.agents.task_listing_agent import TaskListingAgent
from backend.models import ChatResponse


class MainAgent:
    """Main agent that routes messages to appropriate subagents."""
    
    def __init__(self, user_id: UUID, session: Session):
        self.user_id = user_id
        self.session = session
        
        # Initialize subagents
        self.subagents = {
            "creation": TaskCreationAgent(user_id, session),
            "update": TaskUpdateAgent(user_id, session),
            "deletion": TaskDeletionAgent(user_id, session),
            "completion": TaskCompletionAgent(user_id, session),
            "listing": TaskListingAgent(user_id, session),
        }
        
        # Intent patterns
        self.intent_patterns = {
            "creation": [
                r"(add|create|new|make)\s+(a\s+)?task",
                r"i\s+need\s+to",
                r"remind\s+me\s+to",
                r"add\s+(?:to\s+)?my\s+todos?",
                r"create\s+(?:a\s+)?new\s+todo",
            ],
            "update": [
                r"(update|change|modify|edit)\s+(?:a\s+)?task",
                r"change\s+(?:the\s+)?(?:title|description|due date|priority)",
                r"update\s+(?:task|todo)",
                r"edit\s+(?:my\s+)?task",
            ],
            "deletion": [
                r"(delete|remove|cancel)\s+(?:a\s+)?task",
                r"delete\s+(?:my\s+)?todo",
                r"remove\s+(?:task|item)",
                r"cancel\s+(?:the\s+)?task",
            ],
            "completion": [
                r"(complete|finish|mark\s+done|done|check\s+off)\s+(?:a\s+)?task",
                r"mark\s+(?:as\s+)?(?:completed|done|finished)",
                r"task\s+(?:is\s+)?done",
                r"finished\s+(?:the\s+)?task",
            ],
            "listing": [
                r"(list|show|what are|view|see)\s+(?:my\s+)?(?:tasks|todos)",
                r"what\s+(?:do\s+I\s+)?have\s+(?:to\s+)?do",
                r"show\s+me\s+my\s+tasks",
                r"list\s+(?:all\s+)?(?:tasks|todos)",
                r"pending\s+tasks",
                r"completed\s+tasks",
            ]
        }
    
    def detect_intent(self, message: str) -> Tuple[str, Dict]:
        """Detect the intent of a user message."""
        message_lower = message.lower().strip()
        
        # Check each intent pattern
        for intent, patterns in self.intent_patterns.items():
            for pattern in patterns:
                if re.search(pattern, message_lower):
                    return intent, self._extract_parameters(intent, message)
        
        # Default to general conversation
        return "general", {}
    
    def _extract_parameters(self, intent: str, message: str) -> Dict:
        """Extract parameters from the message based on intent."""
        params = {}
        
        if intent == "creation":
            # Try to extract task details
            # This is a simple extraction - in production, use NLP
            params["raw_message"] = message
            
        elif intent == "update":
            # Try to extract task ID and updates
            # Look for task references
            task_id_match = re.search(r"task\s+(\d+|#\w+)", message.lower())
            if task_id_match:
                params["task_reference"] = task_id_match.group(1)
            params["raw_message"] = message
            
        elif intent == "deletion":
            # Try to extract task reference
            task_id_match = re.search(r"task\s+(\d+|#\w+)", message.lower())
            if task_id_match:
                params["task_reference"] = task_id_match.group(1)
            params["raw_message"] = message
            
        elif intent == "completion":
            # Try to extract task reference
            task_id_match = re.search(r"task\s+(\d+|#\w+)", message.lower())
            if task_id_match:
                params["task_reference"] = task_id_match.group(1)
            params["raw_message"] = message
            
        elif intent == "listing":
            # Extract filters
            if "completed" in message.lower():
                params["status"] = "completed"
            elif "pending" in message.lower():
                params["status"] = "pending"
            params["raw_message"] = message
        
        return params
    
    async def process_message(self, message: str) -> ChatResponse:
        """Process a user message and route to appropriate subagent."""
        intent, parameters = self.detect_intent(message)
        
        if intent == "general":
            # For general conversation, provide helpful response
            return ChatResponse(
                response=(
                    "I can help you manage your tasks! You can:\n"
                    "- Add new tasks (e.g., 'Add a task to buy milk')\n"
                    "- List your tasks (e.g., 'Show me my pending tasks')\n"
                    "- Update tasks (e.g., 'Change task #1 title')\n"
                    "- Complete tasks (e.g., 'Mark task #2 as done')\n"
                    "- Delete tasks (e.g., 'Remove task #3')\n\n"
                    "What would you like to do?"
                ),
                session_id="",
                metadata={"intent": "general", "operation": "help"}
            )
        
        # Route to appropriate subagent
        subagent = self.subagents.get(intent)
        if not subagent:
            return ChatResponse(
                response="I understand you want to manage tasks, but I need more specific instructions.",
                session_id="",
                metadata={"intent": intent, "operation": "unknown"}
            )
        
        try:
            response = await subagent.process(message, parameters)
            return response
        except Exception as e:
            return ChatResponse(
                response=f"I encountered an error while processing your request: {str(e)}",
                session_id="",
                metadata={"intent": intent, "operation": "error", "error": str(e)}
            )